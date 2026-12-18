# 验收范围

自动化记录见 [Windows、Linux、macOS 检查](https://github.com/Runaway520/Agent-wiki/actions/workflows/platform-check.yml)。逐项读取实际结果，不能仅凭工作流存在宣称通过。

测试覆盖安装包选择、校验、原生风格 Markdown 样例、文字表格检索、图片引用、页面变更、授权、撤回及导出。check_http.py 使用官方 Python MCP 客户端。try_wiki.py 使用本项目客户端。

这些测试不安装企业桌面、不登录客户网络、不调用真实模型。上线前还需核实桌面启动、真实摄取、模型费用与数据边界、开机自启、TLS、跨设备访问及备份恢复。按[建设手册](builder.md)和[员工手册](reader.md)执行。
