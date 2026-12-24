# 03 · 员工查 Wiki、核图并导出 Word

仅需要员工网络能访问的 MCP 地址、一个个人 reader 令牌、获准的资料范围和测试主题。不需要安装 LLM Wiki、开通服务器账户或取得完整项目目录。管理令牌不能用作读者凭据。

## 新电脑首次接入

要让 Agent 自动记住连接，请先按 [连接手册](connection.md) 的 mcp 模式初始化。由管理员提供完整 HTTPS 入口、已发布范围和已知能命中的测试词。脚本使用独立配置，不会修改 Codex 的 MCP 注册。以下原生工具配置仅用于需要在客户端直接发现工具的情况。

## Codex 或其他 MCP 客户端

由 Agent 在客户端安全凭据环境中配置 AGENT_WIKI_TOKEN，禁止写进聊天、源码或命令历史。把下面内容合并到当前用户 ~/.codex/config.toml。Windows 的 ~ 指用户主目录。修改示例域名，保留其他配置，不重复定义 agent_wiki。重启或重新加载客户端后核对工具列表。

~~~toml
[mcp_servers.agent_wiki]
url = "https://knowledge.example.org/mcp"
bearer_token_env_var = "AGENT_WIKI_TOKEN"
tool_timeout_sec = 120
~~~

其他客户端需要支持 Streamable HTTP 与个人 Bearer 令牌。优先使用内网 HTTPS，127.0.0.1 仅限同机。可选使用 [agent-wiki Skill](../SKILL.md)。参考 [Codex MCP 配置](https://developers.openai.com/codex/mcp/)。

## 直接发给智能体

> 用 agent_wiki 检索“主机监控”。先列出获准的 Wiki 页面和版本，核对正文、采样次数表与配图。若图片只有图集归属，先核对原图与用途。生成一页可编辑的 Word，把原图放在对应段落下，另附来源页、行号、图片摘要及待确认项。没有证据的内容不要补写。

1. search_knowledge 搜文字与简单表格，search_images 搜图注、标题与附近文字。一次 20 项，按 nextOffset 翻页。用 key 限定一个已核准的页面版本。
2. get_context 查看附近内容。注意 source 是 Wiki 文件路径，line 或 pos 是源文件行号，number 才是调用时的块号。gallery=true 只代表来源页图集，不证明它属于业务小节。
3. get_materials 取同页升序的块号列表。get_image 只取选中的图片，按 sha256 验证。页面或图片换版后重新检索。找不到合适的图时明确标缺，不能拿相似图顶替。

## 可复现的文件交付

仅当 Agent 需要在本地生成文件时才安装客户端依赖。使用独立 Python 3.12 虚拟环境并安装 requirements-server.txt，将 AGENT_WIKI_URL 设置为完整 MCP 地址，令牌由进程安全注入。终端输出含内部原文，只保存在受控目录。

~~~bash
python reader.py search 主机监控
python reader.py context "$KEY" 4
python reader.py export "$KEY" ./delivery 1 2 3 4
~~~

请用本次查询得到的 key 与块号替换示例。Windows PowerShell 使用 $Key，输出目录必须尚不存在。检查 delivery/report.docx 中可编辑文字、表格、图像及 delivery/bundle.json 的来源和摘要。WebP 转 PNG 插入 Word，原文件仍在 images/。导出工具一次处理一个页面，跨页组装和其他格式由智能体执行。交付前核实使用权限、版本、敏感信息及版式。
