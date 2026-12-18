# 建设、发布与管理

先读 [部署第 4 节](suite.md) 设置项目绝对路径、状态目录和受保护的凭据目录。以下 aw 代表该节的 shell 函数，Windows 使用 Invoke-WikiManager。全部命令针对选定项目。

1. 登记获准文件的相对路径、SHA-256、版本、归属与可见范围。按权限划分项目。已处理且内容相同的文件跳过，变更项单列。先导入小批，检查模型额度、活动队列和实际生成的来源页，再继续下一批。记录失败原因，重试前检查是否已生成，避免重复导入。
2. 按 [建设者手册](builder.md) 核对原文章节、表格和媒体。只有图集时先确定图片归属。授权补链前备份页面，记录当前摘要，用 aw link 的 --expect 防止并发覆盖。变更后重读并重新审核。
3. aw scan 检查待审页。在管理页用“核对图文”检查内容、版本和图片。确认发布授权后执行 `aw release "$KEY"`。用独立 reader 复查。撤回用 `aw withdraw "$KEY"`，复测旧版本不能取图。撤回不能收回已导出的材料。
4. 在有主机管理权限时用 aw issue reader 或 aw issue admin 加独立用户名签发，严格按部署手册重定向到私人凭据文件，禁止输出令牌。用 `aw revoke reader01` 撤销指定身份前核对用户名与影响。轮换时先验证新身份，后撤销旧身份。区分身份撤销与页面撤回。

## HTTP 管理接口

管理端使用获准的同源 HTTPS 地址与 admin Bearer 凭据，以下均相对服务根地址。管理操作不通过员工 MCP。

- GET /health 检查进程，不能证明读者权限正常。
- GET /api/docs 查看 docs、status、errors。GET /api/review/{key} 查看内容块。GET /api/image/{key}/{number} 核对配图。
- POST /api/release/{key} 发送 application/json，发布用 `{"live":true}`，撤回用 `{"live":false}`。变更后重查并实测员工可见性。原生 Markdown 模式从 LLM Wiki 导入，不调用 /api/upload。
- 出现版本冲突、损坏、权限异常立即停止该项写入并记录。
