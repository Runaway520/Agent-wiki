# DOCX 图文知识库 · LLM Wiki + Immich

从一批 Word 技术方案中整理文字、表格和配图。下一次写方案时，按章节检索，取回当时用的原图，生成可以继续编辑的 Word 样章。

举个例子。售前要写“主机监控”，旧方案里有一段说明、一张指标表和一张曲线截图。导入程序按 Word 中的顺序提取三者，把截图存到 Immich，将图片 ID 和校验值放在 Wiki 对应章节下。另一台电脑查到该章节后，即使没有旧 Word 和导入清单，也可以重新取得原图。

**从这里开始**　[本地演示](#本地演示) · [Linux 及多人部署](docs/deploy.md) · [接入真实资料](docs/operations.md) · [Agent 操作手册](AGENTS.md) · [写方案与验收](docs/evidence.md)

## 本地演示

需要 Python 3.10 以上版本。首次安装需访问软件包源。演示和自动化测试使用合成数据和本机模拟服务，无需账号、显卡、Docker 或大模型。

```bash
git clone https://github.com/Runaway520/docx-wiki-immich.git
cd docx-wiki-immich
python3 install.py
```

Windows 在仓库根目录运行 `py -3 install.py` 或 `python install.py`。安装器新建或复用项目内的虚拟环境，安装依赖、运行测试并生成示例，不修改系统 Python。已安装依赖时直接运行 `python demo.py`。

打开终端最后打印的 `demo/run-*/` 目录，依次对照下面的文件。

| 文件 | 应看到的内容 |
| --- | --- |
| `sample.docx` | 主机监控和交接记录两节，两处引用同一张模拟曲线图 |
| `data/sources/dwi-*.md` | 段落、可编辑表格的文本、章节、图片摘要、原文位置和本地图片编号 |
| `data/images/` | 只有一个 PNG 文件 |
| `report.docx` | 从前四块重组的第一节，含一张 Word 表格和一张内嵌原图 |

演示的第二次导入会显示 `unchanged`。它只使用本地编号，不能把这批离线索引当成真实的图库索引发布。

## 工作原理

```mermaid
flowchart TD
    A[多份 DOCX] --> B[按文档顺序解析段落、表格、原图]
    B --> C[按 SHA-256 对图片去重]
    C --> D[上传端 ImmichMCP]
    D --> E[(Immich 原图库)]
    D -->|返回 assetId| F[生成 Markdown 源文件]
    B -->|正文、表格、章节、原件位置| F
    F --> G[LLM Wiki 项目 raw/sources]
    H[使用者或 Agent] -->|关键词| G
    G -->|源文件与图片 ID| I[按块选择内容]
    I --> J[只读端 ImmichMCP]
    E --> J
    J -->|核对原图 SHA-256| K[Word 样章]
    I -->|正文与可编辑表格| K
```

- **LLM Wiki** 保存可检索的文本与图片引用。程序将 Markdown 写入项目现有的 `raw/sources/` 目录，再按需请求重扫。编译结果可能省略 ID，取图时以原始 Markdown 为准。
- **Immich** 保存图片字节。同一图片在两份资料里出现，两处保留各自的章节和出处。上传者和读者使用不同权限的 MCP 服务。
- **导入程序** 处理文件和校验。相同文件名与字节重复运行会跳过。原文改版会生成新索引，不会自动删除旧版。
- **Agent** 阅读依据、判断版本、选择图表和撰写新内容。命令行工具本身只按指定块重组资料，不调用大模型，不会根据一张截图推断产品能力。

## 交给 AI Agent 安装

把下面这段话和仓库地址交给 Codex 或能运行命令的 Agent。

> 请审阅仓库根目录的 AGENTS.md 和 install.py，在项目虚拟环境中安装，运行单元测试和离线样例，报告示例 Word 路径、表格与图片数。先不要上传真实资料，不启动服务器。完成后按 docs/deploy.md 列出我还需配置的服务和权限。不要索取或输出密钥。

接入已有服务后，按[完整命令示例](docs/operations.md)依次执行 `import --upload`、`publish`、`rescan`、`search`、`inspect --wiki` 和 `report --wiki`。可选的 [Codex 配置](client/config.example.toml) 用于直接调用图库工具，命令行不依赖 Codex。

## 成本和边界

批量拆文档、按字节去重、生成索引和校验取图在 Python 中完成。Wiki 自动编译、向量检索、视觉识别和 Agent 写作可能产生额外费用。大批处理先抽样统计重复率、无标题图片和误配情况，再决定哪些图需要人工或模型补充说明。

| 范围 | 当前实现 |
| --- | --- |
| Word | 读取正文中的常规段落、内置标题、简单表格和嵌入的 PNG/JPEG。图片归到所在段落或表格之后 |
| 版式 | 重建内容，不还原原模板、跨页布局、合并单元格、浮动位置、修订、页眉页脚或文本框。特殊对象可能被忽略 |
| 安全 | 单文档 128 MiB、解压总量 256 MiB、单图 16 MiB 以内，真实上限还取决于网关。只处理审核过的输入 |
| 运行 | 单写入进程、独立数据目录、支持硬链接的文件系统。未提供多人编辑锁、OCR、自动脱敏或全量回滚 |
| 测试 | 自带离线测试和本机模拟的 Wiki、MCP、原图下载链路。真实服务、Docker 和反向代理须在部署环境验收 |

本仓库使用 [MIT 许可证](LICENSE)。第三方软件、服务及用户资料各自遵循原许可。请阅读[数据安全说明](SECURITY.md)。

上游项目与文档　[LLM Wiki](https://github.com/nashsu/llm_wiki) · [Immich](https://docs.immich.app/install/docker-compose/) · [ImmichMCP](https://github.com/barryw/ImmichMCP) · [Codex MCP](https://developers.openai.com/codex/mcp/) · [python-docx](https://python-docx.readthedocs.io/)
