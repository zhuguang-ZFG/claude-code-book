# 卷一·03B：工具明明登记了，为什么还是不能用？

前置：03A 的工具契约与 02E 的记录核对。本课覆盖第 3 章 §3.2 的“登记、送达、执行”及随书离线实验。目标：对应具体请求核对工具范围，区分未提供、等待确认、权限拒绝和执行失败。

## 跟做

Python 3.12+，仅用标准库。解压练习包，在该目录运行：

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --answers
python exercise.py --test
```

先写本轮工具名称、停点、执行次数和剩余库存，再对答案。`--test` 运行八项检查；`--json` 显示六组完整对照。每组重新从五本库存开始。

## 实验边界

目录登记 `stock` 与 `reserve`。前五组每轮只提供一个工具；第六组同时提供两个。调用由脚本指定，没有真实模型推理。`not_offered` 是随书实验的宿主检查；隐藏定义本身不能保证模型不生成该名称。

`ask` 返回 `permission_required`，没有交互审批、等待或恢复；`executions` 统计进入执行函数次数。六本的请求会进入执行后失败，库存与预留账本不变。请求定义使用深拷贝，库存只在内存里；本课没有实现 MCP 延迟发现、事务或真实产品的权限优先级。

## 来源与制作

`tool_visibility.py`、`tool_roundtrip.py` 是仓库 `examples/harness/` 同名文件的原样副本。`exercise.py` 记录请求、权限调用、结果和账本，不改原书的执行路径。依据书稿 `第一部分-基础篇/03-工具系统-Agent的双手.md` §3.2；延迟发现只作下一单元预告。

14 幕，沿用现有 Yunxi 配音、署名笔、正文笔绘、手写重点和本地轻电子配乐；增加工具卡片流动、停止位置和库存变化。制作目录 `video/ch03/out/vol01-03b-v1/`，交付状态以 `video/series/production.md` 为准。
