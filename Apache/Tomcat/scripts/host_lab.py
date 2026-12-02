#!/usr/bin/env python3
"""在本机解压并启动 Tomcat 靶场（不经过 Docker）。仅 Windows 路径。"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime" / "host"
DEFAULT_JAVA_CANDIDATES = [
    Path(r"D:\sec_software\jdks\jdk-17.0.16"),
    Path(r"D:\sec_software\jdks\jdk-17.0.12"),
    Path(os.environ.get("LAB_JAVA_HOME", "")),
]


def load_case(cve: str) -> dict:
    path = ROOT / "cases" / cve.upper() / "case.json"
    if not path.is_file():
        sys.exit(f"Unknown CVE: {cve}")
    return json.loads(path.read_text(encoding="utf-8"))


def _jdk_ok(home: Path, minimum: int = 11) -> bool:
    java = home / "bin" / "java.exe"
    if not java.is_file():
        return False
    try:
        out = subprocess.check_output(
            [str(java), "-version"],
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except (subprocess.CalledProcessError, OSError):
        return False
    import re as _re

    match = _re.search(r'version "(\d+)', out)
    if not match:
        return False
    major = int(match.group(1))
    if major == 1:
        match = _re.search(r'version "1\.(\d+)', out)
        if match:
            major = int(match.group(1))
    return major >= minimum


def java_home() -> Path:
    lab = os.environ.get("LAB_JAVA_HOME", "").strip()
    if lab:
        home = Path(lab)
        if _jdk_ok(home):
            return home
    for candidate in DEFAULT_JAVA_CANDIDATES:
        if candidate and _jdk_ok(candidate):
            return candidate
    env = os.environ.get("JAVA_HOME", "").strip()
    if env:
        home = Path(env)
        if _jdk_ok(home):
            return home
    sys.exit(
        "未找到 JDK 11+（推荐 17）。请设置 LAB_JAVA_HOME 或安装 JDK 17。"
    )


def extract_tomcat(version: str, dest: Path) -> None:
    archive = ROOT / "artifacts" / f"apache-tomcat-{version}.tar.gz"
    if not archive.is_file():
        sys.exit(f"缺少制品: {archive}，请先运行 prepare.py")
    marker = dest / ".lab-extracted"
    if marker.is_file() and marker.read_text(encoding="utf-8").strip() == version:
        return
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tf:
        prefix = f"apache-tomcat-{version}/"
        for member in tf.getmembers():
            if member.name.startswith(prefix):
                member.name = member.name[len(prefix) :]
                if member.name:
                    tf.extract(member, dest, filter="data")
    marker.write_text(version + "\n", encoding="utf-8")


def copy_lab(catalina_home: Path) -> None:
    src = ROOT / "app" / "lab"
    dst = catalina_home / "webapps" / "lab"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def patch_server_xml(catalina_home: Path, http_port: int, shutdown_port: int) -> None:
    path = catalina_home / "conf" / "server.xml"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'<Server port="\d+"', f'<Server port="{shutdown_port}"', text, count=1)
    text = re.sub(
        r'(<Connector port=")8080(" protocol="HTTP/1\.1")',
        rf"\g<1>{http_port}\2",
        text,
        count=1,
    )
    path.write_text(text, encoding="utf-8")


def patch_default_servlet_writable(catalina_home: Path) -> None:
    path = catalina_home / "conf" / "web.xml"
    text = path.read_text(encoding="utf-8")
    if "param-name>readonly</param-name>" in text:
        return
    needle = """        <init-param>
            <param-name>listings</param-name>
            <param-value>false</param-value>
        </init-param>"""
    insert = needle + """
        <init-param>
            <param-name>readonly</param-name>
            <param-value>false</param-value>
        </init-param>"""
    if needle not in text:
        sys.exit("无法定位 DefaultServlet listings 节点以插入 readonly=false")
    path.write_text(text.replace(needle, insert, 1), encoding="utf-8")


def write_setenv(catalina_home: Path, opts: str) -> None:
    jdk = java_home()
    text = (
        "@echo off\n"
        f'set "JAVA_HOME={jdk}"\n'
        f'set "JRE_HOME={jdk}"\n'
        f'set "CATALINA_OPTS={opts}"\n'
    )
    (catalina_home / "bin" / "setenv.bat").write_text(text, encoding="ascii")


def apply_case(cve: str, catalina_home: Path) -> None:
    if cve.upper() == "CVE-2024-50379":
        patch_default_servlet_writable(catalina_home)


def runtime_dir(cve: str, mode: str) -> Path:
    return RUNTIME / cve.upper() / mode


def prepare(cve: str, mode: str, case: dict) -> Path:
    version = case[mode]
    home = runtime_dir(cve, mode)
    extract_tomcat(version, home)
    copy_lab(home)
    patch_server_xml(home, int(case["http_ports"][mode]), _shutdown_port(case, mode))
    apply_case(cve, home)
    write_setenv(home, catalina_opts(case, mode))
    stamp = home / ".lab-ready"
    stamp.write_text(f"{version}\n", encoding="utf-8")
    return home


def _shutdown_port(case: dict, mode: str) -> int:
    return int(case["http_ports"][mode]) - 40


def pid_file(catalina_home: Path) -> Path:
    return catalina_home / ".lab-catalina.pid"


def catalina_opts(case: dict, mode: str) -> str:
    dbg = int(case["debug_ports"][mode])
    opts = f"-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:{dbg}"
    if mode == "vulnerable":
        # JDK 13+ 默认关闭 JVM canonical 路径缓存（sun.io.useCanonCaches=false）。
        # 大小写不敏感 TOCTOU（CVE-2024-50379 一族）在 JDK 17 上需显式开启该缓存才能
        # 稳定复现（Tomcat 在 CVE-2024-56337 公告中确认了这一依赖）。fixed 实例必须保持
        # 默认关闭：否则 10.1.34 的锁修复仍会被过期缓存绕过，无法演示修复效果。
        opts += " -Dsun.io.useCanonCaches=true"
    return opts


def start_instance(cve: str, mode: str, case: dict) -> None:
    home = prepare(cve, mode, case)
    pid_path = pid_file(home)
    if pid_path.is_file():
        try:
            old = int(pid_path.read_text(encoding="utf-8").strip())
        except ValueError:
            old = 0
        if old and _process_alive(old):
            print(f"{cve} {mode} 已在运行 (pid {old})  端口 {case['http_ports'][mode]}")
            return
    jdk = java_home()
    env = os.environ.copy()
    env.pop("JRE_HOME", None)
    env["CATALINA_HOME"] = str(home)
    env["CATALINA_BASE"] = str(home)
    env["JAVA_HOME"] = str(jdk)
    env["JRE_HOME"] = str(jdk)
    env["CATALINA_OPTS"] = catalina_opts(case, mode)
    logs = home / "logs"
    logs.mkdir(exist_ok=True)
    catalina = home / "bin" / "catalina.bat"
    if not catalina.is_file():
        sys.exit(f"未找到 {catalina}")
    print(f"启动 {cve} {mode}  Tomcat {case[mode]}  http://127.0.0.1:{case['http_ports'][mode]}")
    log_out = open(home / "logs" / "lab-stdout.log", "a", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        ["cmd", "/c", str(catalina), "run"],
        cwd=home / "bin",
        env=env,
        stdout=log_out,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    pid_path.write_text(f"{proc.pid}\n", encoding="utf-8")
    time.sleep(4)


def _process_alive(pid: int) -> bool:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", f"PID eq {pid}"],
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return str(pid) in out and "No tasks" not in out
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def stop_instance(cve: str, mode: str, case: dict) -> None:
    home = runtime_dir(cve, mode)
    if not home.is_dir():
        return
    jdk = java_home()
    env = os.environ.copy()
    env.pop("JRE_HOME", None)
    env["CATALINA_HOME"] = str(home)
    env["CATALINA_BASE"] = str(home)
    env["JAVA_HOME"] = str(jdk)
    env["JRE_HOME"] = str(jdk)
    shutdown = home / "bin" / "shutdown.bat"
    if shutdown.is_file():
        subprocess.run(
            ["cmd", "/c", str(shutdown)],
            cwd=home / "bin",
            env=env,
            check=False,
        )
    pid_path = pid_file(home)
    if pid_path.is_file():
        try:
            pid = int(pid_path.read_text(encoding="utf-8").strip())
        except ValueError:
            pid = 0
        if pid and _process_alive(pid):
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], check=False)
        pid_path.unlink(missing_ok=True)
    print(f"已停止 {cve} {mode}")


def modes_arg(raw: str) -> list[str]:
    if raw == "both":
        return ["vulnerable", "fixed"]
    return [raw]


def cmd_start(args: argparse.Namespace) -> None:
    case = load_case(args.cve)
    for mode in modes_arg(args.mode):
        start_instance(args.cve.upper(), mode, case)


def cmd_stop(args: argparse.Namespace) -> None:
    case = load_case(args.cve)
    for mode in modes_arg(args.mode):
        stop_instance(args.cve.upper(), mode, case)


def cmd_prepare(args: argparse.Namespace) -> None:
    case = load_case(args.cve)
    for mode in modes_arg(args.mode):
        prepare(args.cve.upper(), mode, case)
        print(f"已准备 {args.cve} {mode} -> {runtime_dir(args.cve.upper(), mode)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="本机 Tomcat 靶场生命周期")
    parser.add_argument("command", choices=["start", "stop", "prepare"])
    parser.add_argument("cve", nargs="?", default="CVE-2024-50379")
    parser.add_argument(
        "mode",
        nargs="?",
        default="both",
        choices=["vulnerable", "fixed", "both"],
    )
    args = parser.parse_args(argv)
    if args.command == "start":
        cmd_start(args)
    elif args.command == "stop":
        cmd_stop(args)
    else:
        cmd_prepare(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())