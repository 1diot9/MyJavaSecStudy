"""Shared localhost HTTP helpers for the trailer lab scripts."""

import json
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"


def load_case(cve):
    path = ROOT / "cases" / cve / "case.json"
    if not path.is_file():
        raise SystemExit(f"Unknown CVE: {cve}")
    return json.loads(path.read_text(encoding="utf-8"))


def _version_label(data, key):
    versions = data.get("versions")
    if isinstance(versions, dict) and key in versions:
        return versions[key]
    if key.startswith("vulnerable"):
        return data.get("vulnerable", key)
    if key == "fixed":
        return data.get("fixed", key)
    return data.get(key, key)


def targets(cve, mode):
    data = load_case(cve)
    menu = data.get("target_menu")
    if menu:
        if mode == "both":
            keys = [item[0] for item in menu if item[0] != "both"]
        else:
            keys = [mode]
        for name in keys:
            yield name, _version_label(data, name), int(data["http_ports"][name])
        return
    names = ["vulnerable", "fixed"] if mode == "both" else [mode]
    for name in names:
        yield name, _version_label(data, name), int(data["http_ports"][name])


def mode_options(cve):
    data = load_case(cve)
    menu = data.get("target_menu")
    if menu:
        options = []
        for key, label in menu:
            if key == "both":
                options.append((key, label))
                continue
            port = data["http_ports"][key]
            version = _version_label(data, key)
            options.append((key, f"{label}  {version}  {HOST}:{port}"))
        return options
    return [
        ("vulnerable", f"vulnerable  {data['vulnerable']}  {HOST}:{data['http_ports']['vulnerable']}"),
        ("fixed", f"fixed  {data['fixed']}  {HOST}:{data['http_ports']['fixed']}"),
        ("both", "both  两侧都发送"),
    ]


def choose(title, options):
    """Ask until the user picks a menu entry. q, EOF, or Ctrl+C exits."""
    while True:
        print(f"\n{title}")
        for index, (_value, label) in enumerate(options, 1):
            print(f"  {index}) {label}")
        print("  q) 退出")
        try:
            raw = input("请选择: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            raise SystemExit(0)
        if raw.lower() in {"q", "quit", "exit"}:
            raise SystemExit(0)
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1][0]
        for value, _label in options:
            if raw == value:
                return value
        print("  无效选择，请输入序号或名称")


def request_head(method, marker, port, connection, extra=""):
    return (
        f"{method} /lab/trailer.jsp?marker={marker} HTTP/1.1\r\n"
        f"Host: {HOST}:{port}\r\n"
        f"Connection: {connection}\r\n"
        f"{extra}"
    )


def form_chunks():
    return "3\r\na=0\r\n4\r\n&b=1\r\n0\r\n"


def show_request(payload):
    text = payload.decode("ascii", "replace")
    if text.endswith("\r\n"):
        text = text[:-2]
    print("  --- 请求 ---")
    for line in text.split("\r\n"):
        if len(line) > 96:
            line = f"{line[:96]} ... ({len(line)} 字节)"
        print(f"  | {line}")


def send(port, payload):
    with socket.create_connection((HOST, port), timeout=5) as sock:
        sock.settimeout(3)
        sock.sendall(payload)
        return split_responses(read_all(sock))


def read_all(sock):
    chunks = []
    while True:
        try:
            block = sock.recv(65536)
        except socket.timeout:
            break
        if not block:
            break
        chunks.append(block)
    return b"".join(chunks)


def header_value(header_blob, name):
    prefix = name.lower() + ":"
    for line in header_blob.split("\r\n"):
        if line.lower().startswith(prefix):
            return line.split(":", 1)[1].strip()
    return ""


def split_responses(raw):
    responses = []
    rest = raw
    while rest.startswith(b"HTTP/"):
        head, sep, body = rest.partition(b"\r\n\r\n")
        if not sep:
            responses.append({"status": head.decode("iso-8859-1", "replace"), "body": ""})
            break
        status = head.split(b"\r\n", 1)[0].decode("iso-8859-1", "replace")
        header_text = head.decode("iso-8859-1", "replace")
        if header_value(header_text, "transfer-encoding").lower() == "chunked":
            decoded, rest = read_chunks(body)
            text = decoded.decode("iso-8859-1", "replace")
        else:
            length = header_value(header_text, "content-length")
            size = int(length) if length.isdigit() else len(body)
            text = body[:size].decode("iso-8859-1", "replace")
            rest = body[size:]
        responses.append({"status": status, "body": text})
    return responses


def read_chunks(body):
    out = bytearray()
    while True:
        line, sep, body = body.partition(b"\r\n")
        if not sep:
            return bytes(out), body
        size = int(line.split(b";", 1)[0], 16)
        if size == 0:
            # A bare "0\r\n\r\n" leaves the next response immediately after one CRLF.
            # Searching for the next blank line would swallow that response's headers.
            if body.startswith(b"\r\n"):
                body = body[2:]
            else:
                _, sep, body = body.partition(b"\r\n\r\n")
                if not sep:
                    _, _, body = body.partition(b"\r\n")
            return bytes(out), body
        out += body[:size]
        body = body[size:]
        if body.startswith(b"\r\n"):
            body = body[2:]


def marker_of(body):
    for line in body.splitlines():
        if line.startswith("marker="):
            return line.split("=", 1)[1]
    return ""


def print_responses(responses, show_body=False):
    if not responses:
        print("  没有收到 HTTP 响应")
        return
    print(f"  响应数: {len(responses)}")
    for index, item in enumerate(responses, 1):
        marker = marker_of(item["body"]) or "-"
        status = item["status"].strip() or "(无 HTTP 状态行，连接可能已关闭)"
        print(f"  响应{index}: {status}  marker={marker}")
        if show_body and not item["body"].lstrip().startswith("<"):
            for line in item["body"].splitlines():
                if line:
                    print(f"    {line}")


def finish(results):
    if any(item is None for item in results):
        return 2
    return 0 if all(results) else 1
