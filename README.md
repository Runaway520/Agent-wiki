![企业私有知识库 · 让 AI 按企业规则回答](docs/screenshots/overview.png)

<p align="center">
  <a href="https://github.com/Runaway520/docx-wiki-immich/raw/refs/heads/main/docs/index.html"><strong>下载单页 HTML 交互指南</strong></a>　·　
  <a href="#agent-快速接入">Agent 快速接入</a>　·　
  <a href="docs/deploy.md">私有化部署</a>　·　
  <a href="docs/knowledge.md">知识建设指南</a>
</p>

**大模型提供通用能力，知识库让 Agent 依据企业的制度、数据和经验回答问题。**

> 双击下载的 `index.html` 即可离线体验。若显示源码，请在[文件页](docs/index.html)选择 **Download raw file**。

## 为什么要建设企业私有知识库

[![IDC 机房建设案例，从端口告警到机柜定位，示范怎样匹配我方产品与实施服务](docs/screenshots/decision.png)](examples/idc/checks.md)

**[客户需求与资料摘录](examples/idc/sources.md)**　｜　**[完整技术方案与核对表](examples/idc/checks.md)**

<details>
<summary>用这个 IDC 机房案例试试你的 Agent</summary>

> “机房投运后，夜班只有一名值班员。交换机端口出了问题，他怎么知道该去哪个机柜？温湿度和 UPS 状态也想一起看。”

大模型能把这段话拆成监控、定位和交接任务。要写成**我方能提供的方案**，售前还要知道产品能监控什么、实施团队做哪些工作、客户现场缺哪些条件。

| 方案要回答的问题 | 查什么 | 怎样落到方案里 |
| --- | --- | --- |
| 告警后去哪里找设备？ | CMDB 实机记录和产品技术方案 K1、P1 | 建议核对上架台账，演练按设备名查机柜 |
| 哪些状态能监控？ | 监控中心功能清单 K2–K4 | 分列主机、端口、动环指标，客户的 UPS 型号另行核实 |
| 上线时谁来教、交付什么？ | 实施、培训与交付清单 P2、P3 | 建议安排值班演练，移交操作手册和测试、培训报告 |
| 配电和制冷施工也包含在内吗？ | 部署环境说明 P4、项目分工文件 | 现有资料未覆盖，待确认。向客户索取工程分工表 |

客户需求为模拟场景，知识库快照和提供方资料已分别列出脱敏摘要。下载仓库后，在根目录把下面的任务交给 Agent 即可试答，无需账号或服务。

```text
只读 examples/idc/sources.md，根据客户建设需求和我方产品、服务资料，
写一份 IDC 机房运维技术方案。用交换机端口异常演示怎样接警、找设备和确认恢复。
另附一张售前核对表，逐项标出依据编号、实施建议、待确认事项和需补充的资料。
```

[查看参考方案，再试三个追问](examples/idc/checks.md)。本练习检验依据是否用对。要测试 Wiki 检索和 Immich 原图取回，请继续查看 [Agent 快速接入](#agent-快速接入)。

</details>

## 同一套方法可以用在哪里

![十二个业务场景，示例为数据分析：核对统计口径，解释两份报表的活跃客户数差异](docs/screenshots/scenarios.png)

<details>
<summary>展开 12 个场景的资料清单与任务示例</summary>

- **让专业判断随人员交接。** 复盘时记录当时的约束、备选方案、取舍理由和失效条件。下次碰到相似问题，接手人先判断条件是否仍然成立。
- **让多个部门用同一份依据。** 一项规则发生变化时，维护人员标记替代关系，业务团队据此检查客服话术、员工手册和培训内容，减少各自维护一套答案的工作。
- **让经验经得起追问。** 可以回到制度条款、原始表格或对应截图，分辨公司正式规定、项目特例和个人建议。缺少依据的问题成为下一批待补充的知识。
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

![从本地合成样例到企业只读查询，选择 Windows、Linux、macOS 或 AI Agent 安装](docs/screenshots/agent.png)

**[统一维护人员 · 入库与交接](docs/field-guide.md)**　｜　**[知识库使用人员 · 只读查询](docs/reader.md)**　｜　**[Codex Skill](.agents/skills/enterprise-wiki/SKILL.md)**

<details>
<summary>复制安装提示词和本地演示命令</summary>

把下面这段话交给有终端权限的 Agent，或直接使用后面的命令。

```text
从 https://github.com/Runaway520/docx-wiki-immich.git 获取完整项目。
先阅读 AGENTS.md、SECURITY.md 和 install.py，在仓库根目录运行安装器。
仅使用合成数据。检查这次运行生成的 materials/bundle.json 和 report.docx，
报告表格数、原图数、重复导入结果及文件路径。不要上传资料或启动服务。
```

准备 Git、Python 3.10+、venv 和 pip。首次安装需要访问软件包源。安装器在仓库内创建虚拟环境、安装依赖、运行测试并生成合成样例。

```bash
git clone https://github.com/Runaway520/docx-wiki-immich.git
cd docx-wiki-immich
python3 install.py
```

Windows 在仓库根目录将最后一行换为 `py -3 install.py` 或 `python install.py`。在本次输出的 `demo/run-*/` 里查看 `sample.docx`、`materials/bundle.json` 和 `report.docx`。原文两次引用同一张图，去重后保存一份，重复导入显示 `unchanged`。样章包含一张原生表格和一张原图。此演示不需要 GPU、Docker、模型或企业账号。

</details>

<details>
<summary>复制企业查询提示词和连接核验命令</summary>

安装客户端后，请维护人员提供获准的 Wiki 项目、有效版本、测试关键词和只读取图入口。按[读者配置](docs/reader.md)把连接参数和令牌注入实际执行命令的进程。不要把密钥发给 Agent。已有文章和图库照片需要先建立关联索引。

在 Codex 中打开完整仓库，保留 [`$enterprise-wiki` Skill](.agents/skills/enterprise-wiki/SKILL.md)。把下面的主题换成自己项目中的词。

```text
$enterprise-wiki 检查连接，检索“新员工入职”，核对制度版本和适用地点。
先回答第一周要办哪些事，标明原文位置和未覆盖的问题。
只在确实需要操作示意图时才取图并核验。不要修改库或代为提交申请。
```

使用 WorkBuddy 或其他 Agent 时，可按[智能体操作手册](AGENTS.md)运行同一套命令，或读取获准的素材包。各客户端对 Skill 的发现方式可能不同。

### 命令行核验（Bash）

以下命令在仓库根目录执行。请先完成只读配置，输入与实际索引匹配的关键词。

```bash
source .venv/bin/activate
python dwi.py doctor
read -rp "请输入原文关键词 " TERM_KB
python dwi.py search "$TERM_KB"
python dwi.py catalog "$TERM_KB"
read -rp "请输入命中的 dwi- 索引键，不带 .md " KEY
python dwi.py inspect "$KEY" --wiki --find "$TERM_KB" --context 3
```

`search` 返回文章路径，`catalog` 在原始索引中找关键词，`inspect` 读取相邻内容块。核对出处后，纯文字任务可以直接作答。需要验证配图时，选择带有 `assetId` 的**块号**。

```bash
read -rp "请输入图片块号 " N
python dwi.py doctor "$KEY" --image "$N"
```

只看到 `Wiki OK` 不能证明图库可用。出现 `Immich OK` 才说明本次取图和摘要校验通过。需要导出时，参阅[素材包与交付示例](docs/agents.md)。

</details>

## 从原始资料到交付物

![图文组装演示：从原文选出标题、说明、表格和图，重组成 Word 样章](docs/screenshots/workflow.png)

**LLM Wiki** 存原文与索引，**Immich** 存原图，**Agent** 按需取材。当前工具可导入 DOCX，导出素材包和 Word 样章。

<details>
<summary>查看架构图、联调结果与能力边界</summary>

企业知识可以涵盖制度、业务经验、技术资料和决策记录。**这个仓库首先实现了其中一条可运行的路径，从 DOCX 原件到可追溯的文字、表格和图片。** 仓库名里的 DOCX 表示当前导入器的输入格式，输出由具体任务和 Agent 可用工具决定。

| 环节 | 现有实现 |
| --- | --- |
| 统一维护人员入库 | 核对原件后按顺序提取内容，保留章节与原始位置。将图片原件存入 Immich，把图片编号、摘要与正文、表格写入 Markdown 索引，发布至 LLM Wiki |
| 使用人员检索 | 通过 Wiki API 定位内容，核对版本和上下文。按需通过 Immich MCP 取回原图，用 SHA-256 验证文件与索引一致 |
| Agent 交付 | 可以直接回答问题，也可导出含块号和图片路径的素材包，或生成 Word 样章。课件、网页、报表等取决于配套工具 |

### 图文入库流程与实测范围

<p align="center"><img src="docs/knowledge-flow.svg" width="660" alt="企业资料解析后将原图保存到 Immich，文字、表格与图片索引发布到 Wiki，Agent 检索后按需取图并组织回答"></p>

在[一次真实环境复测](docs/field-guide.md)中，维护人员核对了 1,607 个内容块、8 张表和 98 张原图。使用端从空目录导出 12 个内容块，生成含 3 张图、1 张表的 Word 样章。两个客户端共用现有服务凭据，尚未验证独立账号权限隔离和多人并发。

当前读取常规正文、内置标题、简单表格和嵌入的 PNG/JPEG。单个 DOCX 上限 128 MiB，解压总量 256 MiB，单图 16 MiB，网关可能另有限制。重组内容时无法完整还原复杂版式、修订、浮动位置、合并单元格或页眉页脚。导入缓存使用单进程写入，本地发布需要支持硬链接的文件系统。参见[批量操作与限制](docs/operations.md)。


维护人员接手已经入库的资料时，可用 `python dwi.py doctor KEY --source "原件.docx"` 比对原始文档与索引，并逐张校验原图。需先在虚拟环境中配置只读连接，用实际索引键替换 `KEY`。详见[交接核验步骤](docs/field-guide.md)。

**能力边界。** 本仓库没有内置 ERP、CRM、审批或实时数据连接器，也不自动判定制度是否有效。接入其他数据源需要适配器和授权。统一身份、细粒度权限、审计、撤权及备份恢复由企业按[架构与验收清单](docs/architecture.md)落实。

</details>

<details>
<summary>查看私有化部署与试点验收要点</summary>

私有知识回答的是“企业依据什么做判断”，私有化部署回答的是“数据在哪里处理、谁可以访问”。即使 Wiki 和图库都在内网，云端模型仍可能收到正文、截图和提示词。上线前应核查编译、检索、推理、日志、缓存和导出文件的去向。详见[数据安全说明](SECURITY.md)。

建议用一组真实问题做前后对照。记录查找和审核用时、可追溯到原件的结论比例、过期条款误用次数，以及缺少依据时是否正确暂停。将首次整理成本与日常维护、模型和存储费用分开。用不同账号验证越权和撤权，不以回答流畅度代替安全验收。

</details>

## 致谢与引用

感谢 [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) 的作者和贡献者。本项目借鉴其结构化知识整理思路，通过 Wiki API 检索原文，并结合 [Immich](https://github.com/immich-app/immich) 和 [ImmichMCP](https://github.com/barryw/ImmichMCP) 取回原图。

[LLM Wiki 中文说明](https://github.com/nashsu/llm_wiki/blob/main/README_CN.md) · [python-docx](https://python-docx.readthedocs.io/) · [数据安全](SECURITY.md) · [MIT 许可证](LICENSE)
