# Harness 随书实验

三个实验都使用 Python 3.12 标准库，按书中章节递进：

| 章节 | 实验 | 验收重点 |
| --- | --- | --- |
| 第 2—4 章 | [工具调用往返](tool-roundtrip.md) | 调用 ID 与结果对应；非法或未授权输入不执行；预算耗尽后保留已有副作用 |
| 第 3 章 | [目录、请求与执行](tool-visibility.md) | 登记不等于送达；可见不等于获准；获准不等于执行成功 |
| 第 15 章 | [回执丢失](recovery.py) | 接收方已提交、调用方不知结果时，重试如何避免重复预留 |

## 第 15 章：回执丢失实验

在仓库根目录运行，Python 3.12 标准库即可：

```bash
python examples/harness/recovery.py
python -m unittest discover -s tests -p test_harness_recovery.py -v
```

程序在临时目录创建四个 SQLite 文件，退出时清理。每组实验各有一份调用方检查点和一份接收方库存预留记录；两者不共享事务。不调用模型，不访问网络，不修改实际库存。

先预测：预留 3 件商品已经提交，调用方尚未保存回执就中断，重新执行后会预留几件？

```text
naive after loss: {'status': 'unknown', 'attempts': 1, 'reservations': 1, 'units': 3}
naive after retry: {'status': 'succeeded', 'attempts': 2, 'reservations': 2, 'units': 6}
idempotent after loss: {'status': 'unknown', 'attempts': 1, 'reservations': 1, 'units': 3}
idempotent after retry: {'status': 'succeeded', 'attempts': 2, 'reservations': 1, 'units': 3}
```

`unknown` 代表调用方不知道结果。接收方已经写入的记录仍然存在。`reserve()` 把幂等键、参数和预留记录放进同一事务；相同键和参数返回原回执，相同键配不同参数则报错。`execute()` 先保存业务操作标识，再尝试执行，重试沿用该标识。

这是原创的单调用方故障模型。故障通过提交后的异常注入；回归测试另用新 Python 进程恢复，验证状态没有依赖进程内变量。它没有模拟网络、操作系统断电、多个调用方争抢任务、幂等键过期或库存不足。真实服务需要另行规定键的作用域、保留期、参数规范化、并发与事务边界；无幂等接口时应查询业务结果或进入人工核对流程。

延伸：把重试键改为新值，观察同一业务动作为什么会再执行；再用同一键把数量从 3 改为 4，观察参数绑定检查。
