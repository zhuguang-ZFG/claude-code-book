# 03K 的依据与实验设定

书稿第 3 章 §3.4 的内容标识为 `ch03.b-4e9dde41`。这里区分执行完成顺序、进度显示顺序和结果交付顺序，并用调用身份关联消息。上一段 `ch03.b-0d31e19e` 给出已完成与已交付两个阶段。[中文书稿](../../../../第一部分-基础篇/03-工具系统-Agent的双手.md)

Anthropic Python SDK v0.75.0 的结果块包含 `type: "tool_result"` 与 `tool_use_id`，可以携带内容和 `is_error`。并行工具的结果放入后续用户消息中的结果块。练习以这个消息结构交接，不连接模型。仓库的来源登记键为 `gh-messages-sdk`。[固定版本的结果类型](https://github.com/anthropics/anthropic-sdk-python/blob/2eb941512885bdea844cb46e3f93b60ffa51973b/src/anthropic/types/tool_result_block_param.py) · [固定版本的用户消息类型](https://github.com/anthropics/anthropic-sdk-python/blob/2eb941512885bdea844cb46e3f93b60ffa51973b/src/anthropic/types/message_param.py)

画面用十七、四十二简称示例字符串 `call_17`、`call_42`。两份配置来自临时目录。进度条目的字段、逻辑时钟、请求顺序交付、暂存缺失项和保留首次结果，都是本课为看清现象所设的规则。练习把界面进度留在本地日志里，只把已收齐的最终结果交回模型。

暖纸底上的纸条随旁白递送，图标和文字用「小电讲电路」署名笔绘制。动画参考字幕分区和连续笔迹的方法。旁白使用 Yunxi（−5%），轻电子配乐和提示音由本地程序合成。[白板动画参考版本](https://github.com/geeklee/srt-whiteboard-animation/tree/696a7243c0e6ffb6827676e539c2ca5ebae2bf6b)
