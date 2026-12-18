[![Agent-Wiki 企业私有知识库 · 让 AI 按企业规则回答](docs/screenshots/overview.png)](https://runaway520.github.io/Agent-wiki/)

<p align="center">
  <a href="https://runaway520.github.io/Agent-wiki/"><strong>在线浏览交互指南 ↗</strong></a>　·　
  <a href="#agent-快速接入">Agent 快速接入</a>　·　
  <a href="docs/knowledge.md">知识建设指南</a>
</p>

**Agent-Wiki · 企业私有知识库**

**大模型提供通用能力，知识库让 Agent 依据企业的制度、数据和经验回答问题。**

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

**团队使用**　企业可以把知识库部署在 Linux 服务器上，员工用自己电脑上的 Codex 等智能体，通过 MCP 接口按权限查询文字、表格和原图。

Linux 服务器建议搭配 noVNC，管理员可在浏览器中维护 LLM Wiki 桌面。员工照常通过 MCP 查询，无需安装或登录 noVNC。

**个人使用**　个人也可以把知识库装在自己的电脑上，智能体通过本机的 MCP 接口调用自己的资料。

**[复制 AI 部署提示词 ↗](https://runaway520.github.io/Agent-wiki/#deploy)　｜　[下载源码包](https://github.com/Runaway520/Agent-wiki/archive/refs/heads/main.zip)　｜　[三端部署](docs/suite.md)　｜　[员工配置](client/http.example.toml)**

<details>
<summary>给部署 Agent 的完整提示词</summary>

~~~text
请用 $agent-wiki 在我授权的目标机上部署 LLM Wiki 和图文 MCP，完成一次从文档入库到员工取图的验收。

1. 加载 Skill。复用可信的项目源码，若没有就从 https://github.com/Runaway520/Agent-wiki 克隆到新目录。记录提交号，阅读 AGENTS.md 和 SECURITY.md。若客户端未识别 $agent-wiki，直接读取仓库内 .agents/skills/agent-wiki/SKILL.md，按任务加载对应手册，无需等我安装 Skill。
2. 检查并部署。识别系统、CPU、桌面会话、权限和已有项目。按安装手册用 Python 3.12 先运行 deploy.py doctor 和 deploy.py plan。备份后复用现有 Wiki，仅新装时下载并校验匹配的安装包。按目标系统执行 deploy.py auto，配置自启和私有访问。不得覆盖已有项目。
3. Linux 服务器建议搭配 noVNC，仅供管理员通过 SSH 隧道在浏览器维护 LLM Wiki。先复用已有桌面，全新无桌面环境按手册配置。不要向员工开放桌面或分发维护凭据。
4. 打开 LLM Wiki 的“设置 → API + MCP”。不在 LLM Wiki 中配置或更改大语言模型、服务商、模型接口、API Key 或令牌。不得索取、生成或写入这些凭据。仅当已有有效访问授权时，开启“启用本地 HTTP API”和下方的“启用 MCP 访问”，保持“允许无 token 访问”关闭，保存后确认服务运行。默认仅本机访问。若无法操作桌面，主动告诉用户以上步骤。
5. 在已有授权的维护端调用 llm_wiki_projects 验证项目。缺少原版访问授权时，标记该项待验证，不开启匿名访问，继续检查独立的 Agent-Wiki 服务。
6. 员工端通过 agent_wiki 连接 /mcp，使用员工个人 reader 凭据。验证工具发现和实际查询，不向员工提供原版或管理员凭据。
7. 优先在隔离环境使用带图表的合成 Markdown 验证发布前不可见、发布后可查表取图并导出 Word。使用 noVNC 时，关闭管理浏览器并断开管理隧道，复测员工仍可查询，再撤回样例并确认旧编号失效。若已有获准的摄取能力，再用合成 Word 单独验证资料源导入。否则标明“原版摄取未验证”，无需为此配置模型。

遇到问题先查脱敏日志和对应版本的官方文档，在授权内修复并复测。交付访问入口、配置位置、样章路径、各项实测结果和回滚方法。缺少授权或环境条件时，先完成其余步骤，再列出阻塞项。仅通过本地样例时，不得宣称远程验收通过。

最后请主动告诉用户：“有不懂的地方，直接问我就行。比如‘怎么导入第一份资料？’‘怎么让同事查到这张图？’‘怎么用知识库写一份方案？’我会根据你的权限和当前部署情况，一步步带你操作。”
~~~

</details>

已有项目直接接入。新装请按系统选择 [Windows、Linux 或 macOS 安装包](https://github.com/Runaway520/Agent-wiki/releases/tag/wiki-v0.6.13)。[部署任务](docs/agent-deploy.txt) · [故障处理](docs/operations.md) · [三端测试](https://github.com/Runaway520/Agent-wiki/actions/workflows/platform-check.yml)

[![从本地合成样例到企业只读查询，选择 Windows、Linux、macOS 或 AI Agent 安装](docs/screenshots/agent.png)](https://runaway520.github.io/Agent-wiki/#practice)

**[管理后台与 HTTP MCP](docs/suite.md)**　｜　**[知识库建设与摄取](docs/builder.md)**　｜　**[Codex 接入与导出 Word](docs/reader.md)**

先用 Python 3.12 试一份虚构样例。安装器会在虚拟环境中运行测试，通过 MCP 取回图片并生成 Word。

~~~bash
git clone https://github.com/Runaway520/Agent-wiki.git
cd Agent-wiki
python install.py
~~~

以上命令只跑合成样例。团队部署请使用 [deploy.py 和 HTTP 指南](docs/suite.md)。管理人员在 LLM Wiki 的「资料源」导入文件，核对来源页和配图后发布。员工按个人权限读取已发布的资料。

## 从原始资料到交付物

[![图文组装演示：从原文选出标题、说明、表格和图，重组成 Word 样章](docs/screenshots/workflow.png)](https://runaway520.github.io/Agent-wiki/#flow)

<details>
<summary>查看存储结构、工具和适用范围</summary>

[![原版 Wiki 摄取、Markdown 图片引用与 MCP 取图](docs/screenshots/arch.png)](https://runaway520.github.io/Agent-wiki/#concept)

| 使用场景 | 调用方式 |
| --- | --- |
| 查文字和表格 | search_knowledge 按关键词找正文、标题、单元格 |
| 按章节找原图 | search_images 按图注、章节或文件名找候选，get_context 核对上下文 |
| 组织材料 | get_materials 选取同一页面的有序内容块，get_image 取回经摘要核验的图片 |
| 导出样章 | reader.py 生成 bundle.json、图片和可编辑的 report.docx |

已有摄取能力时，进入「资料源」导入文件，再到「活动」查看结果。打开生成的来源页，例如 `wiki/sources/monitor.md`，核对正文与表格。图片引用示例为

~~~markdown
![主机监控采样分布](../media/monitor/chart.png)
~~~

页面引用指向 `wiki/media/monitor/chart.png`。若原版只生成图片集，先确认图片与正文的关系，再补入具体章节。Agent-Wiki 读取已有 Markdown，按版本核对文件摘要。无需独立图库，也不会将同一份 Word 再编译一遍。

[![知识摄取优先用旗舰模型，日常调用先试高性价比模型，复杂任务按需切换强推理模型](docs/screenshots/models.png)](https://runaway520.github.io/Agent-wiki/#models)

摄取会把知识写进 Wiki 页面，不会改变模型参数。选型时用同一组业务问题试答，先核查资料是否完整、智能体是否找对图文，再比较回答质量与调用成本。

[数据与权限](docs/architecture.md) · [运维、限额和旧版迁移](docs/operations.md) · [Agent 任务示例](docs/agents.md) · [Codex Skill](.agents/skills/agent-wiki/SKILL.md) · [验收范围](docs/evidence.md)

</details>

## 致谢与引用

感谢 [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) 的作者和贡献者。Agent-Wiki 是独立增强服务，直接使用 LLM Wiki 项目目录，保留原文、章节和原图的对应关系。

[LLM Wiki 中文说明](https://github.com/nashsu/llm_wiki/blob/main/README_CN.md) · [python-docx](https://python-docx.readthedocs.io/) · [数据安全](SECURITY.md) · [企业内部使用许可](LICENSE) · [LLM Wiki 原版 GPL-3.0 许可](installers/LICENSE-LLM-Wiki.txt) · [原版对应源码和校验值](https://github.com/Runaway520/Agent-wiki/releases/tag/wiki-v0.6.13)

## 使用许可

**允许企业免费部署和内部商用，禁止未经书面授权对外商业化。** 企业可在内网或私有云部署、修改，员工可远程使用，也可以把生成的方案、标书和报告交付客户。不得转售软件、打包销售、提供商业托管或收费部署服务。

Agent-Wiki 自有内容采用[源码可用许可](LICENSE)。[历史 MIT 授权](LICENSE-MIT-HISTORICAL.txt)继续有效。LLM Wiki 及其他第三方组件遵循各自许可。
