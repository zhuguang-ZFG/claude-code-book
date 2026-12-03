# 03C 资料边界

本集以仓库第 3 章 §3.2 和随书 `examples/harness/tool_visibility.py`、`tool_roundtrip.py` 为内容基础。制作清单记录这些文件的 SHA-256，以定位实际使用的版本。

官方参考入口（本次在线读取受限，概念依据以仓库内章节及其 2026-11-30 核对记录为准）：

- Claude Code MCP 文档：`https://code.claude.com/docs/en/mcp#configure-tool-search`
- Claude API Tool Search：`https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool`

本集只采用“按需发现并加载工具定义”的概念；不讲具体默认阈值、模型支持名单或计费节省比例。产品是否启用、如何传递引用和展开定义，需要按版本、配置与实际请求核对。

新增实验把搜索摘要、复制定义、生成请求和执行分开，便于观察。它不是上述 API 的协议复刻，也没有联网发送工具搜索请求。其字节计数不能用于证明 token 或延迟节省。
