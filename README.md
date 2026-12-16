# 企业图文知识库参考架构

**LLM Wiki 保存正文、表格和图片编号，Immich 保存原图。Codex、WorkBuddy 等智能体按任务选取素材，组装成方案、课件、网页或其他材料。**

[安装与实操](docs/field-guide.md) · [架构与权限](docs/architecture.md) · [智能体操作手册](AGENTS.md) · [团队部署](docs/deploy.md) · [下载交互指南](https://raw.githubusercontent.com/Runaway520/docx-wiki-immich/main/docs/index.html)

## 知识库是怎样建起来的

[LLM Wiki](https://github.com/nashsu/llm_wiki) 用大模型阅读原始资料，把分散在不同文档里的知识整理成相互关联的 Wiki 页面。团队可以按主题查找知识，再回到原文核对细节。

本项目在这套流程中加入了**能找回原图的索引**。导入 DOCX 时，程序保留段落、表格和配图的先后顺序，把原图存入 Immich，再将图片编号（`assetId`）和文件摘要写入对应位置的 Markdown 索引，发布到 LLM Wiki。

这样，智能体选中某一节内容后，就能按编号取回那一节的配图。同一份资料可以反复用于写方案、做课件或回答问题，无需每次重新拆解整份文档。

## 一张图如何从原文进入新方案

<p align="center">
  <img src="docs/knowledge-flow.svg" alt="技术方案分为文字表格、章节位置和图片三路处理。Immich 返回图片编号，与原文位置组成索引并发布到 Wiki。Codex 检索后通过 MCP 取回原图，组装图文方案。" width="660">
</p>

**例如，售前要在方案中引用一张 CPU 监控曲线图。**

1. **入库时**，管理员确认原件版本和使用权限。导入程序将曲线图上传到 Immich，把返回的图片编号和文件摘要记在 Wiki 索引中，保留它在原文里的位置。
2. **写方案时**，智能体检索“主机监控”，核对章节和相邻配图。取图工具按编号下载原图，用摘要检查文件是否与入库时一致。人工审核时再确认这张图是否适合当前项目。

[查看实际命令](docs/field-guide.md) · [批量导入与取图](docs/operations.md)

## 各部分负责什么

| 层次 | 责任 | 已提供的实现 |
| --- | --- | --- |
| 资料接入 | 从文件提取内容，保留标题和原始位置 | 批量 DOCX 解析、内容去重、增量跳过 |
| 知识与素材存储 | 管理文本、结构化表格、原图及关联关系 | Wiki 原始 Markdown、Immich 资产 ID 与 SHA-256 |
| 检索与取图 | 按主题定位，按原文核对，只取本次需要的内容 | Wiki HTTP API、ImmichMCP、块号选择、摘要校验 |
| 组装与交付 | 根据岗位选模板、写作、排版、导出 | 通用素材包、Word 样章。其他格式由智能体配套工具生成 |
| 企业治理 | 身份、分权、审批、审计、备份及撤销 | 提供部署示例和验收清单，组织级权限与审批需要另行集成 |

## 同一批资料可以做什么

以“主机监控”章节为例，原始资料里有一段说明、一张采样统计表和一张曲线图。

| 使用者 | 交付物 | 智能体如何组装 |
| --- | --- | --- |
| 售前 | Word 技术方案 | 保留参数适用条件，将可编辑表格和原图放在对应段落 |
| 培训师 | PPTX 课件 | 每页讲一个操作或结论，使用原图，把出处留在讲者备注中 |
| 运营人员 | Excel 统计表 | 提取已有表格的行列、单位和口径，不凭曲线图猜测精确数据 |
| 产品团队 | HTML 帮助页 | 按问题导航，配合截图解释操作，按需要做离线页面 |
| 实施人员 | PDF 交付手册 | 套用审核过的版式，导出后检查跨页和图片清晰度 |
| 客服 | 知识问答 | 用相关段落直接回答，附出处和获准使用的截图 |

仓库名中的 DOCX 是首个接入格式。当前代码可直接输出**通用素材包和 Word 样章**。其他输入格式需要适配器，其他交付格式由具体智能体环境实现。Codex 和 WorkBuddy 是可选的使用方，本项目未验证所有客户端的原生集成。

## 从概念到实操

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
| `sample.docx` | 主机监控和交接记录两节，两处引用同一张模拟统计图 |
| `data/sources/dwi-*.md` | 段落、可编辑表格的文本、章节、图片摘要、原文位置和本地图片编号 |
| `data/images/` | 只有一个 PNG 文件 |
| `report.docx` | 从前四块重组的第一节，含一张 Word 表格和一张内嵌原图 |

演示的第二次导入会显示 `unchanged`。它只使用本地编号，不能把这批离线索引当成真实的图库索引发布。

## 智能体如何取得素材

运行演示后，打开 `demo/run-*/materials/`。这是智能体可以直接阅读的私有工作目录，里面有 `bundle.json` 和一份原图。JSON 中保留了原文块号、表格行列和图片相对路径。将该目录交给有权限读取本地文件的智能体即可继续组装。

> 请读取本次演示目录中的 materials/bundle.json 和引用的原图，给一线运维人员做 3 页培训课件。第一页介绍监控对象，第二页展示原始曲线，第三页列出还需核实的问题。在每页注明是合成示例。没有逐次采样数据就不要重绘精确曲线。若没有 PPTX 工具，请交付逐页稿和配图清单。将完整来源另存到内部核查记录。

切换到真实团队环境后，先读[资料接入手册](docs/operations.md)。在已配置的读者电脑上，执行以下 Bash 命令。把 KEY 替换为对应原始 Markdown 文件名去掉 .md 的值。

```bash
python dwi.py search "主机监控"
KEY='dwi-替换为实际64位摘要'
python dwi.py inspect "$KEY" --wiki --find "主机监控" --context 3
# 核对块号后再选取。输出目录必须是新目录
python dwi.py bundle "$KEY" materials --wiki --blocks 1 2 3 4
```

使用模型前核实资料能否交给该模型处理。素材包中的源文件名、资产 ID 和路径用于追溯，不能直接作为客户交付物。更多示例见[智能体交付约定](docs/agents.md)与[内部核查表](docs/evidence.md)。

## 交给 AI Agent 安装

把下面这段话和仓库地址交给 Codex 或能运行命令的 Agent。

> 请审阅仓库根目录的 AGENTS.md 和 install.py，在项目虚拟环境中安装，运行单元测试和离线样例，报告示例 Word 路径、表格与图片数。先不要上传真实资料，不启动服务器。完成后按 docs/deploy.md 列出我还需配置的服务和权限。不要索取或输出密钥。

接入已有服务后，按[完整命令示例](docs/operations.md)依次执行 `import --upload`、`publish`、`rescan`、`search`、`inspect --wiki`、`bundle --wiki` 或 `report --wiki`。可选的 [Codex 配置](client/config.example.toml) 用于直接调用图库工具，命令行不依赖 Codex。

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

## 致谢与引用

特别感谢 [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) 的作者和贡献者开源 LLM Wiki。本项目借鉴了其将原始资料整理为结构化 Wiki 的思路，并通过 LLM Wiki 的 HTTP API 检索知识、读取原始索引。DOCX 图文关联、Immich 原图取用和素材包导出由本仓库的工具完成。

[LLM Wiki 中文说明](https://github.com/nashsu/llm_wiki/blob/main/README_CN.md) · [Immich](https://docs.immich.app/install/docker-compose/) · [ImmichMCP](https://github.com/barryw/ImmichMCP) · [Codex MCP](https://developers.openai.com/codex/mcp/) · [python-docx](https://python-docx.readthedocs.io/)
