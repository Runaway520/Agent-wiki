# 使用人员接入

> 网页上传、审核、个人令牌、HTTPS MCP 与可选视觉检索请先看 [团队整合版](suite.md)。下文涉及命令行和 SSH 的操作独立于网页审核权限。

向维护人员领取只读项目范围、已核验的 SSH 别名和测试关键词。请勿在提示词中粘贴密码或 API 令牌。

## Codex

将[示例配置](../client/config.example.toml)的对应段合并到自己的 MCP 设置。示例假定管理员已为 wiki-reader 设置[受限固定命令](deploy.md)。本机可直接指定 Python 和脚本的绝对路径。重新载入后确认出现以下五个工具。

| 工具 | 用途 |
| --- | --- |
| search_knowledge | 按字面关键词找标题、段落和表格。query 必填，可指定 key 和 offset |
| search_images | 用章节及同节前后各两个块内的正文找候选图，不识别图中像素 |
| get_context | 给定 key、number，查看相邻块。radius 默认 2，最大 10 |
| get_materials | 按同一个 key 和升序 numbers 返回至多 64 个块，含图片引用 |
| get_image | 用 key 和图片块号 number 取回校验过的 MCP image 内容 |

搜索每页最多 20 项。nextOffset 非空时可继续查询。位置、版本和图文关系请用 get_context 核对。只按图片说明无法确认授权。

> $enterprise-wiki 搜索“主机监控”，先核对文档版本和图片上下文，选择同一版正文、表格和一张原图。列出来源和缺项，不上传资料。

## 生成 Word

导出端按[安装步骤](field-guide.md)准备虚拟环境。先用本地演示的 project 目录验证。下面的 PROJECT 请换成实际目录。终端命令的双横线后是服务启动命令。

```bash
source .venv/bin/activate
PROJECT=/path/to/demo/run-xxxx/project
python aw_client.py --search 主机监控 --images -- python agent_wiki.py --project "$PROJECT" serve
read -r KEY
python aw_client.py --key "$KEY" --number 4 -- python agent_wiki.py --project "$PROJECT" serve
python aw_client.py --key "$KEY" --out ./work/result-01 --blocks 1 2 3 4 -- python agent_wiki.py --project "$PROJECT" serve
```

read 等待输入上一步得到的完整 aw- 键。上面的块号只对应合成样例。真实远程项目请先检索，再用命中的 KEY 和块号替换。输出路径必须尚不存在。

```bash
python aw_client.py --search 主机监控 -- ssh -T -o BatchMode=yes wiki-reader
python aw_client.py --search 主机监控 --images -- ssh -T -o BatchMode=yes wiki-reader
python aw_client.py --key "$KEY" --number "$N" -- ssh -T -o BatchMode=yes wiki-reader
python aw_client.py --key "$KEY" --out ./work/result-02 --blocks 1 2 3 4 -- ssh -T -o BatchMode=yes wiki-reader
```

请将 N 设为需要核对的块号，正式导出前替换末行的示例数字。Word 是按所选块编排的样章，不会自动生成产品承诺。图片可能超过某些客户端的单条消息限制，批量取图优先使用 aw_client.py。
