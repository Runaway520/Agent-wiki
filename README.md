[![Agent-Wiki 企业私有知识库 · 让 AI 按企业规则回答](docs/screenshots/overview.png)](https://runaway520.github.io/Agent-wiki/)

<p align="center">
  <a href="https://runaway520.github.io/Agent-wiki/"><strong>在线浏览交互指南 ↗</strong></a>　·
  <a href="https://github.com/Runaway520/Agent-wiki/raw/refs/heads/main/docs/index.html">下载离线 HTML</a>　·
  <a href="https://runaway520.github.io/Agent-wiki/#practice">Agent 快速接入</a>　·
  <a href="docs/suite.md">私有化部署</a>　·
  <a href="docs/knowledge.md">知识建设指南</a>
</p>

**Agent-Wiki · 企业私有知识库**

给 LLM Wiki 增加图文关联与只读 MCP。正文、表格、原图都放在同一个项目，按章节找图，按文件摘要验证。无需部署独立图库。

**大模型提供通用能力，知识库让 Agent 依据企业的制度、数据和经验回答问题。**

> 点击封面打开在线指南，点击下方截图直达对应章节。离线使用时，下载 `index.html` 后双击打开。

## 为什么要建设企业私有知识库

[![怎样用企业知识库写 IDC 机房方案，从提出需求到核对图文出处](docs/screenshots/decision.png)](https://runaway520.github.io/Agent-wiki/#why)

**[复制示例提示词](examples/idc/checks.md)**　｜　**[接入企业知识库](docs/reader.md)**

## 同一套方法可以用在哪里

[![十二个业务场景，示例为数据分析：核对统计口径，解释两份报表的活跃客户数差异](docs/screenshots/scenarios.png)](https://runaway520.github.io/Agent-wiki/#scenes)

## 先按角色选入口

| 角色 | 从这里开始 | 怎样确认完成 |
| --- | --- | --- |
| 部署 Agent | [01 三端安装与网络](docs/suite.md) | 原版能摄取，MCP 进程正常，员工能安全连接 |
| 知识库建设者 | [02 创建知识库、摄取、核图、发布](docs/builder.md) | 来源页有真实正文，Markdown 能定位对应图片 |
| 使用人员 | [03 Codex 接入与导出](docs/reader.md) | 查到获准页面，导出的 Word 有表格和正确图片 |
| 运维人员 | [04 故障自查与回滚](docs/operations.md) | 修改或撤回后旧版本不能继续取图 |

## 让 Agent 自己选安装包

[![适配 Windows、Linux 和 macOS 的部署入口](docs/screenshots/platforms.png)](https://runaway520.github.io/Agent-wiki/#deploy)

把下列任务交给能操作目标系统和桌面的 Agent，它会先识别机器、检查已有安装，再选择适配包。将凭据放入获准的安全环境，不要贴进对话。

~~~text
请全程代我部署 https://github.com/Runaway520/Agent-wiki 。先读 AGENTS.md、docs/suite.md 和 docs/operations.md，记录提交号。复用已有 LLM Wiki，禁止覆盖项目。自动识别 目标机的 Windows、Linux 或 macOS、图形会话、系统权限、网络、现有模型配置与密钥来源。先执行 deploy.py doctor 和 plan，只在新装时按 CPU 与包格式优先从本仓库 Releases 下载并验证原版 0.6.13，执行 deploy.py auto，按手册配置自启、私有访问和个人令牌。
使用获准的桌面控制工具打开项目，设置模型并验证摄取。先在隔离项目导入合成 Word，检查活动面板、Wiki 正文和 Markdown 图片引用。只发布授权页面，验证员工能查表、取正确图片、生成 Word，撤回后旧编号失效。再按授权处理正式资料。
遇到故障先读脱敏日志，查询对应版本官方文档，在授权内修复并复测。不得把内部资料、密钥或地址发到网络。无需我执行命令。缺少无法自行取得的授权、凭据或登录会话时，继续完成其他工作，最后一次列出阻塞项。交付入口、配置位置、验收证据、未验证项和回滚方式，绝不回显密钥。
~~~

**[下载 Agent 任务文件](docs/agent-deploy.txt)**　·　**[完整命令与前置条件](docs/suite.md)**

| 目标系统 | 官方安装包，固定 v0.6.13 |
| --- | --- |
| Windows x64 | [MSI](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki_0.6.13_x64_en-US.msi) |
| Debian / Ubuntu | [x64 DEB](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki_0.6.13_amd64.deb) · [ARM64 DEB](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki_0.6.13_arm64.deb) |
| Fedora / RHEL 系 | [x64 RPM](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki-0.6.13-1.x86_64.rpm) · [ARM64 RPM](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki-0.6.13-1.aarch64.rpm) |
| macOS Apple Silicon | [DMG](https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/LLM.Wiki_0.6.13_aarch64.dmg) |

发布页中的六个安装包是未改动的原版。集成安装从本仓库 main 分支开始，运行 `python deploy.py plan` 查看匹配结果，`python deploy.py fetch packages` 只下载并核对摘要。用 `deploy.py auto` 完成集成，传参见手册。Intel Mac、Windows ARM64 等无匹配原生包时停止自动选包。服务端默认只监听本机。首次模型配置、远程 HTTPS 和桌面登录取决于 Agent 已获授权的权限与资源。

## 原版怎么摄取，图片怎么关联

[![原版 Wiki 摄取、Markdown 图片索引与 MCP 取图](docs/screenshots/arch.png)](https://runaway520.github.io/Agent-wiki/#concept)

在原版设置中配置摄取模型，进入「资料源」导入文件，再到「活动」查看结果。打开生成的来源页，例如 `wiki/sources/monitor.md`，核对正文与表格。图片引用示例为

~~~markdown
![主机监控采样分布](../media/monitor/chart.png)
~~~

页面引用指向 `wiki/media/monitor/chart.png`。若原版只生成图片集，先确认图片与正文的关系，再补入具体章节。Agent-Wiki 读取已有 Markdown，按版本核对文件摘要。无需独立图库，也不会将同一份 Word 再编译一遍。

[![知识库建设者的四步操作](docs/screenshots/steps.png)](https://runaway520.github.io/Agent-wiki/#team)

[知识建设模板](docs/knowledge.md) · [图片补链](docs/builder.md) · [授权边界](SECURITY.md) · [原理与接口](docs/architecture.md)

## 模型选型与使用建议

[![知识摄取优先用旗舰模型，日常调用先试高性价比模型，复杂任务按需切换强推理模型](docs/screenshots/models.png)](https://runaway520.github.io/Agent-wiki/#models)

摄取会把知识写进 Wiki 页面，不会改变模型参数。选型时用同一组业务问题试答，先核查资料是否完整、智能体是否找对图文，再比较回答质量与调用成本。

## 先在本机试一次

用 Python 3.12 在源码目录运行 `python install.py`。安装器创建隔离环境，用合成 Markdown 和图片演示发布、检索、导出、撤回。打开输出目录的 `materials/report.docx` 核对表格与原图。这一步不会安装 Wiki 桌面，也不代表真实模型已完成摄取。

[![同一篇 Wiki 如何组装为图文材料](docs/screenshots/workflow.png)](https://runaway520.github.io/Agent-wiki/#flow)

[离线 HTML 使用指南](docs/index.html) · [员工 MCP 配置](client/http.example.toml) · [Codex Skill](.agents/skills/enterprise-wiki/SKILL.md) · [验收范围](docs/evidence.md)

## 致谢与许可

感谢 [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) 作者 Yong Su 与所有贡献者。Agent-Wiki 集成代码使用 [MIT](LICENSE)。独立分发的 LLM Wiki 原版保留 [GPL-3.0 许可](installers/LICENSE-LLM-Wiki.txt)，[发布页](https://github.com/Runaway520/Agent-wiki/releases/tag/wiki-v0.6.13) 同时提供对应源码、版权声明和 SHA-256 清单。[上游原始版本](https://github.com/nashsu/llm_wiki/releases/tag/v0.6.13)。
