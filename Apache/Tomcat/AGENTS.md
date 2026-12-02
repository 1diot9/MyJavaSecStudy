# 实验脚本

PoC 和正常请求脚本只用 Python，放在 `scripts/<CVE>/poc.py` 与 `scripts/<CVE>/normal.py`。不要新增 PowerShell 脚本。已有的 `scripts/start.ps1`、`scripts/logs.ps1`、`scripts/stop.ps1` 先保留。

## 交互

这类脚本不接收命令行参数。运行后从标准输入选择，用 `labhttp.choose`。

1. 先选择目标。选项来自 `labhttp.mode_options(CVE)`：`vulnerable`、`fixed`、`both`。菜单写出版本和 `127.0.0.1` 端口。
2. 再选择请求包。每个脚本用 `PACKETS` 列出 `(值, 说明)`。`all` 按原顺序发送该脚本的全部包，其余选项只发一个包。
3. 发送并打印请求与响应后，回到第 1 步。
4. `q`、EOF 或 Ctrl+C 退出，退出码为 0。无效输入留在当前菜单。
5. 只连接 `127.0.0.1`。

```python
mode = labhttp.choose("选择目标", labhttp.mode_options(CVE))
packet = labhttp.choose("选择请求包", PACKETS)
```

## 本机 HTTP 代理

需要走本机抓包工具（Reqable 等）的脚本，用 `scripts/labhttp_client.py`：`choose_proxy()` 选出口，再 `exchange()` 发请求。默认本机正向代理为 `http://127.0.0.1:5337`；菜单支持直连、默认代理、自定义代理 URL（可只写 `127.0.0.1:端口`，会自动补 `http://`）。

发起请求时**不要**用 `urllib.request.ProxyHandler` 访问 `127.0.0.1` 靶场：在 Windows 上常因 `proxy_bypass` 仍直连，本机代理抓不到包。应使用 `http.client` 连接代理地址，请求行写**绝对 URL**（例如 `GET http://127.0.0.1:18084/lab/session.jsp`），这样流量才会进入正向代理。

新增或修改带代理选项的脚本时，在选目标之后调用 `labhttp_client.choose_proxy()`，并把得到的 `proxy_url` 传给 `labhttp_client.exchange()`。宿主机用 `prepare.py` / `start.ps1` 下载 Tomcat 时，直连失败后的重试代理默认也是 `http://127.0.0.1:5337`（`-Proxy` 可覆盖）。

若脚本已选代理仍无流量，在抓包工具中确认：监听端口一致、代理类型为 HTTP、并已开启**捕获本机 / localhost（127.0.0.1）**。
