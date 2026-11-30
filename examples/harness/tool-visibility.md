# 第 3 章实验：目录、请求与执行

先预测：程序登记了 `stock` 与 `reserve`，本次只提供 `reserve`，但权限策略拒绝调用，库存会减少吗？

在仓库根目录运行，Python 3.12 标准库即可：

```bash
python examples/harness/tool_visibility.py
python -m unittest discover -s tests -p test_tool_visibility.py -v
```

```text
hidden: registered=2 offered=1 executions=0 remaining=5 result=not_offered
ask: registered=2 offered=1 executions=0 remaining=5 result=permission_required
deny: registered=2 offered=1 executions=0 remaining=5 result=permission_denied
allow: registered=2 offered=1 executions=1 remaining=3 result=ok
unavailable: registered=2 offered=1 executions=1 remaining=5 result=tool_error
```

每行重新从 5 本库存开始。登记表始终有两个工具，每次请求只放一个工具的 schema：`hidden` 放 `stock`，其余放 `reserve`。脚本始终尝试调用 `reserve`。前四行预留 2 本，最后一行预留 6 本。

- **未提供**：即便权限策略是 `allow`，宿主仍拒绝本次请求没有提供的调用。隐藏 schema 本身不能阻止模型输出这个名称，所以执行入口另作检查。
- **等待或拒绝**：`ask` 没有交互确认器，返回待确认结果；`deny` 明确拒绝。两者均未进入执行函数。
- **获准执行**：`allow` 预留成功。最后一行也进入了执行函数，却因库存不足失败。`executions` 统计进入执行函数的次数，不是成功次数。

观察三个证据：`make_request()` 的 `tools` 快照、返回的 `tool_result` 和 `Inventory` 库存账本。只看工具数量，无法区分这五种情况。

这是原创的内存教学模型，调用由脚本指定，不访问真实模型、SDK、网络或文件系统。`not_offered` 是本实验定义的错误码；本实验不模拟 MCP 延迟发现、CLI 模式或真实审批规则优先级，不能据此认定某版 Claude Code 必然如此执行。

延伸：把 `hidden` 的工具列表改成 `("stock", "reserve")`，保持授权策略不变，比较执行次数；再只把 `deny` 改为 `allow`，核对库存和预留记录。
