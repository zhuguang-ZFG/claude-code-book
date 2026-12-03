# 03J 的依据与实验设定

书稿《工具系统——Agent 的双手》§3.4「StreamingToolExecutor 流式执行」，内容标识 `ch03.b-0d31e19e`。书中给出调用就绪条件、五调用算例以及执行完成与交付的区别。[书稿](../../../../第一部分-基础篇/03-工具系统-Agent的双手.md)

SDK 的 `input_json_delta.partial_json` 携带一段字符串。课程将同一工具调用的碎片拼接起来，在调用块结束后解析并校验。练习 A 只追踪一个调用块，界面里「读取」对应内存中的网关配置。许可和腾出空位的时刻是为教学设定的。[固定版本的增量类型](https://github.com/anthropics/anthropic-sdk-python/blob/2eb941512885bdea844cb46e3f93b60ffa51973b/src/anthropic/types/input_json_delta.py)

案例 B 完整沿用书中假设。两种启动策略采用同一组就绪时间、工具耗时和空位数。C 只改空位，D 只延长第一份工作，并另外演示按请求顺序交付。所有秒数出自离线逻辑时钟，片中的结果对应随课程序输出。

画面参考字幕分区和持续落笔的做法。项目自己的渲染器绘制时间轴、署名笔和手写字。旁白使用 Yunxi 合成语音，语速 −5%。轻电子配乐和提示音在本地合成。[白板动画参考版本](https://github.com/geeklee/srt-whiteboard-animation/tree/696a7243c0e6ffb6827676e539c2ca5ebae2bf6b)
