[![Agent-Wiki 企业私有知识库 · 让 AI 按企业规则回答](docs/screenshots/overview.png)](https://runaway520.github.io/Agent-wiki/)

<p align="center">
  <a href="https://runaway520.github.io/Agent-wiki/"><strong>在线浏览交互指南 ↗</strong></a>　·　
  <a href="https://github.com/Runaway520/Agent-wiki/raw/refs/heads/main/docs/index.html">下载离线 HTML</a>　·　
  <a href="#agent-快速接入">Agent 快速接入</a>　·　
  <a href="docs/suite.md">私有化部署</a>　·　
  <a href="docs/knowledge.md">知识建设指南</a>
</p>

**Agent-Wiki · 企业私有知识库**

维护人员上传 Word，核对正文、表格与原图后一键发布。员工在 Codex 配置一次 MCP 地址和个人令牌，即可从同一个 LLM Wiki 项目取材。无需单独部署图库。

**[复制 AI 部署提示词 ↗](https://runaway520.github.io/Agent-wiki/#deploy)　｜　[下载源码包](https://github.com/Runaway520/Agent-wiki/archive/refs/heads/main.zip)　｜　[Linux 整合部署](docs/suite.md)　｜　[员工配置](client/http.example.toml)**

[![图文管理后台，演示文件分别处于已发布和待审核状态](docs/screenshots/console.png)](https://runaway520.github.io/Agent-wiki/#deploy)

<details>
<summary>给部署 Agent 的完整提示词</summary>

~~~text
请在获准的 Linux 服务器部署 Agent-Wiki，复用一套 LLM Wiki。使用我提供的整合包，或从 https://github.com/Runaway520/Agent-wiki 获取源码并记录提交号。先读 AGENTS.md、SECURITY.md 和 docs/suite.md。
核实系统、项目路径、非 root 属主、备份、模型数据边界、HTTPS 域名、证书及管理网段。已有 Wiki 不重复安装。全新环境按手册校验并安装官方 Wiki，完成图形会话和项目初始化后再继续。缺少必要输入时只询问缺项，不索取聊天明文密码。
用 deploy.py 配置用户服务，按授权决定是否监听历史 DOCX。仅代理 HTTPS，限制管理入口。为维护员和员工分别签发个人令牌，安全交付，不把密钥写进对话、仓库或日志。默认关闭外部视觉模型，不动原库权限。
先用合成 Word 和临时项目验证。核对员工无法越权、发布前不可见、发布后文字表格可查、原图哈希一致、撤回后失效。经授权再在目标地址验收。交付管理入口、MCP 地址、Codex 配置、验证记录与回滚步骤，未验证项单列。
~~~

</details>

已有项目直接接入。新装可用 `python3 deploy.py bundle ../Agent-Wiki-linux` 在匹配目标的 Linux 构建机上生成包含官方 deb 和 Python 依赖的自用整合包。官方桌面端仍需图形会话与首次项目配置。管理页与原版共用目录，网页按钮通过可选代理配置接入。

**大模型提供通用能力，知识库让 Agent 依据企业的制度、数据和经验回答问题。**

> 点击封面打开在线指南，点击下方截图直达对应章节。离线使用时，下载 `index.html` 后双击打开。

## 为什么要建设企业私有知识库

[![怎样用企业知识库写 IDC 机房方案，从提出需求到核对图文出处](docs/screenshots/decision.png)](https://runaway520.github.io/Agent-wiki/#why)

**[复制示例提示词](examples/idc/checks.md)**　｜　**[接入企业知识库](docs/reader.md)**

## 同一套方法可以用在哪里

[![十二个业务场景，示例为数据分析：核对统计口径，解释两份报表的活跃客户数差异](docs/screenshots/scenarios.png)](https://runaway520.github.io/Agent-wiki/#scenes)

<details>
<summary>展开 12 个场景的资料清单与任务示例</summary>

- **让专业判断随人员交接。** 复盘时记录当时的约束、备选方案、取舍理由和失效条件。下次碰到相似问题，接手人先判断条件是否仍然成立。
- **让多个部门用同一份依据。** 一项规则发生变化时，维护人员标记替代关系，业务团队据此检查客服话术、员工手册和培训内容，减少各自维护一套答案的工作。
- **让经验经得起追问。** 可以回到制度条款、原始表格或对应截图，分辨现行制度、项目特例和个人建议。缺少依据的问题成为下一批待补充的知识。
- **让知识可以跨工具复用。** 将原件、索引和图片关联保存在企业管理的空间。只要访问权限和接口允许，换一个模型或交付工具，仍能从相同来源取材。

### 按业务问题选择资料

下表是企业可以选择的试点方向。每行从一个工作问题出发，明确需要维护的知识，以及哪些判断还需回到业务系统或责任人。

| 业务领域 | 员工实际会问什么 | 应积累什么知识 | Agent 可以协助完成什么 |
| --- | --- | --- | --- |
| 经营与战略 | 当初为什么暂停这个渠道？ | 决策纪要、备选方案、约束与复查日期 | 复原决策理由，列出需要重新验证的假设 |
| 数据分析 | 两张报表里的活跃客户数为什么不同？ | 指标定义、去重规则、时区、统计周期和口径变更 | 对照定义解释差异，列出需要从数据平台复算的项目 |
| 市场与用户研究 | 说“客户都需要”这项功能，有多少依据？ | 访谈纪要、抽样方法、问卷与反馈原文 | 整理正反意见，区分样本内发现和待验证假设 |
| 人力与行政 | 异地新员工第一周要办哪些事？ | 分地区制度、岗位清单、流程说明和负责人 | 按地点和岗位生成入职指引，标明需本人办理的事项 |
| 财务与采购 | 更换供应商要补哪些材料？ | 采购制度、授权范围、供应商准入清单 | 列出材料缺口和审批路径，实际进度以审批系统为准 |
| 法务与品牌 | 上次授权的客户标识，这次还能用吗？ | 授权文本、渠道、期限、用途及例外记录 | 对照授权范围，整理需由责任人确认的条款 |
| 产品与研发 | 为什么选择当前设计？改动会影响谁？ | 设计决策、接口约定、版本说明、测试结论 | 整理变更影响和待回归项，标注没有验证的部分 |
| 生产与质量 | 两个批次为何采用不同的验收标准？ | 工艺版本、检验规范、变更通知和偏差记录 | 对照批次适用的标准，形成复核清单 |
| 销售与售前 | 哪些能力能在本次应答中引用？ | 已发布的产品说明、适用条件和获准案例 | 逐项关联证据，区分标准能力与历史定制 |
| 项目与交付 | 新团队接手后先确认哪些约定？ | 范围基线、变更单、验收记录和遗留问题 | 整理交接清单，区分已确认事项与待办 |
| 客服与运维 | 这次现象和上次故障相似，能照搬处理吗？ | 故障复盘、环境条件、排查记录和适用版本 | 比较前置条件，列出差异和升级处理建议 |
| 培训与传承 | 专家遇到边界情况时怎样取舍？ | 专家访谈、反例、操作图解和复核意见 | 把同一案例整理成练习、讲师说明和带出处的参考答案 |

**扩展到新领域时，先选一个反复出现、容易答错、能找到责任人的问题。** 再确定需要什么证据、答案对谁可见、在什么条件下必须停止推断。可直接复用[知识建设指南与登记模板](docs/knowledge.md)。

</details>

## Agent 快速接入

[![从本地合成样例到企业只读查询，选择 Windows、Linux、macOS 或 AI Agent 安装](docs/screenshots/agent.png)](https://runaway520.github.io/Agent-wiki/#practice)

**[管理后台与 HTTP MCP](docs/suite.md)**　｜　**[本地试用与 SSH](docs/deploy.md)**　｜　**[命令行导出 Word](docs/reader.md)**

先用 Python 3.10+ 试一份虚构样例。安装器会在虚拟环境中运行测试，通过本地 MCP 取回图片并生成 Word。

~~~bash
git clone https://github.com/Runaway520/Agent-wiki.git
cd Agent-wiki
python install.py
~~~

以上命令只跑合成样例。团队部署请使用 [deploy.py 和 HTTP 指南](docs/suite.md)。审核仅控制此 HTTP 接口，旧版 stdio、SSH、原版 Wiki 和文件系统需要分别限制。

## 从原始资料到交付物

[![图文组装演示：从原文选出标题、说明、表格和图，重组成 Word 样章](docs/screenshots/workflow.png)](https://runaway520.github.io/Agent-wiki/#flow)

<details>
<summary>查看存储结构、工具和适用范围</summary>

<p align="center"><img src="docs/knowledge-flow.svg" width="660" alt="解析文档，关联 Wiki 项目里的正文、表格和原图，供智能体取材"></p>

| 使用场景 | 调用方式 |
| --- | --- |
| 查文字和表格 | search_knowledge 按关键词找正文、标题、单元格 |
| 按章节找原图 | search_images 按章节和邻近文字找候选，get_context 核对上下文 |
| 组织材料 | get_materials 选取同一索引的有序内容块，get_image 取回已核验的 PNG/JPEG |
| 导出样章 | aw_client.py 生成 bundle.json、图片和可编辑的 report.docx |

当前支持 DOCX 常规段落、Word 内置标题、简单表格和内嵌 PNG/JPEG。复杂版式、浮动位置、文本框及合并单元格可能无法保留。单个 DOCX 最大 128 MiB，解压总量 256 MiB。管理页上传上限 16 MiB。默认用章节与邻近文字找图。HTTP 服务可选配视觉描述和向量模型，通过 search_visual 查询描述。既有增强索引需逐个登记审核。模型问答及其他交付格式取决于 Agent 和获准的工具。

[数据与权限](docs/architecture.md) · [运维、限额和旧版迁移](docs/operations.md) · [Agent 任务示例](docs/agents.md) · [Codex Skill](.agents/skills/enterprise-wiki/SKILL.md)

</details>

## 致谢与引用

感谢 [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) 的作者和贡献者。Agent-Wiki 是独立增强服务，直接使用 LLM Wiki 项目目录，保留原文、章节和原图的对应关系。

[LLM Wiki 中文说明](https://github.com/nashsu/llm_wiki/blob/main/README_CN.md) · [python-docx](https://python-docx.readthedocs.io/) · [数据安全](SECURITY.md) · [MIT](LICENSE)
