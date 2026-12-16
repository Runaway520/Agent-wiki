# 从一份技术方案到团队共用的图文素材

管理员做一次入库。售前日常只做第 1、2、5 步。先在试点项目验证一份获准的 DOCX，再扩大范围。

**一张图是怎么找到的？** Word 内嵌的原图进入 Immich。导入器把段落、表格、图的位置、图片摘要和 assetId 放进同一个 Markdown 索引。Wiki 保存这份索引。读者定位段落后只下载所选图片，智能体再按模板生成所需材料。索引包含原文，按原件密级管理。

## 1. 准备环境

| 位置 | 安装与配置 | 验收 |
| --- | --- | --- |
| Linux 服务端 | 已有服务直接复用。新建请先做 [Linux 部署](deploy.md)，准备 LLM Wiki 项目、Immich 图库、ImmichMCP | Wiki 开启鉴权并记录固定项目 ID。确认项目实际目录、MCP 模式、图库账号与原图返回方式 |
| 入库机 | Python 3.10+、venv、pip、受限上传入口、项目 raw/sources 写权限 | 能读源文件，能持久保存导入缓存 |
| 读者机 | Python 同上、Wiki 读取权限、只读取图入口 | 无需原始 Word、写权限或导入缓存 |

客户端无需显卡、Docker 或本地大模型。Windows 可从 GitHub 下载 ZIP 并解压，或运行下列命令。已有代码时进入包含 install.py 的目录直接安装。

```powershell
git clone https://github.com/Runaway520/docx-wiki-immich.git
cd docx-wiki-immich
python --version
python install.py
$py = '.\.venv\Scripts\python.exe'
& $py dwi.py --help
```

Linux 客户端使用 `python3 install.py` 和 `.venv/bin/python dwi.py --help`，环境变量的 Bash 写法见[操作手册](operations.md)。安装器只准备客户端。先检查本地测试和示例输出，打开生成的 sample.docx。示例通过只能说明本机能处理合成文件。

## 2. 连通三个入口

优先使用组织提供的 HTTPS 地址。若服务只开放内网 HTTP，使用获准的 SSH 本地转发。以下为同一服务器、gateway 模式、原图返回 URL 的例子。端口按实际部署填写。第一窗口运行后保持打开，首次连接核对主机指纹。

```powershell
$login = Read-Host 'SSH 用户名@服务器'
$dst = Read-Host '从 SSH 服务器可访问的服务主机地址'
ssh -N -o ExitOnForwardFailure=yes -L "127.0.0.1:29828:${dst}:19828" -L "127.0.0.1:25000:${dst}:5000" -L "127.0.0.1:22283:${dst}:2283" $login
```

左侧 127.0.0.1 限制入口只在本机可用。右侧 dst 按服务监听地址填写。实测环境中 Wiki 的服务器回环地址拒绝连接，改用服务器内网地址成功。服务分布在不同主机时分别指定目标。SSH 转发不会缩减上游权限。

第二窗口进入工具目录，设置以下变量。每次新开窗口重新配置。客户端不会自动加载 .env.example。

```powershell
$py = '.\.venv\Scripts\python.exe'
function Read-PrivateValue($label) {
  [System.Net.NetworkCredential]::new('',(Read-Host $label -AsSecureString)).Password
}
$env:LLM_WIKI_URL = 'http://127.0.0.1:29828'
$env:LLM_WIKI_PROJECT = Read-Host 'Wiki 项目 ID'
$env:LLM_WIKI_API_TOKEN = Read-PrivateValue 'Wiki API 令牌'
$env:IMMICH_MCP_URL = 'http://127.0.0.1:25000/mcp'
$env:MCP_MODE = 'gateway'
$env:IMMICH_URL = 'http://127.0.0.1:22283'
$env:IMMICH_API_KEY = Read-PrivateValue 'Immich 原图只读密钥'
& $py dwi.py search '监控'
```

- Wiki 和 Immich 填服务根地址。MCP 填完整路径。HTTPS 远程 MCP 还要执行 `$env:IMAGE_WIKI_TOKEN = Read-PrivateValue 'MCP 入口令牌'`。本地转发到带鉴权入口时同样设置。
- gateway 会按需启用工具。静态工具列表设 `$env:MCP_MODE='static'`。仓库部署示例的读写入口与上述现有服务端口不同，见[部署配置](deploy.md)。
- 原图工具直接返回字节时省略 Immich 地址、只读密钥和第三条转发。返回 URL 时客户端用已配置的 Immich 地址下载，核对资源路径与 SHA-256。不要把密钥放入提示词、Git 或日志。用完关闭窗口。

## 3. 管理员预检并入库

先核对文件摘要。同名同版本也可能换过图。选定唯一基准，保留原件。以下操作在私有目录保存缓存。首次可选择上一步生成的 sample.docx。

```powershell
$src = Read-Host '单个 DOCX 的绝对路径'
Get-FileHash -Algorithm SHA256 -LiteralPath $src
$work = Join-Path $HOME 'private-dwi-pilot'
& $py dwi.py import $src --data "$work/preview"
Get-ChildItem "$work/preview/sources"
```

检查 Markdown 的文字、表格、图片顺序和图数。离线预览中的 local- 编号不能发布。确认上传入口有授权并指向读者能访问的图库。导入账号和读者账号分开配置，下面在管理员窗口运行。

```powershell
$env:IMMICH_MCP_URL = Read-Host '上传专用 MCP 完整 URL'
$env:LIBRARY_ID = Read-Host '本图库固定标识'
# 若上传入口需要令牌，重新设置 IMAGE_WIKI_TOKEN
& $py dwi.py import $src --data "$work/live" --upload
& $py dwi.py import $src --data "$work/live" --upload
Get-ChildItem "$work/live/sources"
```

首次输出 dwi- 开头的索引键、块数及去重图数。第二次应显示 unchanged。批量时将文件路径换成文件夹。固定图库标识、上传 URL 和缓存，避免多进程同时写入。备份整个 live 目录。缓存丢失后先核对历史映射，不能假设工具会扫描整个图库自动认领旧图。

## 4. 发布到正确的 Wiki 项目

确认项目 ID 与磁盘路径属于同一项目。Wiki 读取令牌不能代替文件写权限。二选一。

**挂载目录**。在可访问项目原始目录的导入机执行。目标必须已存在且支持硬链接。命令会发布这个缓存批次的全部索引。

```powershell
$target = Read-Host '项目 raw/sources 目录'
& $py dwi.py publish $target --data "$work/live"
```

**仅 SSH/SFTP**。实测采用单文件发布。用 SFTP 客户端进入已核对的项目 raw/sources。对照以下命令记录本地索引摘要，必须与文件名中的 64 位摘要一致。

```powershell
$key = Read-Host '本次 dwi- 索引键，不带 .md'
Get-FileHash -Algorithm SHA256 -LiteralPath "$work/live/sources/$key.md"
```

以二进制方式上传该在线 Markdown 至同目录唯一临时名，核实 Wiki 进程可读。下载临时文件复算摘要或用服务器 sha256sum 比对。确认目标不存在后用无覆盖重命名恢复原文件名。若已存在，仅在内容完全一致时复用。不要上传缓存、密钥或改写换行符。保留原 DOCX。

先用下一步直接读取。若需要触发 Wiki 处理并已确认编译权限、模型和费用，可运行 `& $py dwi.py rescan`。重扫请求返回成功不代表文章已经编译。撤回时只隔离本批新增的索引，核对衍生文章和其他引用后再决定是否清理图库。

### 维护人员交接时，怎样确认整份原件和图库一致？

新维护人员拿到一份已入库的文件时，先做只读核验。不要一上来就重新上传。请准备入库时的原始文件（保留文件名）、可信的索引键、Wiki 读取权限和对应图库的只读连接。若上一步切换到上传入口，请回到第 2 步的读取配置。

```powershell
& $py dwi.py doctor
& $py dwi.py catalog '文件名中的关键词'
$key = Read-Host '审核过的 dwi- 索引键，不带 .md'
$src = Read-Host '原始 DOCX 的完整路径'
& $py dwi.py doctor $key --source $src
if ($LASTEXITCODE -ne 0) { throw '核验未通过，请查看上方失败阶段与块号' }
```

Linux/macOS 在项目根目录执行 `.venv/bin/python dwi.py doctor "$key" --source "$src"`，先设置 key 和 src。核验不会修改共享服务，也不会重建导入缓存。

1. Wiki OK 和 Index OK 表示项目可读、索引摘要正确。
2. Source OK 表示程序已核对 DOCX 摘要，并用当前解析器重新生成索引、比对文件名、正文、表格和图片位置。文件另存后字节可能改变，同名不表示同一版本。
3. 有图片时，命令会下载所有关联原图，逐一核对格式和 SHA-256。同一摘要与图片编号组合只查一次。大批量执行前估算网络开销。最后看到 Immich OK 和链接数量才算全部通过。无图文档不会测试图库。

若失败，记录最后显示的阶段与块号，核对版本、解析器、权限及图库资产。通过后交接有效版本、允许用途、测试关键词、索引键和图片块号。不要交接上传令牌或服务器管理账号。摘要校验无法判断截图的业务适用性，仍需人工审核。

## 5. 售前从空目录取材

回到读者配置。先用 search 查询编译文章，再对原始索引执行 catalog。下例关键词来自一次监控资料验收，使用其他文档时换成原文中的词。

```powershell
& $py dwi.py search '主机监控'
& $py dwi.py catalog '主机CPU监控'
$key = Read-Host '复制命中行开头的 dwi- 键'
& $py dwi.py inspect $key --wiki --find '主机CPU监控' --context 2
```

catalog 不带词只列键。带词时逐份下载索引、校验摘要，在本机匹配文件名与内容块，输出命中块号，不下载图片。默认检查前 20 份，下页加 `--offset 20 --limit 20`。每批最多 100 份，目录请求上限 10000 个文件。大项目建议维护按版本分区的索引清单。已知键可直接 inspect。查不到时核对项目和分页，勿据此判断产品能力。

阅读相邻块，选取标题、正文、对应图片和表格。下面输入空格分隔的块号，每次使用新的输出路径。

```powershell
$ids = (Read-Host '按原文顺序输入块号').Trim() -split '\s+'
$out = Join-Path $HOME ('dwi-' + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $out
& $py dwi.py bundle $key "$out/materials" --wiki --blocks @ids
& $py dwi.py report $key "$out/report.docx" --wiki --blocks @ids
```

检查 materials/bundle.json 中 origin 为 wiki，图片文件存在。断网打开 Word 核对图表。交给 Codex 或 WorkBuddy 时只提供获准的素材包。例如“读取 bundle.json，选用对应原图制作三页培训材料，保留原表数值，未覆盖的指标标为待确认，另存内部来源表”。PPT、网页、PDF 等需要智能体具备对应输出工具。详见[交付说明](agents.md)。

## 6. 实测记录与故障定位

### 从 GitHub 重新安装并模拟两个角色

在同一台 Windows 电脑上分别克隆两份公开仓库，新建两个虚拟环境运行安装器。维护端从服务器取回既有原件，在没有历史缓存的目录重新导入。该图库返回了与原索引一致的图片编号，第二次导入显示 unchanged。发布文件与服务器索引逐字节一致。在 Wiki 目录用临时文件验证 SFTP 写入与回读后清理，保留既有索引，没有重复触发编译。不同图库的重复上传行为可能不同，交接优先使用第 4 步的只读核验。

维护端使用新增的 doctor --source 核对 1607 个内容块、8 张表、98 张不同原图。使用端从空目录通过 Wiki 检索并按图片块号验证原图，导出 12 个内容块。Word 中 3 张图片的摘要及 1 张表格的单元格文字均与原件一致。

Codex 在新克隆的项目中发现并启用了 enterprise-wiki。验收直接执行 Skill 中的客户端命令，未测试自然语言自动选用技能。两个进程使用现有服务凭据，未验收独立账号隔离或多人并发。上线前请单独验证越权访问和撤权，见[验收清单](architecture.md)。

### 首次建立图片映射的记录

一次已有服务的联调使用 Windows 客户端、Linux 服务器、SSH 转发和 SFTP。服务器与桌面同名原件有一张图不同。以服务器原件为准，解析出 1607 个内容块、8 张表、98 张不同原图。先通过历史清单逐图回读比对，单独迁移了 97 条匹配关系，另上传并回读 1 张。历史映射迁移属于本次专项操作。新用户按第 3 步建立自己的缓存。

独立读者进程在空目录运行。普通搜索命中了主题文章，未返回新索引。catalog 找到了原始索引。素材包导出 13 块、4 张图，Word 另选 12 块、3 张图和 1 张表，内嵌图片摘要一致。本次没有从零重装服务、验证多人并发或测试其他格式渲染。

| 现象 | 先检查 |
| --- | --- |
| SSH 已连，接口拒绝 | 转发右侧的地址、监听端口和服务状态 |
| 401 或 403 | 分别检查 Wiki 令牌、MCP 入口令牌、Immich 下载密钥与资源权限 |
| Wiki 文章可搜，catalog 为空 | 项目 ID、raw/sources 实际位置、文件名与读取权限 |
| 找不到工具 | 检查 gateway 与 static、上传与读取入口 |
| 摘要不符 | 暂停交付，核对源文件版本、换行转换、响应截断和原图 ID |
| 导入冲突 | 检查离线和在线缓存是否分离、图库与入口是否改变。保留旧缓存 |
