# Agent-Wiki 工作约定

部署请求先读 docs/agent-deploy.txt、docs/suite.md、docs/operations.md 与 SECURITY.md。识别目标操作系统和 CPU。先执行 deploy.py doctor、plan。优先复用原版，首次安装从本仓库发布页获取适配包并校验，禁止借用其他架构。只有受理部署任务时才能安装和配置，阅读资料的任务不得借此部署。

主动检查用户已授权的系统凭据、桌面和基础设施接口。故障时查对应版本官方说明，最小化修复并复测。能自行解决的不交还用户。授权不足时完成无关步骤，准确报告未覆盖项。禁止规避操作系统控制或自动公开项目。

知识摄取只进 LLM Wiki。按 docs/builder.md 核查活动面板与实际生成的 Markdown。Agent-Wiki 只读页面与图片授权，补链需要明确编辑授权和版本校验。不要启动旧版图库、DOCX 旁路或 SSH 服务。员工读取遵循 .agents/skills/enterprise-wiki/SKILL.md。

改动后运行 python -m unittest、python try_wiki.py，并在隔离环境用官方 SDK 执行 python check_http.py。分别报告模拟样例、桌面实机和员工网络验证。
