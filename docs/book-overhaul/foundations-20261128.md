# 2026-11-28：基础篇工具往返与权限边界

本轮继续修订主册第 2—4 章，沿用上一轮“先预测、再追踪、运行核对”的学习路线。三个章节共用一个原创库存实验，分别观察消息、工具契约与授权；第 15 章再接入持久化与回执丢失。其余分册未作逐段重写。

## 依据与读取范围

书籍参考沿用[上一轮记录](learning-and-recovery-20261128.md)：Z-Library 中 *The Programmer's Brain* 与 *AI Engineering* 的书目及简介用于学习路线设计，没有下载或通读全文，没有引用未读取的页码、实验或结论。

本轮实际读取 Anthropic Python SDK `v0.75.0`，固定提交为 `2eb941512885bdea844cb46e3f93b60ffa51973b`。通过公开 HTTPS 核对标签和以下文件：

| 固定提交下的文件 | 核对内容 |
| --- | --- |
| `src/anthropic/types/message_param.py` | 输入消息的 `user`、`assistant` 角色 |
| `src/anthropic/types/message_create_params.py` | 顶层 `system` 参数；消息中不存在 `system` 角色 |
| `src/anthropic/types/tool_result_block_param.py` | `tool_use_id`、结果内容与 `is_error` |
| `src/anthropic/types/message.py` | `end_turn`、`max_tokens` 等停止原因 |
| `src/anthropic/types/input_json_delta.py`、`helpers.md` | 流式 JSON 片段与不完整快照 |
| `LICENSE` | MIT 许可 |

[源码入口](https://github.com/anthropics/anthropic-sdk-python/tree/2eb941512885bdea844cb46e3f93b60ffa51973b)登记为 `gh-messages-sdk`，由第 2、3 章导读引用。Context7 用于查找文档，字段结论以上述固定源码为准。SDK 类型只证明协议形状，不证明 Claude Code 内部实现；没有复制第三方图稿和实现代码。

## 内容与图表

- 第 2 章补充两次模型请求的消息表与 JSON 示例，区分结果产生、进入历史和进入下次请求。修正角色、取消、背压、对象快照、任务完成与循环结束的混淆。
- 第 3 章用相同并发条件的五工具时间表，分别比较首个结果和整批完成时间。补充参数完整性、缓存失效、字符串编辑的非幂等边界、并发属性与业务依赖、结果废弃与副作用回滚的区别。
- 第 4 章将权限总图改为明确的教学职责图，区分无效输入、明确拒绝与未决授权；将规则来源图改为来源分类，不把来源列表误写成覆盖顺序。澄清 `readonly`、`ResolveOnce` 的作用域，缩小示例授权范围，说明命令匹配不能代替路径隔离。
- 删除无依据的速度提升、固定响应时长、权限信任等级排名和过度类比。保留原章节层级及稳定证据标记；导读与原理注同步到修订后的边界。

## 实验与限制

实现见 [tool_roundtrip.py](../../examples/harness/tool_roundtrip.py)，使用说明见[工具调用往返](../../examples/harness/tool-roundtrip.md)。固定模型响应、内存库存与策略函数可分别替换，默认展示 allow、deny、ask、invalid、limit 五种结果。

14 项回归覆盖 ID 对应、拒绝与未授权不执行、无效参数不进入策略、完整响应预检、截断响应拒绝、预算耗尽后保留副作用、部分工具失败、参数副本、重复 ID 和请求快照。整个实验不调用真实模型，不实现流式、取消、并发、身份系统或持久恢复；响应级协议预检也不等于整批工具事务。

## 验证记录

检查与版面验收完成后在此补记实际结果。整书输出使用 `.scratch/foundations-20261128/`，不手工修改 `dist/` 或 `.cache/`。当前检出没有 `en/`，本轮按现有中文真源与构建入口处理。
