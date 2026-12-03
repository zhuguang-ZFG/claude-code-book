# 03D：工具筛选与配置

前置：03A 工具契约、03B 工具范围、03C 发现与加载。本课对应第 3 章 §3.2 的工具过滤管线。

解压后使用 Python 3.12+，仅用标准库，无网络、密钥或第三方依赖：

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --test
```

每组库存独立从 5 本开始。写下 `selection.config`、预留的 `selection.trace`、`request.tools`、权限调用次数、执行次数、库存和下一步核对项，再看[答案](answers.md)。`--json` 输出全部对照，`--answers` 输出答案。十项测试应全部通过。

`read_only` 只选 stock；`service` 可选两项。`hidden` 明确移除整项；`reserve_enabled=False` 排除预留。记录全部适用原因，按名称排序。`max_quantity` 只在调用权限判断时使用，不影响提供的定义。改变配置后需重新筛选、准备请求；旧请求保持独立。

这是本地教学模型，自定字段不能直接用作 Claude Code 配置。调用由脚本指定，库存只在内存里。未实现真实模型、MCP 合并、延迟加载、缓存、生产鉴权或远程状态。原随书 `tool_visibility.py`、`tool_roundtrip.py` 保持原样，新增行为位于 `exercise.py`。glyph 描摹是动画效果，不表示标准汉字笔顺。

参见[讲稿](script.md)、[分镜](storyboard.json)、[来源与边界](source-notes.md)。
