# 用 Codex 连接企业 Wiki 和 Immich

本项目提供一个仓库级 Skill，名称为 `$enterprise-wiki`。它指导 Codex 执行本地 Python 客户端。客户端通过 LLM Wiki HTTP API 查找索引，再通过 Immich MCP 下载对应原图。无需另外安装两个 Skill，也无需向 Codex 全局注册 MCP。上传和发布由管理员另行执行。

## 1. 选择起点

- 只有源码时，先跑下面的本地演示。演示使用合成数据和模拟服务，无法读取任何企业资料。
- 有 Wiki 和图库但没有关联索引时，先由管理员按[实操指南第 3、4 步](field-guide.md)导入一份获准 DOCX 并发布在线索引。已有 Wiki 文章和图库照片不会自动配对。请管理员提供测试关键词及对应的索引键、图片块号。
- 已有授权项目和图文索引时，准备 Wiki 服务根地址、固定项目 ID、API 令牌、只读 Immich MCP 地址与模式。先向管理员确认数据可以交给拟使用的智能体及模型。

## 2. 安装读者端

要求 Git、Python 3.10+、pip 和 venv。先检查代码和安装脚本。Windows PowerShell 示例：

```powershell
git clone https://github.com/Runaway520/docx-wiki-immich.git
cd docx-wiki-immich
python install.py
$py = '.\.venv\Scripts\python.exe'
& $py dwi.py doctor --help
```

若只有 py 命令，使用 py -3 install.py。Linux/macOS 对应命令为 python3 install.py 和 .venv/bin/python dwi.py doctor --help。安装器执行测试、生成演示文件，不会创建服务器、配置凭据或改动全局 Skill。

## 3. 配置只读连接

在受控终端设置变量。示例使用 HTTPS，按本企业地址替换。SSH 转发请看[隧道配置](field-guide.md)。不要使用公网明文 HTTP。环境变量只在当前进程和继承它的子进程中有效，程序不会自动读取 .env.example。

```powershell
function Read-ReaderSecret($label) {
  [System.Net.NetworkCredential]::new('',(Read-Host $label -AsSecureString)).Password
}
$env:LLM_WIKI_URL = Read-Host 'Wiki 根地址，不含 /api/v1'
$env:LLM_WIKI_PROJECT = Read-Host '固定项目 ID'
$env:LLM_WIKI_API_TOKEN = Read-ReaderSecret 'Wiki 令牌'
$env:IMMICH_MCP_URL = Read-Host '只读取图 MCP 完整 URL，含 /mcp'
$env:MCP_MODE = Read-Host 'static 或 gateway'
$env:IMAGE_WIKI_TOKEN = Read-ReaderSecret '远程 MCP 网关令牌'
```

如果 MCP 只返回原图 URL，另执行以下两行。返回内联图片字节时跳过。通过回环隧道访问且入口没有网关令牌时，省略上一段最后一行。

```powershell
$env:IMMICH_URL = Read-Host 'Immich 根地址'
$env:IMMICH_API_KEY = Read-ReaderSecret '图库只读密钥'
```

Linux/macOS 使用 Bash。按相同条件省略不需要的密钥。下列地址为占位符。

```bash
export LLM_WIKI_URL=https://wiki.example.org LLM_WIKI_PROJECT=replace-me
export IMMICH_MCP_URL=https://images.example.org/mcp MCP_MODE=static
read -rsp 'Wiki token: ' LLM_WIKI_API_TOKEN; echo; export LLM_WIKI_API_TOKEN
read -rsp 'MCP token: ' IMAGE_WIKI_TOKEN; echo; export IMAGE_WIKI_TOKEN
# 仅 URL 下载模式需要以下两行
export IMMICH_URL=https://photos.example.org
read -rsp 'Immich key: ' IMMICH_API_KEY; echo; export IMMICH_API_KEY
```

## 4. 先验证连接，再交给智能体

```powershell
& $py dwi.py doctor
& $py dwi.py search '主机监控'
& $py dwi.py catalog '主机监控'
$key = Read-Host '输入命中的 dwi- 索引键，不含 .md'
& $py dwi.py inspect $key --wiki --find '主机监控' --context 3
$n = Read-Host '输入带 assetId 的图片块号'
& $py dwi.py doctor $key --image $n
```

Bash 将 `& $py` 换成 `.venv/bin/python`，两处输入改为 `read -r key` 和 `read -r n`。把关键词换成你们样本文档的原文。命令失败时先修复对应环节。

| 看到的结果 | 意义和下一步 |
| --- | --- |
| Wiki OK | 鉴权及固定项目可访问。继续看目录读取结果 |
| Visible DWI indexes: 0 | 当前目录响应中没有符合命名要求的索引。核对项目、权限和发布路径 |
| Image NOT checked | 尚未验证图库，必须选一个真实图片块继续 |
| Index OK | 已用文件名中的摘要核验原始索引 |
| Immich OK | 指定原图已实际下载并核验 SHA-256。检查过程不会将原图保存到磁盘 |
| 401 / 403 | 按失败阶段核对 Wiki、MCP 网关或 Immich 原图权限 |
| 摘要不一致 | 暂停使用，核对源文件版本和图片编号 |

## 5. 在 Codex 中使用

用 Codex 打开完整仓库根目录，保留 [.agents/skills/enterprise-wiki/SKILL.md](../.agents/skills/enterprise-wiki/SKILL.md)。参阅 [Codex Skills 官方说明](https://developers.openai.com/codex/skills/)。若未发现技能，检查隐藏目录是否保留、项目是否可信，再重新打开客户端。仅复制 SKILL.md 会缺少 dwi.py 和虚拟环境。

让实际执行工具的进程获得只读环境变量。可在配置好的终端从仓库根目录启动已安装的 Codex CLI。桌面端或受限执行环境可能不会继承终端变量，请由管理员通过获准的凭据机制注入。先让智能体执行 doctor 核验，不要在提示词中提供密钥。

> $enterprise-wiki 先检查 Wiki 连接，再检索“主机监控”。列出命中文档和块号。选取同一版本的说明、表格和一张配图，验证原图后导出到新的私有目录。找不到依据时列出缺项，不上传资料。

其他智能体可按 [AGENTS.md](../AGENTS.md) 调用相同 CLI。是否能自动发现此 Skill 取决于客户端。Skill 只提供操作指导，读写隔离须由服务端落实。结束时关闭专用终端，按企业要求清理素材。
