# 部署 Agent-Wiki MCP

> 网页上传、审核、个人令牌、HTTPS MCP 与可选视觉检索请先看 [团队整合版](suite.md)。下文涉及命令行和 SSH 的操作独立于网页审核权限。

## 服务器

已有 LLM Wiki 项目时，仅需 Python 3.10+ 和可访问项目文件的服务账号。运行 MCP 只需 agent_wiki.py 和 Python 标准库，不要求额外图库、数据库、GPU 或入站 HTTP 端口。维护端和 Word 导出端另需 python-docx。无需改动上游 LLM Wiki 源码。

以下均为示例路径。从仓库根目录执行，先由管理员准备 /opt/agent-wiki 和真实项目 /srv/wiki/team。代码由管理员管理，不能让读者修改。

```bash
install -m 0755 agent_wiki.py /opt/agent-wiki/agent_wiki.py
python3 /opt/agent-wiki/agent_wiki.py --project /srv/wiki/team verify
```

verify 需要至少一个已发布的 aw- 索引。首次使用先完成[维护端入库](field-guide.md)。不要在空目录上伪造正式项目。

## 远程连接

MCP 进程由调用端按需启动，使用标准输入输出。SSH 只负责加密传输，不需要 systemd 或公网端口。脚本不做账号认证。部署示例按每个用户或访问组使用受限密钥，管理员配置账号和项目范围。

1. 为读者提供独立的非管理员 OS 账号。目录仅给遍历和必要读取权限，raw/sources 需能列目录，.agent-wiki 和 wiki/media/agent-wiki 下需可读。使用默认 ACL 或发布后按组授予只读权限，并实测拒绝写入。
2. 使用专用 SSH 密钥，核验主机指纹。建议管理员固定命令，限制终端、转发和自定义命令。例如在读者账号 authorized_keys 对应公钥前设置下列选项，替换成实际的绝对路径和公钥。不要上传私钥。

```text
restrict,command="/usr/bin/python3 -I -B /opt/agent-wiki/agent_wiki.py --project /srv/wiki/team serve" ssh-ed25519 REPLACE_WITH_PUBLIC_KEY
```

3. 在客户端配置 SSH 别名 wiki-reader，使用已授权的密钥。确认登录脚本不向标准输出打印提示。测试 `ssh -T -o BatchMode=yes wiki-reader` 时服务会等候 MCP 请求，用实际客户端完成验证。
4. 一个服务进程固定一个项目，工具只读，无法区分同一进程里的不同用户。不能用管理员账号代替访问控制。多团队应分别限制可读项目，另行记录访问和撤权。

本机验证可以直接运行 `python3 agent_wiki.py --project /srv/wiki/team serve`。远程接入方式见[配置示例](../client/config.example.toml)。
