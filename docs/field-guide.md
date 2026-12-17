# 从一份 Word 到项目里的图文索引

> 网页上传、审核、个人令牌、HTTPS MCP 与可选视觉检索请先看 [团队整合版](suite.md)。下文涉及命令行和 SSH 的操作独立于网页审核权限。

## 1. 先试合成样例

在维护电脑准备 Git 和 Python 3.10+，进入新的工作目录。Windows 可用 PowerShell，Linux 和 macOS 可用终端。

```bash
git clone https://github.com/Runaway520/Agent-wiki.git
cd Agent-wiki
python install.py
```

根据平台把最后一行换成 `py -3 install.py` 或 `python3 install.py`。安装器创建虚拟环境、安装 python-docx 并运行单元测试和本地 MCP 演示。安装依赖需能访问包源。演示只用合成文件，不需要 Wiki 账号。出现 `unchanged` 和 `DOCX OK` 后，检查输出目录中的材料。

- `sample.docx` 中两个章节引用同一张图。
- `project/wiki/media/agent-wiki/` 只有一份图片。
- `project/raw/sources/` 中的 Markdown 可读，`project/.agent-wiki/` 保留完整结构和原文位置。
- `materials/` 包含图片、bundle.json 和可编辑的 report.docx。

## 2. 准备独立试点项目

请先按 [LLM Wiki 上游说明](https://github.com/nashsu/llm_wiki) 创建项目，确认项目根目录内有 raw/sources。容器部署要找到实际持久化挂载目录。按客户和读取权限划分项目。导入前确认 Wiki 自动编译、模型及备份的资料去向。

[部署指南](deploy.md)说明服务器目录和只读接入。下方示例使用 Bash，Windows 激活命令为 `.venv\Scripts\Activate.ps1`，也可以直接把 python 写成 `.venv\Scripts\python.exe`。

## 3. 在维护电脑解析

选择一个新的私有暂存目录。不要把资料放进仓库，尤其不要把项目根目录提交到 Git。

```bash
source .venv/bin/activate
umask 077
STAGE=$(mktemp -d)
python agent_wiki.py --project "$STAGE" import "/private/approved.docx"
python agent_wiki.py --project "$STAGE" verify
```

也可以传入目录，批量读取其直接子文件中的小写 .docx。检查输出的 aw- 索引键、块数和图片引用数。一个文件如果没有图片，verify 可以显示 0。按实际内容抽查章节、图注、原图、表格和版本。对同一份原件重复导入会复用相同内容。索引或文件已被改动时会报错，不会覆盖。

## 4. 写入 Wiki 项目

若项目已安全挂载到维护电脑，执行以下命令。将示例路径换成真实项目根目录。

```bash
PROJECT=/srv/wiki/team
python agent_wiki.py --project "$PROJECT" publish "$STAGE"
python agent_wiki.py --project "$PROJECT" verify
```

若项目在远程 Linux 上，用 SFTP 或以下命令传送暂存目录，务必包含隐藏的 .agent-wiki。示例使用已预配的 SSH 别名 wiki-maint，服务端脚本部署见[部署指南](deploy.md)。

```bash
REMOTE=$(ssh wiki-maint mktemp -d)
scp -r "$STAGE/." "wiki-maint:$REMOTE/"
ssh wiki-maint python3 /opt/agent-wiki/agent_wiki.py --project /srv/wiki/team publish "$REMOTE"
ssh wiki-maint python3 /opt/agent-wiki/agent_wiki.py --project /srv/wiki/team verify
```

发布顺序为原图、结构化清单、Markdown。单文件需支持硬链接，批次不提供事务回滚。归档私有暂存文件。请管理员为读者配置必要的只读权限，新建文件默认仅创建者可读。每次发布后复核。Wiki 界面未更新时请检查上游监视设置或按项目要求重扫，MCP 直接读项目目录，不依赖模型编译。

## 5. 交接

在[读者流程](reader.md)中使用另一只读身份，搜索一个已知关键词，核对上下文和一张原图，导出到空目录。原图按 SHA-256 校验，文字、表格和图注仍需对照原件。检索成功不代表已通过权限隔离验收。
