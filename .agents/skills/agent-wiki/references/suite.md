# 01 · 让 Agent 部署 LLM Wiki 与图片 MCP

[复制完整任务](../assets/agent-deploy.txt) · [原版 v0.6.13](https://github.com/nashsu/llm_wiki/releases/tag/v0.6.13) · [摄取与图片索引](builder.md) · [故障处理](operations.md)

目标是让已获授权的 Agent 操作系统、桌面、网络和测试工具。下列命令供 Agent 执行。管理员不需要照着输命令。只有终端的 Agent 可以部署 MCP，首次设置原版桌面和检查活动面板还需要能操作目标桌面的执行环境。已有可用的原生 Wiki 时跳过所有初始化。

## 1　发现环境并留后路

优先使用可信的现有检出。全新部署在长期路径中克隆，记录版本，检查系统、用户目录、现有项目、域名与备份。操作账号为项目属主，禁止用 root 运行桌面和 MCP。先保留有权限保护的项目及状态快照，确认可恢复。不要把项目放进代码目录，也不要向公开仓库提交资料。

~~~bash
git clone https://github.com/Runaway520/Agent-wiki.git
cd Agent-wiki
git rev-parse HEAD
uname -sm
id -u
python3 --version
python3 deploy.py doctor
~~~

目标用 Python 3.12，系统自带版本不合适时使用批准的软件源安装独立解释器。后面的 python3 均指这一路径。doctor 只读输出诊断线索，工具缺失按实际部署分支解决。检查占用 8765 的已有服务，遇到旧版本先读[迁移步骤](operations.md)，不可重复覆盖。选用两个变量，PROJECT 是原版打开的根目录，ORIGIN 是浏览器访问管理入口的完整源地址，不含路径。取值来自已授权环境。

~~~bash
export PROJECT="$HOME/Knowledge/team"
export ORIGIN="http://127.0.0.1:8765"
export STATE="$HOME/.local/state/agent-wiki"
python3 deploy.py doctor --project "$PROJECT"
~~~

本机验证使用以上回环地址。员工远程使用时，安装前把 ORIGIN 换成真实的 https://knowledge.example.org 并按第 5 节接入 TLS。检测到多个项目时以获授权的路径为准，不猜。项目根目录至少含 schema.md、wiki/ 和 raw/sources/。对已有项目绝不传 --new-project。

## 2　按操作系统安装

**Agent 必须先识别目标机。** 执行 python3 deploy.py plan 仅看匹配结果，fetch 仅下载校验，auto 负责集成安装。Windows 改为 py -3.12。优先使用整合包根目录的同名文件，其次使用[本仓库的 Releases](https://github.com/Runaway520/Agent-wiki/releases/tag/wiki-v0.6.13)，下载不可达时才尝试上游官方同名文件。需要严格只从本仓库下载时设置 AW_MIRROR_ONLY=1。校验不符立即停止。禁止不匹配时借用其他架构安装包。

| 目标 | CPU | 安装文件 |
| --- | --- | --- |
| Windows | x64 | MSI，系统级安装 |
| macOS | Apple Silicon | arm64 DMG，用户目录安装 |
| Debian、Ubuntu | x64 或 ARM64 | 对应架构 DEB，由 apt-get 处理 |
| Fedora、RHEL 系 | x64 或 ARM64 | 对应架构 RPM，由 dnf 处理 |

**Windows 全新环境**　以部署用户的 PowerShell 执行。若缺 Python、Git 或 WebView2，Agent 先通过获批的软件目录或 winget 查询并安装匹配的发行包，检查 py -3.12、Git 和 WebView2。先探测已有安装、便携版和登录启动项。MSI 为所有用户安装，使用获准的安装权限。自动安装使用 msiexec /i、/qn、/norestart。用户态服务用当前用户登录项启动，退出会话后不保证在线。登录项位于 HKCU 的 Software\Microsoft\Windows\CurrentVersion\Run，名称为 AgentWikiDesktop、AgentWikiMCP。状态文件在当前用户目录的 .local\state\agent-wiki。对项目目录和凭据使用仅属主可读的 Windows ACL。

~~~powershell
$Project = Join-Path $HOME 'Knowledge\team'
$Origin = 'http://127.0.0.1:8765'
py -3.12 deploy.py doctor --project $Project
py -3.12 deploy.py plan
py -3.12 deploy.py auto --desktop gui --new-project --project $Project --origin $Origin
Invoke-RestMethod "$Origin/health"
~~~

已有 Windows 项目只用 py -3.12 deploy.py auto --project $Project --origin $Origin。第 4 节命令可替换为下列 PowerShell 形式，签发前确认目标文件不存在且目录 ACL 仅允许部署账号，不通过聊天分发。

~~~powershell
$State = Join-Path $HOME '.local\state\agent-wiki'
function Invoke-WikiManager { & .\.server\Scripts\python.exe suite.py --project $Project --state $State @args }
Invoke-WikiManager scan
$Vault = New-Item -ItemType Directory -Path (Join-Path $HOME ([guid]::NewGuid().ToString()))
Invoke-WikiManager issue admin maintainer01 | Set-Content -Encoding ascii -LiteralPath (Join-Path $Vault.FullName 'admin.token')
Invoke-WikiManager issue reader reader01 | Set-Content -Encoding ascii -LiteralPath (Join-Path $Vault.FullName 'reader.token')
~~~

**已有原版和项目，Linux 或 Mac 都走这条最短路径。** 先确认原版能打开并写入该项目。无须二次安装、再次导入资料或另建模型库。已有的管理桌面网页可用 --wiki https://desktop.example.org/vnc.html 添加快捷入口，此参数不会创建桌面。

~~~bash
python3 deploy.py auto --project "$PROJECT" --origin "$ORIGIN"
~~~

### Linux 服务器维护（仅管理员）

Linux 服务器建议搭配 noVNC，管理员可在浏览器中维护 LLM Wiki 桌面。员工照常通过 MCP 查询，无需安装或登录 noVNC。

- **已有服务器**　先识别项目属主、现有图形会话和受控维护入口。已有 noVNC 时复用。若需新增，先确认维护的是运行 LLM Wiki 的同一桌面，避免重复启动实例。已有可用桌面时无需为员工接入另装 noVNC。
- **无桌面新装**　以下 Debian / Ubuntu 步骤由 TigerVNC 提供桌面，noVNC 提供浏览器访问。默认脚本将 VNC 5909 和网页 6080 限制在服务器回环地址。管理员通过下方 SSH 隧道连接，不将桌面作为员工 MCP 入口，不向公网开放这两个端口。
- **交付验收**　管理员确认浏览器内能打开正确项目，再关闭浏览器、断开管理隧道。保留服务器桌面会话和 MCP 服务运行。员工从独立客户端用个人 reader 身份查询已发布样例并核对原图。记录结果，员工说明中只交付 MCP 接入信息，不附管理链接或密码。

**全新 Linux，Debian / Ubuntu 系。** 固定版本提供 amd64 和 arm64 deb。先检查 apt 仓库、磁盘、Python、用户 systemd 会话。具备相应授权时按需补包，sudo -n 失败不得在聊天索要密码。只有缺少桌面时才安装第二行的软件。若 git 或 Python 不存在，先补齐再执行第 1 节。

~~~bash
sudo -n apt-get update
sudo -n apt-get install -y git python3 python3-venv python3-pip curl ca-certificates dbus-user-session
sudo -n apt-get install -y tigervnc-standalone-server tigervnc-tools openbox novnc websockify dbus-x11 fonts-noto-cjk
systemctl --user list-jobs
loginctl show-user "$USER" -p Linger
~~~

没有桌面时执行以下命令。已有本地图形桌面改为 --desktop gui。Linux 图形模式采用 XDG 登录自启。全新 headless 模式使用 systemd 用户服务启动 TigerVNC、Openbox、LLM Wiki 与 noVNC。授权允许无人登录运行时开启 linger，并检查重启后的可用性。仅在全新实例执行一次。

~~~bash
python3 deploy.py auto --desktop headless --new-project --project "$PROJECT" --origin "$ORIGIN"
sudo -n loginctl enable-linger "$USER"
systemctl --user is-active aw-desktop aw-browser agent-wiki
curl -fsS http://127.0.0.1:6080/vnc.html -o /dev/null
~~~

在获准的管理终端建立隧道，使用已有且已验证主机密钥的 SSH 别名。打开本地浏览器 http://127.0.0.1:16080/vnc.html ，由可控浏览器 Agent 安全填入远端 ~/.local/state/agent-wiki-desktop/initial-password 中的 VNC 凭据。限制为属主可读，移交到批准的秘密库。无需打开公网 VNC。桌面控制等同于项目属主权限，禁止向员工提供。

~~~bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:16080:127.0.0.1:6080 wiki-admin
~~~

**Fedora / RHEL 系**　先通过 dnf 确认 Python 3.12、pip、git、GTK 与 WebKitGTK 的可用性。使用已有图形会话时执行上一节 auto 命令并改用 --desktop gui。RPM 依赖由 dnf 求解。无桌面自动化脚本按 Debian 的 TigerVNC 命令与路径编写，其他发行版先查询相应发行版官方说明，建立受管图形会话后按已有入口接入。不要在不兼容的包管理器上尝试跨平台安装。

**全新 macOS，Apple Silicon。** 通过受信软件源准备 Git、Python 3.12。已授权使用 Homebrew 且有缺项时可执行 brew install python@3.12 git。以已登录的图形用户运行。安装器校验官方 arm64 DMG、签名和 Gatekeeper 评估，再安装到 ~/Applications。不得绕过系统安全提示。Intel Mac 没有本项目固定版本的自动安装包，先验证可用的原版，再按已有项目接入。

~~~bash
uname -m
launchctl print "gui/$(id -u)" >/dev/null
python3 deploy.py auto --desktop gui --new-project --project "$PROJECT" --origin "$ORIGIN"
launchctl print "gui/$(id -u)/org.agentwiki.desktop"
launchctl print "gui/$(id -u)/org.agentwiki.mcp"
~~~

Mac 使用当前用户的 LaunchAgents，登录后启动。退出图形会话会影响可用性。Mac 本地直接打开原版，浏览器可访问 MCP 的审核入口。若要远程操作原版桌面，使用现有受管的远程桌面方案，不把桌面服务开放到公网。

**各平台共同的执行边界。** auto 复用原版，或在明确选定全新桌面时下载校验官方安装包。--new-project 只在新目录写入兼容的项目骨架。auto 在 .server 中安装依赖并做合成测试，注册 MCP 自启，默认每 10 秒扫描已生成的 Markdown。桌面内的打开项目、模型、资料摄取、TLS 与员工授权由 Agent 继续执行以下步骤。需要拆分排错时，可分别使用 deploy.py install-wiki、init、desktop、install --watch，先查看各子命令 --help。禁止重复运行安装器覆盖现有状态。

## 3　确认项目与 MCP 访问

1. Agent 使用获准的桌面会话，在原版欢迎页点“打开项目”，选 PROJECT。兼容骨架还需要在原版中打开登记。如果未建立骨架，也可以用原版“创建新项目”选择模板和父目录，之后只走已有项目分支。核对标题、根目录及 purpose.md 与 schema.md。
2. 不在 LLM Wiki 中配置或更改大语言模型、服务商、模型接口、API Key 或令牌。不得索取、生成或写入这些凭据。缺少原版摄取能力时，使用合成 Markdown 验证 Agent-Wiki，单列摄取未验证。
3. 仅当已有可用且获准的摄取能力时，从资料源导入[合成样例](builder.md)，检查活动面板和来源页正文。
4. 若资料由受控程序放入 raw/sources/，在设置中同时核实目录监听、自动摄取和允许的文件范围。优先使用资料源导入，避免同一文件走两个入口。MCP 的 --watch 只观察 wiki/ 下的 Markdown，不能触发原版推理。
5. 安装后配置原版访问，按下节单独验收。原版 rescan 只触发重扫，必须继续验证实际页面。

### 安装后开启 LLM Wiki 内置 MCP

由获准操作桌面的 Agent 执行。无法操作时，主动将以下步骤发给用户，引导其在安装 LLM Wiki 的电脑上完成。不要索取明文令牌或含密钥的截图。

1. 打开目标项目，进入 **设置 → API + MCP**。只查看授权状态，不读取或展示凭据。无有效授权则跳过原版服务启用并报告，继续验证独立的员工 MCP。
2. 已有有效授权时，关闭 **允许无 token 访问**，勾选 **启用本地 HTTP API**，向下滚动勾选 **启用 MCP 访问**。点击 **保存** 并确认运行状态。保持本机访问，不自动扩大监听范围。
3. 使用已有的受信任维护端连接。原版内置 MCP 使用 Node.js 20+ 和本机入口，HTTP API 地址不能当作 MCP 地址。
4. 调用 `llm_wiki_projects` 核实项目，再用 `llm_wiki_read_file` 读取已获准的 Wiki 页面。仅健康检查通过不足以证明可用。
5. 若客户端缺少授权、入口或运行环境，标明具体阻塞项。不要为排障修改大模型设置或绕过认证。
6. 原版 MCP 仅给获准维护端，不按 Agent-Wiki 的发布状态过滤。员工只接入下节的 agent_wiki，使用独立 reader 令牌。Agent-Wiki 直接读取项目文件，原版 MCP 与员工 MCP 各自验收，不能互相替代。

[原版 MCP 配置和工具](https://github.com/nashsu/llm_wiki/blob/v0.6.13/mcp-server/README.md) · [设置页实现](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/components/settings/sections/api-server-section.tsx)

## 4　项目授权与最小权限

先在隔离环境完成下列步骤。shell 函数仅在当前会话生效。每人一个独立名字，重复签发会失败。优先把输出流直接交给批准的秘密管理器。下例使用私有新目录暂存，令牌绝不写入仓库、终端记录或聊天。

~~~bash
aw() { .server/bin/python suite.py --project "$PROJECT" --state "$STATE" "$@"; }
umask 077
SECRETS=$(mktemp -d "$HOME/.aw-credentials.XXXXXXXX")
aw issue admin maintainer01 > "$SECRETS/maintainer01"
aw issue reader reader01 > "$SECRETS/reader01"
aw scan
~~~

管理员可核对和发布，员工只能调用已发布内容。撤销个人令牌用 aw revoke reader01。一个服务内所有读者共享相同发布范围。不同范围请分别部署到独立的项目、系统用户、端口与访问域名，当前安装器每用户一个实例。员工无需 Wiki API Token、SSH、VNC、目录读权限或管理令牌。

## 5　接入员工并验收

1. 本机访问管理入口 ORIGIN，MCP 地址为 ORIGIN/mcp。健康检查应返回 ok 为 true、mode 为 markdown。服务进程始终只监听 127.0.0.1:8765。
2. 远程环境由 Agent 从已授权的 DNS、证书和网关资源中配置独立 HTTPS 域名。适配 [Nginx 模板](https://github.com/Runaway520/Agent-wiki/blob/main/server/https.conf)，替换域名、证书和管理网段。管理端仅对管理员开放，/mcp 限公司网络或 VPN，保留 Authorization 并禁止敏感头日志。备份网关配置，检查 nginx -t 成功再平滑重载。不得覆盖其他站点。没有远程授权则继续回环验收，不能宣称远程可用。
3. 依次执行[建设者教程](builder.md)和[员工教程](reader.md)。验证无令牌返回 401，员工访问审核接口返回 403，未发布页不可见，发布后查到正文和表格，下载的图片与 Wiki 文件 SHA-256 相同，撤回后旧编号失效。最后从真实员工网络重新执行。分别列出已验收和阻塞项目。
4. 交付项目根目录、服务名、版本、管理入口和 MCP 地址，单独安全分发个人凭据。说明如何停用、回滚和更新。删除测试数据前确认范围，不自动删除生产资料。

~~~bash
curl -fsS http://127.0.0.1:8765/health
.server/bin/python -m unittest test_pages test_platform
.server/bin/python try_wiki.py
~~~

## 6　构建私用整合包

在匹配目标操作系统、CPU 架构和 Python 版本的可信构建机执行 `python3 deploy.py bundle ../Agent-Wiki-kit`。将生成的 tar.gz 放到目标机，先核对来自可信渠道的外部摘要，解压后运行 Linux 的 `sha256sum -c SHA256SUMS` 或 Mac 的 `shasum -a 256 -c SHA256SUMS`。Windows 用 Get-FileHash -Algorithm SHA256 逐项与 SHA256SUMS 比对。从解压目录执行同一套命令。包内有上游安装文件和 Python wheels，系统包、桌面授权、模型及证书另从授权环境取得。请保留上游软件的[源码与许可](https://github.com/nashsu/llm_wiki/tree/v0.6.13)。

参考 [原版快速开始](https://github.com/nashsu/llm_wiki/blob/v0.6.13/README_CN.md#快速开始)、[项目目录定义](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src-tauri/src/commands/project.rs)、[TigerVNC 参数](https://manpages.ubuntu.com/manpages/noble/en/man1/tigervncserver.1.html)、[noVNC](https://github.com/novnc/noVNC)、[Apple 登录代理说明](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html)。
