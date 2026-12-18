# 02 · 建设者怎样把一份资料变成 Wiki 知识

维护人员负责定义范围、选择可信资料、审核和授权。具备相应权限的 Agent 可以执行导入和验证。下面用“主机监控”贯穿一次操作。安装步骤见[三端部署](suite.md)，首次试用只处理合成数据。

## 第一步　先在 LLM Wiki 创建或打开项目

打开 LLM Wiki。已有项目选择「打开项目」并核对根目录。没有项目时选择「创建新项目」，选模板、项目名和父目录。若部署 Agent 已通过 --new-project 创建了目录，直接打开该目录。项目用途写进 purpose.md，编写规则写进 schema.md。保留原有模板，按授权补充业务约束。

> 本项目记录产品操作与运维经验。回答时列明适用版本和来源。保留表格字段、单位和例外条件。涉及图片时保留有效的 Markdown 引用。没有图片依据时留下待确认项，不虚构文件名。

按权限划分项目。一个项目中的已发布页面对本服务所有获准员工可见。整理获准资料，登记来源、负责人、版本、可见范围和替代关系，参考[知识建设模板](knowledge.md)。

## 第二步　让原版真正摄取

1. 不在 LLM Wiki 中配置或更改大语言模型、服务商、模型接口、API Key 或令牌。不得索取、生成或写入这些凭据。先检查是否已有获准的摄取能力。没有时跳过原版导入，使用合成 Markdown 验证图文服务并单列未验证项。
2. 在隔离目录生成一个合成 Word。Linux 与 Mac 在仓库执行下方命令，Windows 将解释器换成 .server\Scripts\python.exe。使用尚不存在的临时目录。

~~~bash
.server/bin/python -c "from pathlib import Path; import tempfile; from demo import fixture; p=Path(tempfile.mkdtemp())/'monitor.docx'; fixture(p); print(p)"
~~~

3. 在原版「资料源」选择导入文档，选取刚生成的 monitor.docx。正式使用时可导入经批准的 DOCX、PDF 或 Markdown。先跑单份，确认能摄取再批量导入。不同格式的提取结果依赖原版解析器。
4. 打开「活动」面板，观察队列、模型处理和错误。也可以在原版设置里启用源文件夹监听和自动摄取，限定范围后把文件放进 raw/sources/。二选一。仅复制文件、重扫或看到文件名都不能证明模型已经完成摄取。
5. 打开来源页 wiki/sources/ 下对应的 Markdown。检查正文能回答“示例主机采样多少次”，核对是否为 12 次。查看概念页、索引和来源是否建立关联，检查「审核」中有无冲突。页面只有标题或图片时可能是原版补建的占位页，要检查模型日志。摘要可能省略表格或改写数字，未经核对不得依据摘要对外承诺。
6. 打开对应的 wiki/media/ 子目录，再查看来源页的 Markdown 源码。没有图时先查文件是否为嵌入图、原版是否提取成功，以及原始文件是否可读。不要让 Agent-Wiki 再解析同一批 Word 并把第二份正文回灌 raw/sources。

## 第三步　在 Markdown 中定位配图

以下为便于说明的例子，原版实际文件名由摄取结果决定。

~~~text
项目/
  purpose.md
  schema.md
  raw/sources/monitor.docx
  wiki/sources/monitor.md
  wiki/media/monitor/chart.png
~~~

来源页中与章节明确对应的图片可以这样引用。

~~~markdown
# 主机监控

本组为合成演示数据，共十二次采样。

|对象|采样次数|
|---|---|
|示例主机|12|

![主机监控采样分布](../media/monitor/chart.png)
~~~

Agent-Wiki 读取原版页面，按 Markdown 标题、图注、文件路径与行号定位。支持常用的行内图片语法、相对路径和原版 media/ 开头的路径。原版还可能把图片集中放在 Embedded Images → Document 下，这时 MCP 返回 gallery=true，只能确认图片来自该文档。要证明它属于某一章节，先和原件核对，确认后在相应段落补一条引用。原版的自动图集标记内不要手改，重新摄取时该区段可能被覆盖。

**补链是单独的编辑动作。** 在原版编辑器插入 Markdown 并保存，或由获准的建设 Agent 在无并发编辑、已有备份时执行下列命令。示例在第 3 行之后插入，执行前先核对实际行号及 PNG 文件。用[部署第 4 节](suite.md)定义的 aw，Windows 对应 Invoke-WikiManager。

~~~bash
HASH=$(.server/bin/python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$PROJECT/wiki/sources/monitor.md")
aw link wiki/sources/monitor.md wiki/media/monitor/chart.png --after 3 --alt "主机监控采样分布" --expect "$HASH"
~~~

命令校验 Markdown 版本，只写相对链接。已存在同一引用、版本不符或图片路径非法就停止。例子已经有引用时无需再执行。Markdown 不支持的语法、网络图片、外链图库和无法核实的图件要单列缺口。索引支持 PNG、JPEG、GIF 和 WebP，单页及单图各至多 16 MiB。MCP 校验的是 Wiki 磁盘文件。原版若转码或裁剪，不能声称与 Word 包内部的图像逐字节相同。

## 第四步　按页面版本发布

在原有审核入口登录管理令牌，刷新列表，选择具体的 Markdown，点击「核对图文」查看块号、图注和原图，核对后点「发布」。同样可以用 CLI。

~~~bash
aw scan
aw release "$KEY"
~~~

KEY 取自 scan 返回的目标页面 key。只发布经确认的页面。抽查一般概念页、来源页是否各自获准。页面、图注或引用图字节变化后需要重新扫描和授权。原页面删除或校验不通过时停止调用。撤回用 aw withdraw "$KEY"。撤回不删除项目资料或已下载文件，旧的原版 API、stdio 和目录权限必须单独控制。禁止批量批准未经核对的页面。

## 第五步　让员工验证

按[员工指南](reader.md)在真实只读客户端搜索“主机监控”，核对 Markdown 路径、段落、表格、图片和导出 Word。修改隔离样例的一张图，验证旧 key 无法继续取图。新版本审核完再发。例行维护包括核对到期版本、修复缺图、处理冲突、复核原版审核队列与 Lint 结果。

依据见[原版快速开始](https://github.com/nashsu/llm_wiki/blob/v0.6.13/README_CN.md#快速开始)、[监听与自动摄取](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/lib/project-file-sync.ts#L337-L388)、[原版提取图片](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/lib/ingest.ts#L910-L944)、[来源页图集](https://github.com/nashsu/llm_wiki/blob/v0.6.13/src/lib/ingest.ts#L3501-L3582)、[本项目的索引和授权](https://github.com/Runaway520/Agent-wiki/blob/main/wiki_pages.py)。
