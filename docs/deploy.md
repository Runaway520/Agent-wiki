# Linux 部署与团队使用

**[实操指南：安装、SSH 配置、入库、检索和验收](field-guide.md)**。已有服务可从第 2 步接入。普通搜索没有返回原始索引时，用 `dwi.py catalog 关键词` 查找索引键和块号。

已有 LLM Wiki、Immich 和 ImmichMCP 时，直接阅读[接入手册](operations.md)。本页给新建试点环境的管理员使用。三个上游项目分别安装，本仓库提供连接工具与可选配置，不打包任何第三方服务镜像或账号。

## 准备

先检查 `python3 --version`、`docker version`、`docker compose version`、磁盘空间、可用内存和端口。Python 导入和取图不依赖 GPU。图库服务器按 [Immich 的要求](https://docs.immich.app/install/requirements/) 配置。资源有限时用少量合成图验证，观察后台任务耗时。

- [Docker Engine 安装](https://docs.docker.com/engine/install/) 及 [Compose 合并规则](https://docs.docker.com/reference/compose-file/merge/)。示例使用支持 !override 的 Compose 2.24.4 或更新版本。使用更新的 Docker Engine 并核查主机防火墙。
- [Immich 官方 Compose 安装](https://docs.immich.app/install/docker-compose/) 与 [ImmichMCP](https://github.com/barryw/ImmichMCP)。按上游说明配对主版本。镜像升级前复验上传和原图下载格式。
- [LLM Wiki](https://github.com/nashsu/llm_wiki) 按上游发行版安装，在受控电脑上创建测试项目、开启 API 鉴权。可以运行在单独的桌面电脑并用安全隧道访问，本仓库没有将桌面应用改造成无界面服务器。

## 使用提供的 Compose 示例

仅在全新的专用主机目录使用。已有同名容器、同名 presales 项目、同名目录或端口占用时不要执行。将 server 复制到独立私有目录，避免把运行数据留在源码库中。以下命令均在复制出的目录执行。

```bash
chmod 700 .
umask 077
python3 setup.py init
# 检查下载的 upstream.yml、.env 中的版本和独立存储位置
python3 setup.py photos
docker compose -p presales -f upstream.yml -f local.yml ps
```

init 从 GitHub 的正式版本下载配置，设置随机数据库口令并记录版本。photos 在启动前检查解析后的端口。禁止单独启动 upstream.yml。使用受信的主机终端或 SSH 回环转发，从管理电脑访问 `http://127.0.0.1:2283`。及时完成[首次设置](https://docs.immich.app/install/post-install/)，创建专用普通图库账号。管理员账号不用于日常导入。

### 只读服务

为专用图库账号生成只能查看、读取和下载所需图片的 API 密钥，权限按安装版本验证。不要授予删除、分享或管理员权限。bridge 会拉取镜像、记录摘要并在终端隐藏输入密钥。先核对镜像来源和版本，确认兼容再 start。

```bash
python3 setup.py bridge
python3 setup.py start
curl -fsS http://127.0.0.1:5050/health
curl -fsS http://127.0.0.1:5050/health/ready
```

只读端采用静态工具模式、内联原图返回。即使工具列表包含写操作，上游 API 密钥仍须拒绝写入。只在可控主机运行，回环接口对同机进程可见。客户端的 enabled_tools 仅用于减少展示，不提供权限隔离。

### 上传服务

使用**同一图库账号的另一把密钥**，单独授予图片上传需要的最小权限。使用受信的秘密管理工具在私有目录创建文件 `import.env`，其中只有一行 `IMMICH_API_KEY=实际上传密钥`。只允许管理员读取。不要通过聊天或命令参数传递密钥。

```bash
chmod 600 import.env
docker compose -p presales -f upstream.yml -f local.yml -f mcp.yml -f import.yml up -d image-import
curl -fsS http://127.0.0.1:5051/health/ready
```

上传端只绑定 127.0.0.1:5051。导入作业在该机执行或通过受控隧道运行。导入完成可以停掉写入端。

```bash
docker compose -p presales -f upstream.yml -f local.yml -f mcp.yml -f import.yml stop image-import
```

## 多位读者

小范围验证使用 SSH 本地转发，例如在读者电脑执行 `ssh -N -L 5050:127.0.0.1:5050 user@photos.example.org`。只授予获准的目标端口。Wiki 单独配置认证和受控访问。只有共享同一阅读权限的成员才能使用同一后端账号。不要给普通读者管理主机的通用 Shell 权限。

需要 HTTPS 入口时，运维可在受限内网审核并改用 [Nginx 示例](../server/mcp.nginx.conf)。替换域名、证书路径并核对现有 http 配置。它只转发只读端，拒绝没有令牌、带查询串或带 Origin 的请求，适用于桌面客户端。先创建权限为 700 的 /etc/nginx/image-wiki-users 目录，再由管理员运行 `python3 setup.py issue reader01`。每人重复一次，私下分发对应 .token 文件。检查 `nginx -t` 后按运维流程加载。不在公开环境输出完整代理或 Compose 配置。

将 [client/config.example.toml](../client/config.example.toml) 的地址替换为实际 HTTPS 地址，按 [Codex MCP 文档](https://developers.openai.com/codex/mcp/) 合并至已有配置，保留其他 MCP。将每位读者的 IMAGE_WIKI_TOKEN 注入其客户端进程。撤权时移除相应 .map 配置，重载代理并验证旧令牌失效。所有成员共享同一上游图库的读取范围，分客户隔离需分别部署账号、存储和入口。

## 交付验收

- 不带令牌不能访问网关。内网无法直连两个 MCP 回环端口，读者没有上传凭据。
- 两位读者独立读取测试图。停用其中一人后，另一人仍可读取。对不同权限域的资料做隔离验证。
- 按[操作手册](operations.md)导入同一示例两次，再在没有导入缓存的电脑上导出样章，核对图、表和来源。用错误的原图验证程序拒绝生成文档。
- 定期备份图库原件、数据库、Wiki 项目和导入记录，验证恢复。参阅 [Immich 备份文档](https://docs.immich.app/administration/backup-and-restore/)。停止试点时先关闭用户入口与写入端，保留存储，避免删除卷。
