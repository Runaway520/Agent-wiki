# 从批量导入到跨电脑取图

**[实操指南：安装、SSH 配置、入库、检索和验收](field-guide.md)**。已有服务可从第 2 步接入。普通搜索没有返回原始索引时，用 `dwi.py catalog 关键词` 查找索引键和块号。

如果目标是制作课件、网页、报表或知识问答，完成第 4 步的 inspect 后，使用 [bundle 素材包导出](agents.md) 代替 report。只有需要直接重组 Word 样章时才使用 report。

## 先分清三个位置

1. **导入机** 能读取待处理的 Word 文件，能访问上传专用的 ImmichMCP。导入目录只放同一授权范围的数据。一个数据目录只允许一个写入进程。
2. **Wiki 所在机** 已有打开的 LLM Wiki 项目及其 `raw/sources/` 目录。导入机有权写入此目录，或由管理员在 Wiki 所在机执行发布步骤。
3. **读者电脑** 能访问指定 Wiki 的 API 和只读图库 MCP。无需访问导入机的数据目录。

三者也可在同一台测试机上。命令采用 Bash，先在仓库根目录运行 `source .venv/bin/activate`。Windows 可以用 `.venv\Scripts\python.exe` 替换 python。配置示例见 [.env.example](../.env.example)，程序只读取进程环境，不自动加载文件。

## 1. 离线预检

把已获准处理的样本放入独立目录。先用 `demo.py` 生成的 sample.docx 测试。以下的目录名需按实际情况修改。

```bash
python dwi.py import ./inbox --data ./work/preview
```

查看 `work/preview/sources/` 下的 Markdown。确认标题层级、正文、表格、图片个数及出处。正文的内置 Heading 1 至 Heading 9 决定图片归属。无标题的图片保留所在位置，需人工复核。文件名和正文也可能包含客户信息，预检时一起检查。

## 2. 上传原图并生成索引

只在导入机执行。下列地址与 server/import.yml 的回环端口对应。LIBRARY_ID 自行取一个稳定、非保密的库标识，同一端点切换图库账号时必须换标识和数据目录。

```bash
export IMMICH_MCP_URL=http://127.0.0.1:5051/mcp
export LIBRARY_ID=demo-library
export MCP_MODE=static
python dwi.py import ./inbox --data ./work/catalog --upload
```

使用网关模式时设 `MCP_MODE=gateway`。远程连接需管理员批准的 HTTPS 入口和独立的 `IMAGE_WIKI_TOKEN`。避免将上传通道开放给读者。

程序按文件名和文档内容跳过已处理文件。共享重复图按 SHA-256 复用。上传的文件名为摘要加扩展名，原文件名和章节留在 Wiki。插入位置、正文、表格和图片 ID 写入 Markdown，`manifests/` 保留便于核查的 JSON。源文件名中的 64 位十六进制摘要来自 Markdown 本身。这里的“块号”从 1 开始，与原始 Word XML 位置是两个不同的字段。

## 3. 发布到指定 Wiki

此操作只复制已核验的 Markdown，不能借助只读 API 上传文件。先检查目标路径是否属于获准的项目。导入机没有挂载该目录时，将整个 catalog 通过受控方式移至 Wiki 主机，安装本工具后在该机执行 publish。目标文件系统必须支持硬链接。

```bash
python dwi.py publish /path/to/project/raw/sources --data ./work/catalog
```

记录输出的 `raw/sources/dwi-….md`。本命令发布该数据目录下的**全部**索引，包括旧版本。同名同内容会跳过，内容冲突会停止。需要分批审批时，分开数据目录。不要将不同授权范围的项目混放。

在 LLM Wiki 设置中开启有鉴权的 API，确定项目 ID。通过密码管理器注入 `LLM_WIKI_API_TOKEN`，不把密钥写入仓库。若未自动发现来源，确认允许索引费用后再执行重扫。

```bash
export LLM_WIKI_URL=http://127.0.0.1:19828
export LLM_WIKI_PROJECT=replace-with-project-id
python dwi.py rescan
python dwi.py search "主机监控"
```

重扫请求成功只代表请求已收到。编译和检索可能延迟，具体取决于项目过滤规则、监视设置与模型配置。检索若只返回编译页，查看来源引用，或从发布记录中取得原始 Markdown 的文件名。不要对编译后可能改写的 ID 直接取图。

## 4. 换一台电脑重组 Word

读者电脑仅需本工具、同一 Wiki 项目的 URL、ID 和授权，以及只读 MCP 入口。这里的回环地址可以是本机 SSH 隧道。若 MCP 返回 URL，还需受信的 `IMMICH_URL` 和只读 `IMMICH_API_KEY`。推荐配置 `DOWNLOAD_MODE=base64`，让读者无需持有图库密钥。

```bash
export IMMICH_MCP_URL=http://127.0.0.1:5050/mcp
export MCP_MODE=static
python dwi.py search "主机监控"
# 将实际返回的源文件名去掉 .md，保留 dwi- 前缀
KEY='dwi-替换为实际64位摘要'
python dwi.py inspect "$KEY" --wiki --find "主机监控" --context 3
python dwi.py report "$KEY" sample-report.docx --wiki --blocks 1 2 3 4
```

`inspect` 会在当前终端显示正文。仅在私有环境使用。`--find` 在本地筛选命中块，`--context` 控制前后各显示多少块，范围 0 至 10。省略关键词会显示全文。筛选减少送给 Agent 的文字量，仍需读取整份源文件来校验摘要。

示例 1 至 4 分别是标题、段落、表格和一处图片引用。真实文件先核对块号，允许按传入顺序选取，不传 `--blocks` 则导出全文。用 `--title` 可加标题。输出文件须为新路径。报告是内容样章，成稿前按[核查表](evidence.md)复审。

只做离线演示时，使用预检产生的 KEY，去掉 `--wiki` 并追加 `--data ./work/preview`。切勿将离线编号与远程资源 ID 混用。

## 接口约定与故障定位

| 现象 | 处理 |
| --- | --- |
| Wiki 401/403 | 核实 API 开关、Bearer 令牌、固定项目 ID 和网关权限。先查 /api/v1/health 和 /api/v1/projects |
| 检索不到来源 | 检查 /api/v1/projects/{id}/search 的项目、过滤规则及重扫队列，使用原始来源路径核查 |
| 源文件校验失败 | 通过 /api/v1/projects/{id}/files/content 查看是否被截断或重写。只允许 CRLF 转换，不要手工修改索引 |
| 上传或下载出错 | 核对 immich_assets_upload、immich_assets_download_original、工具模式、权限及网关大小上限。上传使用 fileName 和 base64 fileContent，下载按 id |
| 上传中断 | 保留 catalog 并查图库。成功上传后本地状态写入前中断，可能留下未关联的远端资产。检查后重试，不自动删图 |
| 旧版与新版同时出现 | 选择对应版本及摘要，先确认引用方，再由管理员按保留策略归档。程序不自动清理已上传的图片 |
| 图片摘要不一致 | 暂停使用该图，核对原始 Word 媒体文件、图库账号、资产 ID 和原图下载模式 |

每次导入先在私有工作目录试跑。程序在首个错误处停止，保留已完成的文件。DOCX 内部结构复杂时需另行核对图文顺序。当前只按文件字节去重，不做视觉相似度匹配。
