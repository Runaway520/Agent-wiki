# 架构 · 从 Markdown 引用回到 Wiki 图片

1. 原版 LLM Wiki 负责摄取、生成正文、组织页面、提取媒体。导入源位于 raw/sources/，知识在 wiki/ 下。原版将部分提取图片附在来源页的 Embedded Images 区。
2. Agent-Wiki 只认 Wiki 页面。它从 Markdown 中解析图注、章节、行号和相对路径，校验图片并登记版本。图片仅限 wiki/media/ 内支持的本地格式，禁止越界、符号链接和 URL 代取。无需图库或额外正文编译器。
3. 管理员发布每一版。轻量 SQLite 状态库在项目外，记录个人凭据摘要、页面路径、文件状态、图片摘要、审核结果及可选模型缓存。默认检索现读已发布的 Markdown，不把原始 Word 的段落复制成另一套正文索引。
4. 员工从 HTTPS MCP 检索已发布内容。get_context 中 pos 为 Markdown 行号，number 为块号。get_image 仅按页面版本和块号读取，校验 SHA-256。gallery=true 的图片需要核对原始文档才能确定所属章节。
5. 项目文件加图片摘要决定版本标识。变更文件后旧信息无法继续用于读取，扫描后再授权。发布限制仅由本 HTTP 服务执行，其他文件权限另行管理。

实际代码见 [Wiki 页面解析](../wiki_pages.py)、[HTTP MCP](../suite.py) 和 [阅读客户端](../reader.py)。[构建与补链示例](builder.md) · [访问隔离与运维](operations.md)。
