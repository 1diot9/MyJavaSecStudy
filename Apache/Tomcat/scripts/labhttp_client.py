"""HTTP helpers with optional host proxy for lab scripts."""

import http.client
import socket
from urllib.parse import urlparse

from labhttp import HOST, choose, header_value, read_all, read_chunks, split_responses

DEFAULT_PROXY = "http://127.0.0.1:5337"


def proxy_options():
    return [
        ("", f"直连  {HOST}"),
        (DEFAULT_PROXY, f"本机代理  {DEFAULT_PROXY}"),
        ("__custom__", "自定义代理地址"),
    ]


def normalize_proxy_url(raw):
    text = raw.strip()
    if not text:
        raise ValueError("empty proxy url")
    if "://" not in text:
        text = "http://" + text
    return text


def choose_proxy():
    """直连、默认本机代理，或手动输入代理 URL。"""
    value = choose("选择出口", proxy_options())
    if value != "__custom__":
        return value
    while True:
        print(f"\n自定义代理（示例 {DEFAULT_PROXY}）")
        try:
            raw = input("请输入: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            raise SystemExit(0)
        if raw.lower() in {"q", "quit", "exit"}:
            raise SystemExit(0)
        try:
            return normalize_proxy_url(raw)
        except ValueError:
            print("  无效地址，请重新输入")


def proxy_endpoint(proxy_url):
    parsed = urlparse(proxy_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80
    return host, port


def target_url(port, path):
    return f"http://{HOST}:{port}{path}"


def absolutize_raw_requests(port, payload):
    """Pipelined 原始报文经正向代理时，请求行须为绝对 URL。"""
    base = target_url(port, "").rstrip("/")
    methods = (
        b"GET ",
        b"POST ",
        b"PUT ",
        b"HEAD ",
        b"DELETE ",
        b"PATCH ",
        b"OPTIONS ",
    )
    lines = payload.split(b"\r\n")
    out = []
    for line in lines:
        if any(line.startswith(m) for m in methods):
            parts = line.split(b" ", 2)
            if len(parts) == 3 and parts[1].startswith(b"/"):
                line = parts[0] + b" " + base.encode("ascii") + parts[1] + b" " + parts[2]
        out.append(line)
    return b"\r\n".join(out)


def read_one_response(sock, initial=b"", read_timeout=5):
    """从流中读满一个 HTTP 响应，返回 (response_dict, 剩余字节)。"""
    buf = bytes(initial)
    sock.settimeout(read_timeout)
    while b"\r\n\r\n" not in buf:
        block = sock.recv(65536)
        if not block:
            break
        buf += block
    head, sep, rest = buf.partition(b"\r\n\r\n")
    if not sep:
        status = head.decode("iso-8859-1", "replace") if head else ""
        return {"status": status, "body": ""}, b""
    header_text = head.decode("iso-8859-1", "replace")
    status = head.split(b"\r\n", 1)[0].decode("iso-8859-1", "replace")
    if header_value(header_text, "transfer-encoding").lower() == "chunked":
        decoded, rest = read_chunks(rest)
        body_text = decoded.decode("iso-8859-1", "replace")
    else:
        length = header_value(header_text, "content-length")
        size = int(length) if length.isdigit() else len(rest)
        while len(rest) < size:
            block = sock.recv(65536)
            if not block:
                break
            rest += block
        body_text = rest[:size].decode("iso-8859-1", "replace")
        rest = rest[size:]
    return {"status": status, "body": body_text}, rest


def send_keep_alive_sequence(port, parts, proxy_url="", timeout=10, read_timeout=8):
    """同一 TCP 上顺序发送多个请求（非 pipeline），适用于带 body 的 multipart + probe。"""
    if proxy_url:
        proxy_host, proxy_port = proxy_endpoint(proxy_url)
        peer = (proxy_host, proxy_port)
    else:
        peer = (HOST, port)
    responses = []
    with socket.create_connection(peer, timeout=timeout) as sock:
        pending = b""
        for payload in parts:
            data = absolutize_raw_requests(port, payload) if proxy_url else payload
            sock.sendall(data)
            item, pending = read_one_response(sock, pending, read_timeout=read_timeout)
            responses.append(item)
    return responses


def send_raw(port, payload, proxy_url="", timeout=5, read_timeout=3):
    """发送原始 HTTP 字节流；可选经本机正向代理（自动改写为绝对 URL）。"""
    data = payload
    if proxy_url:
        proxy_host, proxy_port = proxy_endpoint(proxy_url)
        peer = (proxy_host, proxy_port)
        data = absolutize_raw_requests(port, payload)
    else:
        peer = (HOST, port)
    with socket.create_connection(peer, timeout=timeout) as sock:
        sock.settimeout(read_timeout)
        sock.sendall(data)
        return split_responses(read_all(sock))


def exchange(method, port, path, headers=None, body=b"", proxy_url="", timeout=15):
    """经正向代理时使用绝对 URL，避免本机地址被 urllib 的 proxy_bypass 直连。"""
    method = method.upper()
    headers = dict(headers or {})
    headers.setdefault("Host", f"{HOST}:{port}")
    payload = body if method in {"POST", "PUT", "PATCH"} else b""
    if proxy_url:
        proxy_host, proxy_port = proxy_endpoint(proxy_url)
        conn = http.client.HTTPConnection(proxy_host, proxy_port, timeout=timeout)
        request_target = target_url(port, path)
        conn.request(method, request_target, body=payload or None, headers=headers)
    else:
        conn = http.client.HTTPConnection(HOST, port, timeout=timeout)
        conn.request(method, path, body=payload or None, headers=headers)
    try:
        response = conn.getresponse()
        status = response.status
        header_map = {name: value for name, value in response.getheaders()}
        raw = response.read()
    finally:
        conn.close()
    return status, header_map, raw


def show_request(method, port, path, headers, body, proxy_url):
    via = proxy_url or "direct"
    print("  --- 请求 ---")
    if proxy_url:
        print(f"  | {method.upper()} {target_url(port, path)} HTTP/1.1")
        print(f"  | 代理连接: {proxy_url}")
    else:
        print(f"  | {method.upper()} {path} HTTP/1.1")
    print(f"  | Host: {HOST}:{port}")
    print(f"  | via: {via}")
    for name, value in headers.items():
        print(f"  | {name}: {value}")
    if body:
        preview = body[:80]
        suffix = " ..." if len(body) > 80 else ""
        print(f"  | body: {len(body)} bytes  {preview!r}{suffix}")


def show_response(status, headers, body, show_body=False):
    print(f"  状态: {status}")
    if show_body:
        text = body.decode("utf-8", "replace")
        for line in text.splitlines():
            if line:
                print(f"    {line}")
    else:
        snippet = body[:160].decode("utf-8", "replace").replace("\n", "\\n")
        if body:
            print(f"  正文: {len(body)} bytes  {snippet}")


def body_field(body, name):
    prefix = name + "="
    text = body.decode("utf-8", "replace")
    for line in text.splitlines():
        if line.startswith(prefix):
            return line.split("=", 1)[1]
    return ""