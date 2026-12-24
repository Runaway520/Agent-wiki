# 在新电脑连接知识库

## 第一次使用

用户只需说「用 $agent-wiki 初始化知识库连接」。Agent 先运行离线检查，再一次问清缺少的非敏感信息。已经给过的信息直接用。首次成功后，用户可直接说「查知识库里的主机监控，给我原文出处」。

所有示例从安装后的 Skill 目录运行。使用 Python 3.10 或更高版本。先运行 `python -B scripts/check_setup.py`。缺依赖时，在本机获准的 Python 环境运行 `python -m pip install -r scripts/requirements-client.txt`。原生 MCP 已匹配目标时可直接按 [读者指南](reader.md) 使用。

| 使用场景 | 要向用户确认的内容 | 模式与端口 |
|---|---|---|
| 员工查询已发布资料 | 管理员给的 HTTPS 域名、路径、授权范围和测试主题 | mcp，默认 443，路径 /mcp |
| 原版 Wiki 运行在当前电脑 | 用户确认本机回环地址、项目名、UUID、测试词 | local，本机 HTTP，默认 19828 |
| 已有原版 API 的 HTTPS 入口 | 真实域名、HTTPS 端口、项目名、UUID、测试词 | remote，明确填写网关端口 |
| 获准维护的服务器只允许本机访问 | SSH 主机、用户名、主机指纹、项目名、UUID、测试词 | ssh，默认 SSH 22，服务器内 API 19828 |

服务器 IP 或域名只在初始化时由用户指定。地址字段不带协议、端口或路径。SSH 的 --server 指 SSH 主机，--ssh-port 指登录端口，--loopback 指服务器内部回环地址（默认 localhost），--port 指原版服务在服务器上的监听端口。Agent-Wiki 内部 8765 属于部署端，不能当作原版 API 的端口。远程桌面入口也不能用于检索。

## Agent 怎样选择入口

先复用能确认目标与范围的已连接 MCP 或已验证配置。新配置优先用明确的 --mode。auto 仅按用户提供的信息选择，指定 --mcp-host 时选读者网关，用户明确指定回环地址时选本机，明确授权并给出 --ssh-user 时选 SSH，其他主机按原版 HTTPS 尝试。不要扫描端口。任何入口认证失败都停止，不自动换身份或降级为明文远程 HTTP。

员工走读者 MCP，只能检索该入口授权的已发布页面。通过 initialize、tools/list、search_knowledge 和 get_context 核对原文。MCP 无法单独证明原版项目 UUID。需要精确核对 UUID 时请使用已授权的原版 API，并按返回的项目名、UUID 和读取结果逐项核对。

## 首次连接命令

以下尖括号均为占位符。Agent 根据用户明确提供的值替换，任选适用的一行。示例使用 Windows 本机隐藏输入和当前用户凭据管理器。没有授权保存凭据时去掉 --save-credentials，改用受控的环境注入。不要把口令放进命令行、对话、脚本或 YAML。

~~~text
python -B scripts/check_connection.py init --mode mcp --server "<网关域名>" --port 443 --mcp-path "/mcp" --query "<已发布主题>" --prompt --save-credentials
python -B scripts/check_connection.py init --mode local --server "<本机回环地址>" --project-name "<项目名>" --project-id "<UUID>" --query "<测试词>" --prompt --save-credentials
python -B scripts/check_connection.py init --mode remote --server "<API域名>" --port "<HTTPS端口>" --project-name "<项目名>" --project-id "<UUID>" --query "<测试词>" --prompt --save-credentials
python -B scripts/check_connection.py init --mode ssh --server "<SSH主机>" --ssh-user "<获准用户>" --ssh-port 22 --port 19828 --project-name "<项目名>" --project-id "<UUID>" --query "<测试词>" --prompt --save-credentials
~~~

SSH 仅限已获授权的管理连接。新电脑先与管理员独立核对主机指纹，通过本机 OpenSSH 将可信主机登记到用户的 known_hosts。指纹不符立即停止。优先使用受限转发账户和 SSH 密钥，命令加入 --ssh-key 可使用 SSH Agent 或本机密钥，跳过密码输入。脚本用 SSH direct-tcpip 通道访问服务，不执行远程命令，不在客户端开监听端口。每次查询后关闭连接。

Windows 的 --prompt 使用交互终端隐藏输入。SSH 密码模式先输入 SSH 口令，再输入原版 API 令牌。--save-credentials 只在查询和读取通过后存入当前 Windows 用户的 AgentWiki 通用凭据。同一用户会话内的进程可能读取这些凭据，避免在共享账号下保存。其他系统请用可信密钥管理器按需注入环境变量，并省略上述两个参数。原版 API 使用 LLM_WIKI_API_TOKEN，读者 MCP 使用 AGENT_WIKI_TOKEN，SSH 密码使用 AGENT_WIKI_SSH_PASSWORD。环境变量优先于系统凭据，不能混用两类令牌。

## 配置权限

若 check_setup.py 返回 profile_error 为 access_denied，说明当前进程无权读取用户目录。通过当前客户端授权机制在同一用户会话中重新运行该命令，勿复制配置或口令到项目目录。只有确认配置不存在或用户明确要求更换时，才走初始化流程。实际检索需要网络权限，SSH 还需读取本机受信任的主机记录。

## 日常检索与换机

- 运行 `python -B scripts/check_connection.py check` 验证保存的模式、检索和正文读取。也可加 --query 选另一个测试词。返回数量为本次结果数。
- 运行 `python -B scripts/check_connection.py search "关键词"`，根据结果选择页面，原版运行 `python -B scripts/check_connection.py read "wiki/…md"`，MCP 运行 `python -B scripts/check_connection.py read --key "<版本键>" --number <块号>`。只读需要的材料。答案注明原文路径和位置。
- 使用 `$CODEX_HOME/agent-wiki/connection.yaml`，未设置 CODEX_HOME 时位于 `~/.codex/agent-wiki/connection.yaml`。配置仅保存已验证的连接信息和测试词，测试词应选普通主题。不要把个人配置放进 Skill 或安装包。
- 明确更换服务器、项目或更新凭据时重新执行 init 并加 --replace。验证失败不替换已有配置。更新同一电脑上的 Skill 时保留用户配置和系统凭据。新电脑仅复制通用 Skill，首次单独确认地址和身份。
- 遇到问题参考 [连接排查](operations.md)。离线检查通过不代表网络连通。若使用独立脚本，离线报告中的 reader_cli_url_valid 和 reader_token_present 仅反映外部 reader CLI 环境变量。
