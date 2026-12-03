# 卷一·03A：模型说要用工具，程序就能照做吗？

前置：02A 的工具往返与 02E 的记录核对。目标：读懂工具名称、别名和输入约定，区分名称查找、结构检查、业务检查、权限与执行结果。只覆盖第 3 章 §3.1 的入门内容。

## 跟做

Python 3.10+，只用标准库，无网络、密钥或第三方依赖。解压后运行：

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --answers
python exercise.py --test
```

每次调用独立创建库存。先查事件、参数和结果，填写停点、执行次数、库存及下一步。`--test` 应通过十二项检查；也可运行 `python -m unittest test_exercise -v`。`--json` 查看完整证据；普通执行输出摘要。

## 本课约定

主名称 `reserve_books`，别名 `reserve`；`reserve_book` 未登记。名称冲突时整次注册失败。输入要求非空 `book_id`，整数值 `quantity` 在 1–3 之间，两个字段必填，拒绝额外字段。书目表仅登记 `circuits`。

声明与运行时检查共用同一份规则。校验器只实现本例使用的 object/string/integer 子集，不是完整 JSON Schema 实现，也不是 Zod 或真实产品运行。数值 `2.0` 符合整数值条件；`"2"`、`true`、`1.5` 不符合。校验后生成不可变、只含标量的 `Arguments`，权限与执行使用同一份值；对原始输入的后续修改不改变已验证参数。

顺序为名称查找 → 结构校验 → 书目检查 → 权限 → 执行 → 展示。权限是立即返回的布尔开关，没有审批等待。`executions` 数进入执行函数的次数；库存不足时执行一次，但预留失败。库存和预留记录仅在内存里，无模型推理、事务、并发、持久化或生产鉴权。

## 来源与制作

依据书稿 `第一部分-基础篇/03-工具系统-Agent的双手.md` §3.1；自编标准库实验用于演示这份课件的约定，不冒充闭源工具实现。JSON Schema 数值规则的官方说明见 `https://json-schema.org/understanding-json-schema/reference/numeric`。

14 幕，沿用“小电讲电路”署名笔、笔写重点、小灯泡、局部放大、轻电子配乐、预测停顿与独立练习。输出目录 `video/ch03/out/vol01-03a-v1/`；实际状态见 `video/series/production.md`。下一单元 03B 讲工具登记、请求提供与执行权限。
