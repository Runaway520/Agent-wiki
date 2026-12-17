# 一套 LLM Wiki 接入图文 MCP

[复制给部署 Agent 的完整任务](agent-deploy.txt) · [在线操作页](https://runaway520.github.io/Agent-wiki/#deploy) · [原版发行页](https://github.com/nashsu/llm_wiki/releases/tag/v0.6.13)

一个项目配一个服务。原版 LLM Wiki 管理项目，Agent-Wiki 负责网页上传、图文核对、发布和只读 HTTP MCP。两者共用文件，不需要另装图库。管理页可以打开原版 Wiki。若原版以 noVNC 展示，可选配网页快捷按钮。未修改原版桌面程序。

## 1　选安装方式

目标环境为 x86_64 Linux、Python 3.12、venv、pip、systemd 用户会话和 HTTPS 网关。服务只监听 127.0.0.1:8765。使用独立非 root 项目属主，代码、项目、私有状态目录分开。先备份项目，检查模型是否会把文件发送到外部。仅允许可信维护员写入项目。适合先在隔离项目试点。

**已有 Wiki**　从仓库下载源码，或解压整合包。进入包含 deploy.py 的目录。核对项目下的 raw/sources 和读写权限，直接到第 2 步。无需重新安装原版或改变 Wiki 模型。源码安装默认通过 pip 获取依赖。

**全新安装**　在联网的同架构、同发行版和同 Python 版本构建机上，运行以下命令生成自用包。已拿到整合包可跳过构建。

~~~bash
git clone https://github.com/Runaway520/Agent-wiki.git
cd Agent-wiki
git rev-parse HEAD
python3 deploy.py bundle ../Agent-Wiki-linux
~~~

将生成的 tar.gz 复制到目标机，核对来自可信渠道的包摘要，解压到长期使用且属主可写的独立目录。进入解压目录，执行以下命令。

~~~bash
sha256sum -c SHA256SUMS
python3 deploy.py install-wiki
~~~

安装器只在未发现原版安装时调用 sudo apt install，并校验上游 v0.6.13 amd64 deb。先人工检查其他安装路径和服务，防止装入第二套。该版本用于兼容复现，部署前评估版本风险。安装包中包括 Python wheels 和上游 deb，系统依赖、桌面会话、网络代理和证书需另外准备。无桌面的服务器要先配置获准的图形会话。用项目属主启动原版，设置获准的模型并创建或打开项目。原版初始化和登录不能凭空代办。原版代码及许可证见 [对应源码](https://github.com/nashsu/llm_wiki/tree/v0.6.13)。公开源码仓库仅提供下载校验工具，不内嵌上游二进制。

## 2　安装常驻服务

以拥有项目且已登录 systemd 用户会话的账号执行。以下均为示例。不要使用 sudo 运行 deploy.py install。将域名、路径换成实际值。没有 Wiki 网页入口时去掉 --wiki。检查端口未占用，并让运维按需为该用户启用 linger，保证退出登录后服务仍运行。

~~~bash
export PROJECT=/srv/wiki/team
export STATE="$HOME/.local/state/agent-wiki"
test -w "$PROJECT/raw/sources"
systemctl --user list-jobs
loginctl show-user "$USER" -p Linger
python3 deploy.py install --project "$PROJECT" --origin https://knowledge.example.org --wiki https://desktop.example.org/vnc.html
systemctl --user status agent-wiki
curl -fsS http://127.0.0.1:8765/health
~~~

需要从原版接收导入时，在首次 install 命令末尾加 **--watch**。它会扫描 raw/sources 下所有历史和新增 DOCX，间隔约十秒，两次状态相同后解析。先确认目录范围。原版必须实际保留 DOCX 文件。若只保存转写结果，请走管理页上传。监听会为原件另写 aw-*.md，原版可能将两者都编译，建议先在测试项目观察模型消耗。新旧版本需单独审核。变更或删除受监听原件会停止通过该记录取材，衍生文件仍会保留。

服务使用 .server 虚拟环境，执行 pip check 与合成样例测试，在 ~/.config/systemd/user 下创建用户单元。安装器拒绝覆盖已有单元、环境或状态库。后续用 systemctl --user edit --full agent-wiki 调整 ExecStart，随后 daemon-reload 和 restart。目录不要移动。

## 3　给两类人员分配入口

将 [Nginx 示例](../server/https.conf) 适配到独立域名，换成真实证书、管理 IP，先检查 nginx -t 再经授权 reload。后台路径仅开放给管理网段。员工仅在企业内网或 VPN 访问 /mcp。不要把原版 API、桌面、项目目录或 8765 直接暴露给员工。多层代理须核实真实客户端 IP 及访问控制，禁止记录 Authorization。原版 noVNC 管理网页若需要“上传 Word”，可在现有受保护的 HTML location 内引入 [可选按钮片段](../server/wiki-button.conf)，替换目标链接，保留现有认证、代理头和 WebSocket 配置。在网关验证替换与 CSP，失败时直接打开独立管理入口。

每人一个名字。以下命令只在安全终端运行，令牌仅显示一次。自动化时将标准输出直接放入批准的密钥库或权限为 600 的新文件，禁止回显到聊天。服务数据库只记录令牌摘要。

~~~bash
aw() { .server/bin/python suite.py --project "$PROJECT" --state "$STATE" "$@"; }
aw issue admin maintainer01
aw issue reader reader01
~~~

删除个人授权用 `aw revoke reader01`，轮换时再签发。不要共用令牌。管理令牌不能调用 MCP，员工令牌不能登录后台。一个实例的员工共享已发布范围。不同权限范围须分项目、服务账号、状态目录、端口和域名部署，当前安装器每个系统用户只管理一个实例。

## 4　上传、核对、发布

1. 维护员打开 https://knowledge.example.org/ ，使用管理令牌，点击“上传 Word”。支持多选，一份最多 16 MiB。上传前先确认资料可进入 Wiki 和上游模型处理范围。
2. 选“核对图文”，查看块号、章节、表格，点“查看原图”。点击“发布”后员工才能用 HTTP MCP 读取。重复上传同名同内容文件沿用原记录。新文件名或新内容会产生独立版本，替代时主动撤回旧版。旧版已用 agent_wiki.py 入库的资料可通过 `aw adopt aw-完整摘要` 逐个登记后审核。
3. 管理页原件在项目 .agent-wiki/originals/，结构索引在 .agent-wiki/，Markdown 在 raw/sources/，去重后的原图在 wiki/media/agent-wiki/。项目外的 $STATE/library.sqlite3 保存授权、发布状态、检索缓存和可选图像描述。备份两处，并保护数据库和模型凭据。
4. **待审核只限制新 HTTP MCP**。上传即写入 Wiki，原版可能自动编译。原生文件权限、原版 API、旧版 SSH/stdio 通道不会继承发布状态，不能同时授予受限读者。撤回不会删除 Wiki 文件、历史缓存或员工已下载的副本。停用旧入口前先盘点依赖。

## 5　员工只配置一次

在 Codex 进程环境用安全方式设置 AGENT_WIKI_TOKEN，值为个人只读令牌。把以下内容合并到 ~/.codex/config.toml，已有同名配置时只保留一个。重启客户端，检查工具列表。无需 SSH、Wiki 管理账号或本地安装服务。参考 [Codex MCP](https://developers.openai.com/codex/mcp/)。

~~~toml
[mcp_servers.agent_wiki]
url = "https://knowledge.example.org/mcp"
bearer_token_env_var = "AGENT_WIKI_TOKEN"
tool_timeout_sec = 120
~~~

> 请检索主机监控，核对版本和章节，列出原表格并取回对应原图。标明索引键和块号。若资料没有覆盖，明确列出待确认项。

search_knowledge 查询文字和表格，search_images 查章节及邻近文字，get_context 和 get_materials 取原文块，get_image 返回校验过的原图。只读范围是已发布的增强文档，未接入任意 Wiki 页面。输出 Word 等文件需要客户端具备相应工具，旧版 aw_client.py 面向 stdio。勿将大批原图塞入上下文。原图过大时客户端可能拒收。

## 6　按需启用图片理解

默认不调用模型。仅在图像、查询词和描述可发送到指定服务时，在 $STATE/model.env 中配置下列环境变量，文件权限 600。使用同一获准的兼容端点提供 /chat/completions 视觉输入和 /embeddings。需要认证时在该私有文件另设 AW_MODEL_KEY。重启用户服务并刷新客户端工具列表。

~~~ini
AW_ENABLE_VISION=1
AW_MODEL_URL=https://models.example.org/v1
AW_VISION_MODEL=replace-with-vision-model
AW_EMBED_MODEL=replace-with-embedding-model
~~~

后台按图像摘要和模型版本缓存已发布图片的描述及向量。search_visual 对查询词和描述向量计算余弦相似度，结果供人工核图，不能当作产品事实。关闭开关并重启可停止新增请求，旧缓存仍会保留。当前使用 SQLite 与逐项比对，未做万图并发压测。模型异常检查管理页状态、模型名称和服务日志。

## 7　验收、排错与回滚

- 运行 `.server/bin/python -m unittest test_native test_suite`。另建测试环境安装 requirements-server.txt 和 mcp==1.30.0 后运行 `python check_http.py`，它在回环端口使用官方 SDK 和临时项目。不能据此宣称真实 TLS 和模型已验收。
- 在隔离环境运行 `.server/bin/python demo.py`，上传 demo/run-*/sample.docx。未发布时员工查不到。发布后应查到“采样次数”、两处“监控”图片引用，取回原图与 DOCX 中 word/media 的 PNG 摘要一致。撤回后用原编号取图应失败。无令牌返回 401，员工访问管理 API 返回 403。经真实网关用员工客户端再测一次。
- 401 检查令牌及代理转发，403 检查角色、来源和管理网段。405 常见于用浏览器 GET 打开 /mcp。413 检查大小。422 检查 Word 内嵌图和磁盘权限。查看 `journalctl --user -u agent-wiki -n 50`，不要将私有日志公开。
- 停止或回滚时先关闭该域名代理入口，恢复旧网关配置。执行 `systemctl --user disable --now agent-wiki`。保留项目和状态备份。升级时先在隔离副本验证，切换前备份原单元、环境和数据库。停服务不会撤销已写入 Wiki 的文件。
