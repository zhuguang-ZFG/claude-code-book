# 第 2—4 章：一次工具调用怎样往返

这个实验把模型响应固定下来，让你只观察运行时的工作：接住调用、检查输入、判断权限、执行工具，再把结果交给下一次请求。实现见 [tool_roundtrip.py](tool_roundtrip.py)，不访问网络，不需要 API 密钥，只在内存中维护库存。

## 先预测，再运行

在仓库根目录运行，使用 Python 3.12 标准库：

```bash
python examples/harness/tool_roundtrip.py
python -m unittest discover -s tests -p test_tool_roundtrip.py -v
```

每个场景都重新创建库存，起始为 5 本。运行前先回答：权限被拒绝后，循环还能正常结束吗？请求预算只有一次，是否意味着工具从未执行？

预期输出：

```text
allow: status=end_turn requests=2 executions=1 reservations=1 result=ok
deny: status=end_turn requests=2 executions=0 reservations=0 result=permission_denied
ask: status=end_turn requests=2 executions=0 reservations=0 result=permission_required
invalid: status=end_turn requests=2 executions=0 reservations=0 result=invalid_input
limit: status=request_limit requests=1 executions=1 reservations=1 result=ok
```

| 场景 | 改了什么 | 观察到什么 | 可以推出什么 |
| --- | --- | --- | --- |
| allow | 允许预留 2 本 | 执行一次，库存剩 3 | 工具结果随第二次请求进入模型输入 |
| deny | 策略明确拒绝 | 执行和预留均为 0 | 正常结束的对话也可能没有完成业务 |
| ask | 策略要求确认 | 返回待授权错误 | 没有交互处理器时，本实验不会自动批准 |
| invalid | 数量改为 −1 | 校验失败，策略也不调用 | 格式与业务约束检查在授权之前 |
| limit | 模型请求预算改为 1 | 预留已发生，结果保留在历史中 | 停止循环不能撤销副作用，模型尚未看到该结果 |

`executions` 统计进入工具执行方法的次数，`reservations` 统计成功预留的记录数；库存不足时两者可能不同。`requests` 只统计模型请求，不是工具调用次数，也不是端到端成本。

## 跟踪第 2 章的消息交接

将下面代码存到仓库根目录的 `trace.py`，运行 `python trace.py`：

```python
from examples.harness.tool_roundtrip import (
    Inventory, ScriptedModel, reply, run, tool_call,
)

inventory = Inventory()
model = ScriptedModel([
    reply(tool_call("call-1", "reserve", sku="book", quantity=2)),
    reply({"type": "text", "text": "Done."}, stop_reason="end_turn"),
])
outcome = run(model, inventory, lambda name, args: "allow", max_requests=2)
second_request = model.requests[1]
call = second_request[-2]["content"][0]
result = second_request[-1]["content"][0]
print([message["role"] for message in second_request])
print(call["id"], result["tool_use_id"], result["is_error"])
print(inventory.available, outcome["status"])
```

预期依次得到 `['user', 'assistant', 'user']`、`call-1 call-1 False` 和 `{'book': 3} end_turn`。请求副本在 `ScriptedModel` 中保存，之后追加历史不会修改此前发出去的快照。

把请求预算改成 1 后，`model.requests[1]` 不再存在，但 `outcome['messages']` 里已经有结果，库存也已减少。应分别检查“结果产生”“结果存入历史”和“结果发送给模型”三个时点。

## 检查第 3 章的工具契约

`stock` 只接受 `sku`，`reserve` 只接受 `sku` 与正整数 `quantity`。多余字段、缺失字段、未知商品、布尔值和数字字符串都不会被默默转换。未知工具返回 `unknown_tool`，保留原调用 ID。

把第一条响应替换为下面三次调用，再看 `outcome['results']`：

```python
reply(
    tool_call("read-before", "stock", sku="book"),
    tool_call("reserve-1", "reserve", sku="book", quantity=2),
    tool_call("read-after", "stock", sku="book"),
)
```

当前执行器串行运行，三个结果依次是库存 5、预留 2 且剩余 3、库存 3。如果以后加入并发，后一项读取依赖前一次预留，不能仅凭两次读取都“只读”就同时启动。

再把两次预留放在同一个响应里，数量依次设为 2 和 4：第一项成功，第二项库存不足，两个调用各有一条结果。**这不是整批事务**，第二项失败不会撤销第一项。完整响应的协议检查会先于所有执行；但工具参数、权限与业务检查仍逐项进行。

## 检查第 4 章的权限边界

策略函数接收工具名和已校验参数的副本，返回 `allow`、`ask` 或 `deny`。未知返回值按拒绝处理。`ask` 在这个无交互实验中返回 `permission_required`，不实现等待、持久审批或人工回复。

可以逐项修改输入并观察：

- 数量为 −1：不进入策略函数，也不进入工具执行。
- 策略返回 `deny`：输入合法，但没有执行权限。
- 策略把自己收到的数量改为 5，再返回 `allow`：实际执行仍使用校验后的原数量 2。
- 同一响应里第二个调用的 `input` 是半截 JSON：整条响应先报 `ProtocolError`，第一个调用也不执行。

## 从这里继续

这个程序只支持完整的 `text`、`tool_use` 内容块，以及 `tool_use`、`end_turn` 两种停止原因。`max_tokens`、流式片段和未知块会报协议错误。一次运行中的调用 ID 不能重复；这个内存集合不是业务幂等键，重启后也不会保留。

真实 Messages API 还有其他内容块、停止原因和服务端工具处理方式。本实验没有验证真实模型的行为，没有实现流式传输、取消、并发、身份鉴别或崩溃恢复。模型调用或策略函数意外抛出异常时，错误会向上传播；此前已经发生的副作用不会自动回滚。

完成这三章后，继续运行 [第 15 章回执丢失实验](README.md#第-15-章回执丢失实验)，把“内存中已有结果”推进到“进程中断后如何恢复”。

协议字段依据 [Anthropic Python SDK v0.75.0](https://github.com/anthropics/anthropic-sdk-python/tree/2eb941512885bdea844cb46e3f93b60ffa51973b)：`message_param.py`、`tool_result_block_param.py`、`message_create_params.py`、`message.py` 与 `input_json_delta.py`。实现与练习为本书原创。
