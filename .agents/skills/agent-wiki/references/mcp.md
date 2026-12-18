# 只读 MCP 调用

以下仅适用于员工端 agent_wiki。原版 llm-wiki 使用独立的本机 MCP 程序与 LLM_WIKI_API_TOKEN，见[三端安装第 3 节](suite.md)。两套令牌不能混用。

客户端使用 Streamable HTTP。服务名 agent_wiki，路径 /mcp，个人 reader Bearer 令牌从安全环境注入。首次连接由 SDK 完成 initialize、notifications/initialized、tools/list。原始 HTTP 客户端发送 JSON，Accept 为 application/json, text/event-stream，后续沿用协商的 MCP-Protocol-Version。优先直接调用已注册工具。

## 一次完整查询

按顺序执行。K 表示命中返回的原始 key，示例数字必须换成本次命中的块号。使用 tools/call 时参数示例为 `{"name":"search_knowledge","arguments":{"query":"主机监控","offset":0}}`。

| 工具 | arguments 示例 | 操作 |
| --- | --- | --- |
| search_knowledge | `{"query":"主机监控","offset":0}` | 搜正文、标题和表格，先确认 hits 中的页面版本 |
| search_images | `{"query":"CPU","key":"K","offset":0}` | 在同一页找图注、章节或文件名，避免下载整库 |
| get_context | `{"key":"K","number":4,"radius":2}` | 读相邻段落，核对图表归属。半径最多 10 |
| get_materials | `{"key":"K","numbers":[1,2,3,4]}` | 同页升序、不重复，每批 1 至 64 块。图片块只是引用 |
| get_image | `{"key":"K","number":4}` | 只对已核实的图片块取图，校验 SHA-256 |

两个搜索都能传 key 和 offset。每页 20 项，沿 nextOffset 继续，遇到 null 停止。搜索词用原文短语，分别检索别名。只有 tools/list 出现 search_visual 时才按 search_images 的参数搜索视觉描述，候选仍需核实。

原始结果先检查 isError。content 首项 text 为 JSON。get_image 第二项 image.data 是 Base64，解码后与首项 block.sha256 比较。Wiki 中的原图可能与 Word 内嵌文件不同。要求原件完全一致时另与获准原件比对。不要把 Base64 塞进回答。

401 核对凭据，403 核对角色与 Origin。版本失效重新检索，禁止借用管理员账号绕过撤回。仅见图集、缺图或图片校验失败时保留缺口。
