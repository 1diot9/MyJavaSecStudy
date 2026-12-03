# Tomcat CVE 实验环境（建设中）

在本机为 16 个 Tomcat CVE 各准备一对「易受影响版本 / 修复版本」实例，用来对照调试。每个实例有独立的 HTTP 端口和 JDWP 调试端口，可以用 Docker Compose 启动，也可以不经 Docker 直接在本机启动。只有部分案例完成了漏洞触发验证，各案例的触发条件和验证状态记录在 `case.json` 的 `conditions`、`status` 字段。

## 环境要求

- Python 3.12；Windows 可用 PowerShell 或 Git Bash，Docker 方式也可使用 Linux/macOS 的 Bash。
- Docker 方式：Docker Desktop 与 Compose，能访问 Apache 归档和 Docker Hub。
- 本机方式：JDK 11 以上（推荐 17）。默认查找 `D:\sec_software\jdks\jdk-17.0.16`、`jdk-17.0.12`，也可以用环境变量 `LAB_JAVA_HOME` 或 `JAVA_HOME` 指定。

## 项目结构

```
tomcat-vuln-lab/
├── AGENTS.md                  实验脚本的编写约定
├── Dockerfile                 所有案例共用的镜像：Temurin 17 + 指定版本 Tomcat + lab 应用 + 案例配置
├── app/
│   ├── lab/                   实验应用，部署为 /lab
│   └── cve-config/<CVE>/      个别案例的额外配置，容器启动时由 entrypoint.sh 写入 /opt/tomcat
├── cases/
│   ├── index.json             案例名单
│   └── <CVE>/
│       ├── case.json          版本对、HTTP 与调试端口、触发条件、验证状态
│       └── compose.yml        vulnerable、fixed 两个 profile 的服务定义
├── proxy/                     Nginx 配置模板
├── scripts/                   见「脚本用法」
├── artifacts/                 prepare.py 下载的 Tomcat 二进制包和源码包
├── sources/                   解压后的源码 apache-tomcat-<版本>-src，只读挂载进容器
└── runtime/host/<CVE>/<模式>/  本机方式的运行目录
```

- `artifacts/` 中的 Tomcat 下载包、`sources/` 和 `runtime/` 是下载或生成的内容，已在 `.gitignore` 中；项目压缩包和 Python 缓存也不会提交。`artifacts/` 里的两个 JSTL 包 `taglibs-standard-*-1.2.5-migrated-0.0.1.jar` 是 Docker 构建依赖，由项目提供。
- `proxy/stream.conf.template` 是四层转发，供 CVE-2023-45648、CVE-2023-46589 的 `compose.yml` 使用；`proxy/default.conf.template` 是反向代理，目前没有被引用。

`app/lab` 的页面：

| 文件 | 用途 |
| --- | --- |
| `error.jsp` | 用请求参数 `message` 返回 400 错误页（CVE-2022-45143） |
| `trailer.jsp` | 读完请求体，回显 `marker`（CVE-2023-45648、CVE-2023-46589） |
| `multipart.jsp`、`WEB-INF/web.xml` 里的 `/lab/multipart` | 调用 `request.getParts()`（CVE-2023-24998 的入口） |
| `parts48988.jsp`、`/lab/parts48988` | 解析 multipart 后回报部件数和堆占用（CVE-2025-48988） |
| `probe.jsp` | 回显请求方法、路径和 `marker` |
| `level1/who.jsp`、`level1/level2/who.jsp`、`level1/level2/level3/who.jsp` | 回报请求者身份；level3 页另含 `secret-level3-65182` 标记（CVE-2026-65182） |
| `session.jsp` | 回报会话状态（CVE-2025-24813） |
| `forwarded.jsp` | 新建会话并回报 `isSecure`、`scheme`、`serverPort`、`remoteAddr`、`X-Forwarded-Proto` 和会话 ID；带 `rotate=1` 时先 `changeSessionId()`（CVE-2023-28708） |
| `tag52318-single.jsp`、`tag52318-dual.jsp` | JSTL `c:out` 页面（CVE-2024-52318） |
| `recycle-plant.jsp`、`recycle-inner.jsp`、`recycle-multipart.jsp`、`recycle-probe.jsp` | 先写入再探测请求属性的残留（CVE-2023-42795） |

`app/cve-config/` 是 `entrypoint.sh` 在容器启动时为各案例写入的配置：

| 案例 | 容器启动时的配置 |
| --- | --- |
| CVE-2022-45143 | Host 使用 `JsonErrorReportValve` |
| CVE-2023-42795 | 复制 `context.xml`、`web-inject.xml` 或 `web-realistic.xml`、`lab-fault.jar`（构建镜像时由 `java/lab/fault/*.java` 编译）；`realistic` 档改用用户 `labtomcat` 运行 |
| CVE-2024-52318 | 复制 `context.xml`、`web.xml`（`enablePooling=true`）和 JSTL 包 |
| CVE-2023-28708 | 复制 `web.xml`（`RemoteIpFilter` 映射到 `/*`，参数取默认值） |
| CVE-2024-50379、CVE-2025-24813、CVE-2025-55752 | DefaultServlet 设为可写（`readonly=false`）；24813 另加 `PersistentManager` 和 `FileStore`，55752 另加 `RewriteValve` 和 `rewrite.config` |
| CVE-2026-65182 | 复制 `web.xml`（BASIC login-config）、`context.xml`（`LabConstraintsValve`，构建镜像时由 `java/lab/security65182/*.java` 编译成 `lab-65182-constraints.jar`，容器启动时复制到 `lib/`）和 `tomcat-users.xml`（admin、user 两个明文密码用户） |

## 脚本用法

命令都在项目根目录执行。`<CVE>` 不区分大小写，可选值见「案例一览」。

### Docker 方式

```powershell
.\scripts\start.ps1 <CVE> [-Mode vulnerable|fixed] [-Proxy http://127.0.0.1:10808]
.\scripts\logs.ps1 <CVE>
.\scripts\stop.ps1 <CVE>
```

| 脚本 | 作用 |
| --- | --- |
| `start.ps1` | 对指定模式运行 `prepare.py`，再执行 `docker compose up -d --build` |
| `logs.ps1` | 跟随显示该案例两个模式的日志（最近 100 行），Ctrl+C 退出 |
| `stop.ps1` | 执行 `docker compose down`，停止并移除两个模式的容器 |

- `-Mode` 默认 `vulnerable`，两个模式要各运行一次 `start.ps1`。
- `-Proxy` 只用于宿主机下载 Tomcat 制品，不改变 Docker 的代理设置。
- 镜像名为 `tomcat-cve-lab:<版本>`，Compose 项目名为 `lab-<cve 小写>`。

Bash 入口（Linux、macOS 或 Windows Git Bash）：

```bash
bash scripts/start.sh CVE-2023-45648 --mode vulnerable
bash scripts/start.sh CVE-2023-45648 --mode fixed --proxy http://127.0.0.1:10808
bash scripts/logs.sh CVE-2023-45648
bash scripts/stop.sh CVE-2023-45648
```

`--mode` 默认为 `vulnerable`；`--proxy` 可省略，直连下载失败时会使用 `http://127.0.0.1:10808` 重试。默认使用 `python3`，Windows Git Bash 使用 `python`；可通过 `PYTHON` 环境变量指定 Python 3.12 解释器。

### 本机方式

```powershell
.\scripts\start_host.ps1 <CVE> [-Mode vulnerable|fixed|both] [-Proxy http://127.0.0.1:10808]
.\scripts\stop_host.ps1 <CVE> [-Mode vulnerable|fixed|both]
python scripts\host_lab.py start|stop|prepare [<CVE>] [vulnerable|fixed|both]
```

| 脚本 | 作用 |
| --- | --- |
| `start_host.ps1` | 对每个模式运行 `prepare.py`，再调用 `host_lab.py start`。`-Mode` 默认 `both` |
| `stop_host.ps1` | 调用 `host_lab.py stop`。`-Mode` 默认 `both` |
| `host_lab.py` | `prepare` 只生成运行目录；`start` 生成后启动，实例已在运行则跳过；`stop` 运行 `shutdown.bat` 并结束残留进程。`<CVE>` 默认 `CVE-2024-50379`，模式默认 `both` |

`host_lab.py` 把 `artifacts/apache-tomcat-<版本>.tar.gz` 解压到 `runtime/host/<CVE>/<模式>/`，把 `app/lab` 复制为 `webapps/lab`，把 `server.xml` 的 HTTP 端口改成 `case.json` 里的端口（关闭端口是 HTTP 端口减 40），再写入 `bin/setenv.bat` 设定 JDK 和 JDWP 参数。标准输出写到运行目录的 `logs/lab-stdout.log`。

Windows Git Bash 也可运行 `bash scripts/start_host.sh CVE-2024-50379 --mode both` 和 `bash scripts/stop_host.sh CVE-2024-50379 --mode both`。启动脚本支持 `--proxy URL`，默认使用 `python`，可用 `PYTHON` 覆盖。本机实现依赖 Windows 命令和 Tomcat 的 `.bat` 文件，不支持 Linux/macOS。

本机方式不执行 `entrypoint.sh` 的案例配置，也没有 CVE-2023-45648、CVE-2023-46589 前面的 Nginx 转发，目前只给 CVE-2024-50379 做了配置（DefaultServlet 可写、开启 `sun.io.useCanonCaches`）。其他案例请用 Docker 方式。本机方式下 HTTP 与 JDWP 端口监听所有网卡，只靠 Windows 防火墙隔离。

### 下载制品：prepare.py

```powershell
python scripts\prepare.py <CVE> <vulnerable|fixed> [--proxy http://127.0.0.1:10808]
```

从 `https://archive.apache.org/dist/tomcat/` 下载 `apache-tomcat-<版本>.tar.gz` 和 `apache-tomcat-<版本>-src.tar.gz` 到 `artifacts/`，用官方 `.sha512` 校验，再把源码包解压到 `sources/apache-tomcat-<版本>-src` 并写入 `.lab-sha512` 标记。已存在且校验通过的文件会跳过。两个位置参数都必填，一次只处理一个模式；镜像构建和本机方式都依赖这里下载的文件。

### 请求脚本：scripts/<CVE>/

```powershell
python scripts\CVE-2023-45648\normal.py
python scripts\CVE-2023-45648\poc.py
```

`poc.py` 构造能触发漏洞差异的请求，`normal.py` 发送普通请求作对照。脚本不接收命令行参数，运行后依次选择：

1. 目标：`vulnerable`、`fixed` 或 `both`，菜单里带版本和 `127.0.0.1` 端口。
2. 出口：直连、本机代理 `http://127.0.0.1:5337` 或自定义代理地址。只有带抓包功能的脚本才有这一步。
3. 请求包：`all` 按顺序发送该脚本的全部请求包，其余选项只发一个。

发送后打印请求和响应，回到第 1 步。输入 `q`、EOF 或 Ctrl+C 退出。

| 案例 | 入口 | `normal.py` | `poc.py` | 备注 |
| --- | --- | --- | --- | --- |
| CVE-2023-24998 | `/lab/multipart`、`/lab/parts48988` | `probe`、`upload`、`limit`、`all` | `count`、`cpu`、`memory`、`leak`、`all` | `leak` 在 10.1.4 留下约 1 万个临时文件，见下 |
| CVE-2023-42795 | `/lab/recycle-*.jsp` | `probe` | `plant`、`multipart`、`probe`、`leak`、`multipart-leak` | 目标菜单是 `vulnerable_inject`、`vulnerable_realistic`、`fixed`、`both`，`both` 向三个实例都发送 |
| CVE-2023-45648 | `/lab/trailer.jsp` | `get`、`chunked`、`all` | `outer`、`decoy`、`split`、`all` | 只直连，没有出口菜单 |
| CVE-2023-46589 | `/lab/trailer.jsp` | `get`、`chunked`、`all` | `outer`、`trailer`、`split`、`all` | 只直连，没有出口菜单 |
| CVE-2024-50379 | `/lab/probe.jsp`；根路径下的 `.Jsp` | `probe`、`put-txt`、`all` | `put-check`、`race`、`verify`、`all` | `race` 是并发竞态，是否命中取决于并发和负载 |
| CVE-2024-52318 | `/lab/tag52318-*.jsp` | `single`、`all` | `dual`、`warm-safe`、`all` | |
| CVE-2025-24813 | `/lab/session.jsp` | `session`、`put`、`all` | `put`、`trigger`、`all` | |
| CVE-2025-48988 | `/lab/parts48988` | `probe`、`upload`、`ten`、`all` | `count`、`memory`、`flood`、`all` | `flood` 见下 |
| CVE-2025-55752 | `/lab/download` | `probe`、`public`、`all` | `traverse`、`put`、`all` | |
| CVE-2026-65182 | `/lab/level1/**/who.jsp` | `public`、`gate`、`admin`、`all` | `anonymous`、`wrongrole`、`all` | 约束由 `LabConstraintsValve` 按固定顺序注册，见下 |
| CVE-2022-45143 | `/lab/error.jsp` | `plain`、`html`、`notfound`、`all` | `quote`、`backslash`、`control`、`inject`、`all` | |
| CVE-2023-28708 | `/lab/forwarded.jsp` | `session`、`forwarded-http`、`all` | `forwarded-https`、`rotate`、`all` | |

CVE-2026-65182 的 web.xml 声明顺序在部署时会丢失：`WebXml.getSecurityConstraints()` 返回 HashSet 且 `SecurityConstraint` 未重写 hashCode，约束在 `context.findConstraints()` 里的顺序由每次 JVM 启动的身份哈希决定，绕过是否触发是随机事件（实测 6 次重启 5 次 200、1 次 401）。靶场因此不用 web.xml 声明约束，改由 `LabConstraintsValve` 在 context 启动时按 [admin, public] 固定顺序调用 `context.addConstraint()`，与上游回归测试 `TestRealmBase#testOverlappingConstraints` 一致：admin 角色约束在前且更长前缀 `/level1/level2/level3/*` 排在 `/level1/*` 之前，无 auth-constraint 的放行约束（`/level1/level2/*`）在后。10.1.57 对最深层页面匿名返回 200（凭据校验被整体跳过），10.1.59 返回 401；wrongrole 凭据在 10.1.57 仍得 200，在 10.1.59 认证通过但角色不足返回 403。

CVE-2025-48988 的 `compose.yml` 把堆上限定为 256MB（`-Xmx256m`），`flood` 才能在本机打出 OOM。`flood` 之后 10.1.41 可能自行恢复，也可能不再处理连接；未恢复时重建容器，重建还会清掉 `work/Catalina/localhost/lab/` 下残留的 `upload_*.tmp`：

```powershell
docker compose -f cases\CVE-2025-48988\compose.yml --profile vulnerable up -d --force-recreate vulnerable
```

经本机代理发送时，代理会缓冲整个请求体，`flood` 的挂起阶段观察不到部件驻留；要看这一阶段请选直连。

CVE-2023-24998 的包都是单个请求，入口是 `/lab/multipart`。10.1.5 起部件数上限取 Connector 的 `maxParameterCount`（代码默认 10000），10.1.4 没有上限：

- `count`：先发 10000 个部件再发 10001 个。两个版本都接受 10000 个；10001 个时 10.1.4 全部解析，10.1.5 返回 400 `FileCountLimitExceededException`。
- `cpu`：20 万个 1 字节部件（约 17 MB）。10.1.4 的工作线程被占用约 13 秒，10.1.5 约 1 秒。
- `memory`：20 万个空部件。10.1.4 的堆驻留增加约 379 MB，10.1.5 最多约 19 MB。
- `leak`：2 万个字段型部件。10.1.4 被 `maxParameterCount` 拒绝时部件已全部解析，之后 9999 个 `upload_*.tmp` 不会删除；10.1.5 没有残留。

`cpu`、`memory`、`leak` 在 Docker 靶场上会用只读的 `docker exec` 读取容器的 CPU 时间和临时文件数，本机方式下自动跳过。清理泄漏的临时文件：

```powershell
docker exec lab-cve-2023-24998-vulnerable-1 sh -c "find work/Catalina/localhost/lab -name 'upload_*.tmp' -delete"
```

不要用高并发的大部件请求压这两个实例。10.1.4 很快就会把堆耗尽；10.1.5 虽然每个请求只解析 10000 个部件，但大量并发请求留下的临时文件要清理很久，实验中 220 路并发后过了数分钟才恢复响应。

CVE-2023-42795 另有一个非交互自测，要求三个容器已按默认名称启动；全部通过时返回 0，否则返回 1：

```powershell
python scripts\CVE-2023-42795\selftest.py
```

### 公共库

| 模块 | 内容 |
| --- | --- |
| `labhttp.py` | 读取 `case.json`（`load_case`、`mode_options`、`targets`）、菜单 `choose`、原始 socket 发送与响应拆分 |
| `labhttp_client.py` | 出口菜单 `choose_proxy`、`exchange`、`send_raw`、`send_keep_alive_sequence`，以及请求和响应的打印 |

两者只被请求脚本导入，不单独运行。新增脚本的约定见 `AGENTS.md`。

### 其他脚本

| 脚本 | 作用 |
| --- | --- |
| `generate.py` | 最初的骨架生成器，按脚本内写死的 16 个案例重写 `cases/<CVE>/case.json`、`compose.yml` 和 `cases/index.json`（CVE-2023-28708 的端口在条目里显式给出）。重新运行会覆盖之后的手工修改：45648、46589 的 Nginx 与端口，42795 的三实例，48988 的 `-Xmx256m`，以及各案例的 `status`。只在需要重建骨架时运行 |
| `entrypoint.sh` | 容器入口，不需要手动运行。启动前按 `LAB_CASE` 写入上文的案例配置，再执行 `catalina.sh run` |

## 案例一览

端口按 `vulnerable` / `fixed` 的顺序列出。

| 案例 | 易受影响 | 修复对照 | HTTP 端口 | 调试端口 | 备注 |
| --- | --- | --- | --- | --- | --- |
| CVE-2022-45143 | 10.1.1 | 10.1.2 | 18104 / 18105 | 15029 / 15030 | 错误报告经 `JsonErrorReportValve` 输出 JSON，见下 |
| CVE-2023-24998 | 10.1.4 | 10.1.5 | 18096 / 18097 | 15021 / 15022 | `leak` 包会留下临时文件 |
| CVE-2023-28709 | 10.1.7 | 10.1.8 | 18098 / 18099 | 15023 / 15024 | 无脚本 |
| CVE-2023-42795 | 10.1.13 | 10.1.14 | 18088、18110 / 18089 | 15013、15035 / 15014 | `vulnerable` 模式同时启动 inject 和 realistic 两个实例 |
| CVE-2023-45648 | 10.1.13 | 10.1.14 | 24648 / 24649 | 34650 / 34651 | 入口是 Nginx stream 转发，Tomcat 的 8080 不发布到本机 |
| CVE-2023-46589 | 10.1.15 | 10.1.16 | 26589 / 26590 | 36591 / 36592 | 入口是 Nginx stream 转发，Tomcat 的 8080 不发布到本机 |
| CVE-2024-50379 | 10.1.33 | 10.1.34 | 18092 / 18093 | 15017 / 15018 | 需要大小写不敏感的文件系统，用本机方式启动 |
| CVE-2024-52318 | 10.1.31 | 10.1.33 | 18090 / 18091 | 15015 / 15016 | 10.1.32 未正式发布 |
| CVE-2024-56337 | 10.1.34 | 10.1.35 | 18094 / 18095 | 15019 / 15020 | 无脚本；10.1.33 用 CVE-2024-50379 的 `vulnerable` 模式 |
| CVE-2025-24813 | 10.1.34 | 10.1.35 | 18084 / 18085 | 15009 / 15010 | |
| CVE-2025-48988 | 10.1.41 | 10.1.42 | 18100 / 18101 | 15025 / 15026 | 堆上限 256MB |
| CVE-2025-55752 | 10.1.44 | 10.1.45 | 18086 / 18087 | 15011 / 15012 | |
| CVE-2026-29146 | 10.1.52 | 10.1.53 | 18106 / 18107 | 15031 / 15032 | 无脚本 |
| CVE-2026-34486 | 10.1.53 | 10.1.54 | 18108 / 18109 | 15033 / 15034 | 无脚本 |
| CVE-2026-65182 | 10.1.57 | 10.1.59 | 18102 / 18103 | 15027 / 15028 | 10.1.58 未正式发布 |
| CVE-2023-28708 | 10.1.5 | 10.1.6 | 28708 / 28709 | 38710 / 38711 | |

CVE-2022-45143 的包都是单个 GET。`/lab/error.jsp` 把 `message` 参数原样交给 `response.sendError(400, msg)`，Host 上的 `JsonErrorReportValve` 负责输出：10.1.1 把 `type`、`message`、`description` 直接拼进 JSON，10.1.2 起经 `JSONFilter.escape` 把控制字符、`"`、`\` 转义为 `\uXXXX`。

- `quote`：`hello"test`。10.1.1 返回 `"message": "hello"test"`，不是合法 JSON；10.1.2 返回 `"message": "hello\u0022test"`。
- `backslash`：`C:\Users\admin`。10.1.1 返回原始反斜杠（`\U` 是非法转义）；10.1.2 返回 `C:\u005CUsers\u005Cadmin`。
- `control`：`line1\nline2`（URL 编码为 `%0A`）。10.1.1 在 JSON 字符串里输出原始换行；10.1.2 返回 `line1\u000Aline2`。
- `inject`：`x","injected":"pwned`。10.1.1 的响应是合法 JSON，但顶层多出 `"injected": "pwned"`；10.1.2 仍只有 `type`、`message`、`description`，注入内容留在 `message` 值里。

`normal.py` 的 `plain`、`html`、`notfound` 在两个版本上输出相同：不含特殊字符的消息、含 `<` `&` 的消息（两版本都不做 HTML 转义）、不存在的 JSP（404，消息由 Tomcat 生成）都是三字段的合法 JSON。

脚本只把 `Content-Type` 为 `application/json` 的响应当作 Valve 生效，否则提示改用 Docker 方式；请求固定带 `Accept-Language: en`，避免本地化文案随请求变化。不带 `message` 参数访问 `/lab/error.jsp` 时两版本不同：10.1.1 返回 `"message": "null"`，10.1.2 的 `JSONFilter.escape(null)` 抛出的 NPE 被 `ErrorReportValve` 吞掉，响应体为空（10.1.59 起有空值保护），脚本没有收录这一项。

CVE-2023-28708 的包都是不带 Cookie 的 GET，入口是 `/lab/forwarded.jsp`。10.1.5 的 `RemoteIpFilter` 认出 `X-Forwarded-Proto: https` 后只改了包装器自己的 secure 标志，会话 Cookie 仍按明文连接的 `isSecure()` 生成；10.1.6 起把标志写回底层 Request。

- `normal.py` 的 `session`（不带 `X-Forwarded-Proto`）和 `forwarded-http`（`X-Forwarded-Proto: http`）在两个版本上输出相同：`isSecure=false`，`Set-Cookie: JSESSIONID=…; Path=/lab; HttpOnly`。
- `poc.py` 的 `forwarded-https`：10.1.5 在 28708 返回 `isSecure=true`、`scheme=https`，`Set-Cookie` 却没有 `Secure`；10.1.6 在 28709 返回 `JSESSIONID=…; Path=/lab; Secure; HttpOnly`。
- `rotate`：先新建会话，再带该 Cookie 访问 `/lab/forwarded.jsp?rotate=1`，页面调用 `request.changeSessionId()` 重新下发 Cookie。10.1.5 的新 Cookie 同样没有 `Secure`，10.1.6 有。

`RemoteIpValve` 不受这个问题影响（10.1.5 的 Valve 直接对底层 Request 调 `setSecure(true)`），所以靶场配置的是 Filter。Filter 只在 `request.getRemoteAddr()` 匹配 `internalProxies` 时处理转发头，Docker 方式下容器看到的是 compose 网络网关（实测 `172.20.0.1`，在默认正则的 172.16/12 内）。判定看的是原始响应头里的 `Secure` 属性，脚本会单独打印 `Set-Cookie`；不要用浏览器是否回传 Cookie 来判断。

## 代理

项目里有四处网络出口，配置互不通用：

| 用途 | 配置方式 |
| --- | --- |
| 下载 Tomcat 制品 | PowerShell 启动脚本的 `-Proxy`、Bash 启动脚本的 `--proxy`，或 `prepare.py` 的 `--proxy`。启动脚本未指定代理且直连失败时，自动改用 `http://127.0.0.1:10808` 重试；`prepare.py` 本身不重试 |
| 拉取基础镜像 | Docker Desktop 设置里的 daemon 代理 |
| 构建镜像时 buildx 访问 Docker Hub | 不使用 daemon 代理。Docker Hub 直连不通时，先在当前终端设置环境变量再运行 `start.ps1` |
| 请求脚本抓包（Reqable 等） | 脚本内的「选择出口」，默认代理是 `http://127.0.0.1:5337`；抓包工具要开启捕获本机（127.0.0.1）流量 |

```powershell
$env:HTTP_PROXY = 'http://127.0.0.1:10808'; $env:HTTPS_PROXY = 'http://127.0.0.1:10808'
```

## 调试

- Docker 方式的 JDK 是容器内的 Temurin 17，HTTP 与 JDWP 端口只发布到 `127.0.0.1`。
- 在 IDEA 中把 `sources/apache-tomcat-<版本>-src/java` 设为源码根目录，远程 Attach `localhost:<调试端口>`。
- 源码目录以只读方式挂载到容器的 `/workspace/tomcat`，只用于阅读和调试，实际运行目录是 `/opt/tomcat`。修改源码不会改变运行的字节码，项目目前没有重新构建的流程。
- JDWP 可以完全控制 JVM，不要把调试端口转发到不可信网络。
