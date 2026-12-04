# 小电讲电路 · Agent 从入门到精通大合集

本合集覆盖 `yuyu-book/manifest-collected.json` 登记的全部十二卷。每卷是完整课程，所有正文章与小节都进入覆盖清单；附录作为查询课件登记。卷号保留书稿顺序，学习路线可以跨卷。现有视频属于制作素材，不能凭已有 MP4 宣称某卷已经讲完。

抖音投稿使用[官方 CLI 发布流程](douyin-publishing.md)：先选片、预览和扫码核对账号，再按确认的文案、封面与可见范围投稿。当前仅接入工具与流程，尚未向抖音上传或发布。

## 教学顺序

每卷先说明能解决什么问题、需要会什么，再按“入门认识 → 核心机制 → 跟做实践 → 排错与独立设计”递进。第一遍先见到具体对象和动作，再解释术语，最后查代码与失败边界。某个概念依赖前面知识时，片头指出具体前置单元；不得要求新手先学完整套课程才能跟做。

完整学习路线：卷一基础与卷二模型常识 → 卷十任务表达 → 卷十一小项目 → 卷一工程实践 → 各工具卷的入门与机制 → 扩展、恢复和跨卷比较。工具卷内部仍从入门讲起，通用概念用短回顾和前置链接衔接，不重复长篇背诵。

“精通”用作品检验：能够独立实现、解释失败、恢复状态，并在固定题目与预算下比较方案。每卷结课都有项目、故障条件与验收记录，不以看完视频代替掌握。

## 每卷精讲任务

| 卷 | 入门起点 | 逐步深入 | 结课作品与检查 |
| --- | --- | --- | --- |
| 一 · 御舆 | 跟一次读文件，分清模型、工具和结果 | 事件、历史、权限、上下文、恢复、编排 | 小型 Harness；拒绝非法输入，恢复回执丢失，核对副作用次数 |
| 二 · 大模型 | 先数 token，再看向量怎样表示文本 | 注意力、生成、训练、推理、检索、评测、多模态 | 固定材料的检索与评测实验；比较错误、预算和失败案例 |
| 三 · Omp | 确认程序、目录与配置，完成首次任务 | 会话、工具、模型路由、上下文、扩展和实战 | 仓库修复交付包；复现报错、验证修复、记录成本与边界 |
| 四 · Pi | 走完一次交互，保存并恢复会话 | 核心循环、会话树、扩展、包、SDK/RPC | 一个可加载扩展；验证工具注册、恢复父子关系和加载失败 |
| 五 · OpenCode | 找到客户端、服务和项目身份 | 配置来源、工具权限、插件与任务链 | 可追踪的项目任务；记录实际配置来源与拒绝执行的证据 |
| 六 · DeepSeek Harness | 从插件启动与依赖等待开始 | 生命周期、工具、事件、持久化和恢复 | 插件实验；注入依赖失败和半行日志，验证清理与恢复 |
| 七 · Hermes | 看清一次会话与记忆保存在哪里 | 资料库、技能、持续任务、调度与恢复 | 持续任务练习；核对原记录、暂停状态与恢复后的结果 |
| 八 · Codex CLI | 完成可离线验证的小修复 | 规则、审批、沙箱、Hook、MCP、工程交付 | 有测试与执行记录的修复；区分启动失败、拒绝与业务错误 |
| 九 · Kimi Code | 跟库存审查案例走完输入与结果 | Skill、Agent、Hook、MCP、ACP、会话分叉 | 审查助手；恢复原会话，检验配置冲突和分叉记录 |
| 十 · 提示词工程 | 把模糊要求变成可检查的交付 | 材料、示例、约束、工具协作、评估与迭代 | 青禾工作坊任务包；用反例与固定样例比较两版提示词 |
| 十一 · Vibe Coding | 用旧书市集样例固定输入输出 | 原型、数据、迭代、报错、回退与交接 | 可运行的小应用；测试边界输入，演示回退并完成交接 |
| 十二 · T3 Code | 区分客户端、服务器和 agent 的职责 | 线程、权限、工作树、远程鉴权、事件与检查点 | 命令与事件追踪报告；区分接收确认、执行结束和持久化 |

卷内覆盖依据实际 manifest、章节与小节，见 `coverage.json` 和 `volumes/`。这份清单登记备课范围；`planned` 表示待写稿，不能当成已录制。源码说明、示意动画、组件实验、真实产品运行分别标注，只有实际运行并保存证据的部分才能叫“实测”。

## 一集怎样精讲

每集围绕一个可回答的问题，建议 8–15 分钟；复杂主题可以连续拆集，拆分不删掉边界与失败情况。导入用一个具体问题；演示前请观众预测；用动画解释原因；跟做一个可检查的小步骤；换条件制造一次失败；最后留练习并连接下一集。时长只是剪辑参考，不靠加速旁白或删去重要条件凑数。

交付包必须有：学习目标、前置知识、讲稿、逐句分镜、素材来源、字幕、练习与答案要点、复核记录、封面与合集顺序。片头标卷和集，片尾明确下一集承接的问题。短片用于导览，正式精讲课保留完整推理与练习。

画面遵循“一句话的关键动作能看见”：界面操作与结果对照、文件和消息的运动、代码与执行位置联动、测试失败与恢复对比。保留“小电讲电路”笔身署名、手写重点与小灯泡；关键图形画完以后继续演示变化。画面每次切换都服务当前解释，字幕保持稳定。

讲解与分镜参考见 [科普创作者方法记录](creator-methods.md)：记录 B 站与 YouTube 公开材料、实际核查范围，以及如何转成预测、演示、解释、反例与练习。

## 现有第 2 章素材的重新分课

现有 18 分 43 秒 v5 覆盖多个难度层次，作为原始素材保留。以下是新合集的课程拆分：02A–02E 已分别重写、配音并渲染，通过各自技术检查；02E 另交付特效配乐增强版及 90 秒样片。02B 用户已报告试听，02A、02C、02D、02E 仍待试听。

| 单元 | 主要问题 | 与原素材的关系 | 补充内容 |
| --- | --- | --- | --- |
| 卷一·02A 入门 | 模型如何请工具读文件，结果怎样回来 | 新稿、新配音，共 14 幕 | 角色介绍、库存预测、允许与拒绝对照、独立练习与答案 |
| 卷一·02B 机制 | 进度为什么能一条条出现，停止怎样传下去 | 新稿、新配音，共 14 幕 | 真实生成器实验、独立缓冲区、关闭与取消的三组对照 |
| 卷一·02C 运行边界 | 材料太长、回答截断时怎么办 | 新稿、新配音，共 14 幕 | 输入拒绝、手写摘要、带历史继续、参数拒绝与重复副作用 |
| 卷一·02D 工程测试 | 不依赖真实模型怎样验证继续和停止 | 新稿、新配音，共 14 幕 | 漏发结果的故障对照、七项真实测试、参数注入、状态隔离与独立练习 |
| 卷一·02E 跟做复盘 | 怎样定位一次任务卡住在哪里 | 新稿、新配音，共 14 幕 | 四份记录、四类故障、九项测试、重复预留反例；附特效配乐版 |

02A 先解释工具往返，02B 再解释生成器、等待与取消；运行边界和工程测试继续分集展开。各集状态与验收证据见 [制作记录](production.md)。单集交付不代表第 2 章或卷一已经全部讲完。

## 正式精讲课与复现

[卷一·02A 课件](lessons/vol01-02a/README.md) 包含讲稿、分镜、可执行练习与答案。2026-12-01 已生成约 12 分 16 秒的完整视频；本地入口为 `video/ch02/out/vol01-02a-v1/index.html`，附 14 段目录、203 条字幕、封面与离线练习包。技术检查通过，主观试听待完成。

[卷一·02B 课件](lessons/vol01-02b/README.md) 接着讲进度与停止。完整视频约 11 分 14 秒，本地入口为 `video/ch02/out/vol01-02b-v1/index.html`，附 14 段目录、182 条字幕、封面及独立 Node.js 练习包。全帧、音轨、字幕、浏览器和练习包检查通过；2026-12-01 用户报告已试听并同意继续。

[卷一·02C 课件](lessons/vol01-02c/README.md) 讲输入拒绝与输出截断。完整视频约 13 分 31 秒，本地入口为 `video/ch02/out/vol01-02c-v1/index.html`，附 14 段目录、220 条字幕、封面、Python 标准库练习及答案。全帧、音轨、字幕、播放器和独立练习检查通过，新生成的 02C 仍待试听。

[卷一·02D 课件](lessons/vol01-02d/README.md) 把继续与停止的约定写成测试。完整视频约 13 分 21 秒，本地入口为 `video/ch02/out/vol01-02d-v1/index.html`，附 14 段目录、216 条字幕、封面、七项可运行测试与答案。全帧、音轨、字幕、播放器和隔离练习包检查通过，主观试听待完成。QueryDeps 只作书稿接口说明，练习不依赖真实模型服务。

[卷一·02E 课件](lessons/vol01-02e/README.md) 跟着事件、实际请求和库存定位故障。增强版约 13 分 27 秒，本地入口为 `video/ch02/out/vol01-02e-fx-v3/index.html`，附 14 段目录、225 条字幕、封面、九项测试和独立练习包。增加事件光点、故障强调、记录放大、轻电子氛围配乐及提示音；`fx-preview.mp4` 是 90 秒截取样片。全帧、混音、字幕、播放器和隔离练习检查通过，主观试听待完成。基础版保留在 `vol01-02e-v1/`，后续由 03A 衔接工具契约。

[卷一·03A 课件](lessons/vol01-03a/README.md) 从预留两本书讲工具名称、输入、权限和结果。完整视频约 12 分 12 秒，本地入口为 `video/ch03/out/vol01-03a-pen-v2/index.html`，附 14 段目录、198 条字幕、封面、90 秒样片及含十二项测试的独立练习包。笔绘修复版让正文图框、连线和文字随笔尖逐步出现，画完再放大强调；保留署名笔、手写重点、小灯泡与原版轻电子混音。14 幕笔绘与手写累计约 4 分 33 秒，修复前的 v1 留作对照。全帧、混音、字幕、播放器和隔离练习检查通过，主观试听待完成。程序只实现本例的规则；后续由 03B 衔接工具清单。

[卷一·03B 课件](lessons/vol01-03b/README.md) 沿着工具目录、本轮请求和执行入口，区分未提供、需要确认、权限拒绝、成功预留与库存不足。完整视频约 11 分 16 秒，本地入口为 `video/ch03/out/vol01-03b-v1/index.html`，附 14 段目录、179 条字幕、90 秒样片、封面和八项测试的独立练习包。沿用 Yunxi 配音、署名笔、正文笔绘、手写重点和轻电子配乐；笔绘与手写合计约 282.5 秒，七处卡片移动均避开后续绘制。全片、音轨、字幕、播放器与练习包技术检查通过；主观试听待完成。下一单元 03C 讲按需要发现和加载工具。

[卷一·03C 课件](lessons/vol01-03c/README.md) 用书店例子区分搜索摘要、加载定义、准备新请求和执行。完整视频约 10 分 33 秒，本地入口为 `video/ch03/out/vol01-03c-v1/index.html`，附 14 段目录、166 条字幕、90 秒样片、封面和十项测试的独立练习包。正文笔绘与手写累计 268.8 秒，配合翻页、搜索放大镜、卡片移动、重点放大和轻电子配乐。技术检查通过，主观试听待完成。实验只做本地文字匹配与内存定义复制，没有真实模型或远程 MCP 请求。下一单元 03D 讲工具筛选与配置。

[卷一·03D 课件](lessons/vol01-03d/README.md) 对照相同目录下的模式排除、开关关闭、调用拒绝和成功预留。完整视频约 9 分 57 秒，本地入口为 `video/ch03/out/vol01-03d-v1/index.html`，附 14 段目录、159 条字幕、90 秒样片、封面和十项测试的独立练习包。正文笔绘与手写累计 273.9 秒，配合筛选闸门、快照强调、书本移动和轻电子配乐。技术检查通过，主观试听待完成。模式、隐藏名单和数量限额是教学规则，不是真实产品配置；未测缓存。下一单元 03E 精讲命令执行工具。

2026-12-01，03D 在 B 站「小电讲电路」开放观看，列为「驭者·Agent Harness」合集「正片」第 5 条。[观看 03D（BV1N31izrE7D）](https://www.bilibili.com/video/BV1N31izrE7D/)

[卷一·03E 课件](lessons/vol01-03e/README.md) 从同一条命令查出五本和三本讲起，区分工作目录、两路输出、退出码和超时。本地成片长 6 分 24 秒，试看入口为 `video/ch03/out/vol01-03e-v1/index.html`，带八段目录、101 条烧录字幕、独立 SRT、封面与四案例练习。播放与练习验证通过。下一单元 03F 讲读、改、写文件。

2026-12-02，03E 在 B 站「小电讲电路」开放观看，列为「驭者·Agent Harness」合集「正片」第 6 条，紧接 03D。[观看 03E（BV1uw1izmEbP）](https://www.bilibili.com/video/BV1uw1izmEbP/)

[卷一·03F 课件](lessons/vol01-03f/README.md) 从两处相同配置开始，讲清文件读取、唯一匹配的局部修改、歧义与内容变化时先停，以及整份写入后的核对。本地成片 5 分 11 秒，入口为 `video/ch03/out/vol01-03f-v1/index.html`，含九段目录、80 条烧录字幕、独立 SRT、封面、离线播放器和四案例练习包。播放、章节跳转、移动布局与七项练习测试通过；主观试听待补。练习只模拟教学规则，不连接服务或修改真实配置。

2026-12-02，03F 在 B 站「小电讲电路」开放观看，列为「驭者·Agent Harness」合集「正片」第 7 条，紧接 03E。[观看 03F（BV1mh1zzWEmk）](https://www.bilibili.com/video/BV1mh1zzWEmk/)

卷一 03G《文件这么多，先找哪一个？》从两份都写着「重试三次」的配置讲起，演示用 Glob 找路径、用 Grep 查匹配行，再打开网关文件核对服务名。2026-12-02 已公开，位于「正片」第 8 条，紧接 03F，平台时长 5 分 04 秒。九个章节时间点列在视频简介里。离线播放器位于 `video/ch03/out/vol01-03g-v1/index.html`，旁边可取字幕和四案例练习包。[观看 03G（BV1iF1kzGE7o）](https://www.bilibili.com/video/BV1iF1kzGE7o/) · [本集课件](lessons/vol01-03g/README.md)

卷一 03H《一项任务，怎么交给子智能体？》已于 2026-12-02 在 B 站公开，位于「驭者·Agent Harness」合集「正片」第 9 条，紧接 03G，平台时长 4 分 59 秒。网关和上传服务都写着三次重试，观众跟着任务单查到原文，再判断回条有没有查错服务或引用旧值。离线播放器、字幕和练习包位于 `video/ch03/out/vol01-03h-v1/`。[观看 03H（BV1cu1rz7Ek8）](https://www.bilibili.com/video/BV1cu1rz7Ek8/) · [本集课件](lessons/vol01-03h/README.md)

卷一 03I《好几个工具调用，哪些能一起跑？》已于 2026-12-02 在 B 站公开，列为「驭者·Agent Harness」合集「正片」第 10 条，紧接 03H，平台时长 5 分钟。本集用手绘时间轴比较空位数量、调用顺序和外部编辑如何影响网关复查的结果。离线播放器、字幕和练习包在 `video/ch03/out/vol01-03i-v1/`。[观看 03I（BV1AA1rzHEku）](https://www.bilibili.com/video/BV1AA1rzHEku/) · [本集课件](lessons/vol01-03i/README.md)

卷一 03J《模型还没说完，工具什么时候能开工？》于 2026-12-02 公开，位于「正片」第 11 条，紧接 03I，时长 5 分 16 秒。从只传来一半的网关文件名开始，看哪一刻才可以读取，再用五份工单算出第一张回条和整批回条各在何时到手。离线播放器、字幕和练习包在 `video/ch03/out/vol01-03j-v1/`。[观看 03J（BV1er16ziEpc）](https://www.bilibili.com/video/BV1er16ziEpc/) · [本集课件](lessons/vol01-03j/README.md)

卷一 03K《两张回条先后颠倒，怎么认出各是谁的？》于 2026-12-02 公开，位于「正片」第 12 条，紧接 03J，时长 5 分钟。网关和上传服务各查一次配置，先回来的“三”沿着 42 号送回上传栏。03:51 有一道暂停题，练习处理陌生号码、重复回条和缺失结果。离线播放器、字幕和练习包在 `video/ch03/out/vol01-03k-v1/`。[观看 03K（BV1jq16zuE2W）](https://www.bilibili.com/video/BV1jq16zuE2W/) · [本集课件](lessons/vol01-03k/README.md)

卷一 03L《一个工具出了错，旁边那一个要停吗？》于 2026-12-02 公开，位于「正片」第 13 条，紧接 03K，时长 4 分 34 秒。署名笔画出任务之间的依赖，再圈出两份配置共用的磁盘。03:24 起有一道暂停题，请观众判断故障发生前已收到的网关结果该怎样记录。离线播放器、字幕和练习包在 `video/ch03/out/vol01-03l-v1/`。[观看 03L（BV1Qa1CzuEF1）](https://www.bilibili.com/video/BV1Qa1CzuEF1/) · [本集课件](lessons/vol01-03l/README.md)

卷一 03M《收到停止请求后，怎么确认工具退出？》于 2026-12-02 公开，位于「正片」第 14 条，紧接 03L，时长 4 分 38 秒。署名笔沿 17 号网关工单画出停止请求、进程退出和清理回条，再核对已经写入的配置。03:28 起有一道暂停题，练习根据回条填交接单。离线播放器、字幕和练习包在 `video/ch03/out/vol01-03m-v2/`。[观看 03M（BV1CU1CztEWt）](https://www.bilibili.com/video/BV1CU1CztEWt/) · [本集课件](lessons/vol01-03m/README.md)

卷一 03N《工具跑到一半，怎么把活儿交出去？》于 2026-12-02 公开，位于「正片」第 15 集，紧接 03M。第 3 章回看用 17 号网关工单串起工具选择、配置读回和回条归属，02:56 起暂停填写交接单。时长 4 分 38 秒。离线播放器、字幕和四案例练习包在 `video/ch03/out/vol01-03n-v1/`。[观看 03N（BV1n51CzQE51）](https://www.bilibili.com/video/BV1n51CzQE51/) · [本集课件](lessons/vol01-03n/README.md)

卷一 04A《同一条 git status，为什么有时还要问你？》于 2026-12-02 公开，位于「正片」第 16 集，紧接 03N。02:45 起有一道暂停题，请观众根据确认单填写状态和执行回条。时长 4 分 17 秒，离线播放器、字幕和四案例练习包在 `video/ch04/out/vol01-04a-v1/`。[观看 04A（BV1tZ1kzYEtj）](https://www.bilibili.com/video/BV1tZ1kzYEtj/) · [本集课件](lessons/vol01-04a/README.md)

卷一 04B《权限规则怎么判》于 2026-12-02 公开，位于「正片」第 17 集，紧接 04A。用四个 `git status` 案例讲清规则的匹配顺序，02:21 起可暂停填写规则结果和执行回条。时长 3 分 43 秒，离线播放器、字幕和练习包在 `video/ch04/out/vol01-04b-v1/`。[观看 04B（BV1k3kizfEKy）](https://www.bilibili.com/video/BV1k3kizfEKy/) · [本集课件](lessons/vol01-04b/README.md)

卷一 04C《权限规则没命中，接下来查什么？》于 2026-12-02 公开，位于「正片」第 18 集，紧接 04B。用同一条 `git status` 对照工作目录和运行模式。02:20 起可暂停填交接记录，02:54 根据退出码核对答案。成片长 3 分 49 秒，离线播放器、字幕和练习包在 `video/ch04/out/vol01-04c-v1/`。[观看 04C（BV1sxkvzhEgW）](https://www.bilibili.com/video/BV1sxkvzhEgW/) · [本集课件](lessons/vol01-04c/README.md)

卷一 04D《确认单上该核对什么？》于 2026-12-02 公开，位于「正片」第 19 集，紧接 04C。用同一条 `git status` 核对工作目录、请求编号、本次允许的范围和执行回条。02:13 起可暂停判断 18 号请求能否沿用 17 号的批准，02:48 对答案。成片长 3 分 44 秒，离线播放器、字幕和练习包在 `video/ch04/out/vol01-04d-v1/`。[观看 04D（BV1emkvzjELf）](https://www.bilibili.com/video/BV1emkvzjELf/) · [本集课件](lessons/vol01-04d/README.md)

### Fish Audio 试听

在当前终端设置 `FISH_AUDIO_API_KEY`，从 Fish Audio 选一个音色并复制音色 ID。用以下命令合成 04D 的第一幕，输出 MP3、字幕时间戳和录音清单。

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-04d/script.md video/ch04/out/vol01-04d-fish-sample/narration
python -m video.pipeline.synthesize_narration video/ch04/out/vol01-04d-fish-sample/narration video/ch04/out/vol01-04d-fish-sample/voice --count 1 --provider fish-audio --model s2-pro --voice "替换为音色ID"
```

更换音色、模型或语速时，给录音指定新的输出目录。字幕使用 [Fish Audio 返回的对齐时间戳](https://docs.fish.audio/api-reference/endpoint/openapi-v1/text-to-speech-stream-with-timestamps)，缺少时间戳或字幕文字无法对齐时，合成命令会报错。

### 课程制作

从仓库根目录制作；配音与渲染必须使用同一输出目录。02A：

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-02a/script.md video/ch02/out/vol01-02a-v1/narration
python -m video.pipeline.synthesize_narration video/ch02/out/vol01-02a-v1/narration video/ch02/out/vol01-02a-v1/voice --count 14 --rate=-5%
python -m video.pipeline.build_intro_lesson --samples-only
python -m video.pipeline.build_intro_lesson
```

02B：

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-02b/script.md video/ch02/out/vol01-02b-v1/narration
python -m video.pipeline.synthesize_narration video/ch02/out/vol01-02b-v1/narration video/ch02/out/vol01-02b-v1/voice --count 14 --rate=-5%
python -m video.pipeline.build_stream_lesson --samples-only
python -m video.pipeline.build_stream_lesson
```

02C：

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-02c/script.md video/ch02/out/vol01-02c-v1/narration
python -m video.pipeline.synthesize_narration video/ch02/out/vol01-02c-v1/narration video/ch02/out/vol01-02c-v1/voice --count 14 --rate=-5%
python -m video.pipeline.build_limits_lesson --samples-only
python -m video.pipeline.build_limits_lesson
```

02D：

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-02d/script.md video/ch02/out/vol01-02d-v1/narration
python -m video.pipeline.synthesize_narration video/ch02/out/vol01-02d-v1/narration video/ch02/out/vol01-02d-v1/voice --count 14 --rate=-5%
python -m video.pipeline.build_testing_lesson --samples-only
python -m video.pipeline.build_testing_lesson
```

02E 基础版：

```bash
python -m video.pipeline.prepare_narration video/series/lessons/vol01-02e/script.md video/ch02/out/vol01-02e-v1/narration
python -m video.pipeline.synthesize_narration video/ch02/out/vol01-02e-v1/narration video/ch02/out/vol01-02e-v1/voice --count 14 --rate=-5%
python -m video.pipeline.build_diagnosis_lesson --samples-only
python -m video.pipeline.build_diagnosis_lesson
```

02E 特效配乐版复用基础版录音及词边界，音乐和提示音在本地合成。先完成上面的基础版，再选择尚不存在的输出目录。以下为 PowerShell 示例；当前增强构建器固定读取 `vol01-02e-v1/narration.wav` 作为纯旁白：

```powershell
$fxOutput = 'video/ch02/out/vol01-02e-fx-v4'
New-Item -ItemType Directory -Path $fxOutput -ErrorAction Stop
Copy-Item -LiteralPath 'video/ch02/out/vol01-02e-v1/narration', 'video/ch02/out/vol01-02e-v1/voice' -Destination $fxOutput -Recurse
python -m video.pipeline.build_diagnosis_fx --output $fxOutput
python -c "import sys; from video.pipeline.preview_diagnosis_fx import build; build(sys.argv[1])" $fxOutput
python -m video.pipeline.build_diagnosis_fx --output $fxOutput --verify-only
```

增强目录的 `narration-voice.wav` 是未改动的纯旁白，`narration.wav` 是最终混音；另存音乐、避让音乐和音效分轨。成片音轨与最终混音比较，纯旁白另与基础版核对摘要。方法与固定版本来源见 [特效配乐工作流](../chapters/ch02/02e-effects-music-workflows.md)。

03A 将新配音与本地合成的轻电子音乐一起制作。复现时选新目录，以下以 v2 为例：

```powershell
$contractOutput = 'video/ch03/out/vol01-03a-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03a/script.md "$contractOutput/narration"
python -m video.pipeline.synthesize_narration "$contractOutput/narration" "$contractOutput/voice" --count 14 --rate=-5%
python -m video.pipeline.build_contract_lesson --output $contractOutput --samples-only
python -m video.pipeline.build_contract_lesson --output $contractOutput
python -c "import sys; from video.pipeline.preview_contract_lesson import build; build(sys.argv[1])" $contractOutput
python -m video.pipeline.build_contract_lesson --output $contractOutput --verify-only
```

03A 的 `narration-voice.wav` 是本集纯旁白，`narration.wav` 是最终混音。构建器保留音乐与音效分轨，按旁白词边界降低音乐音量；样片从最终混音截取。

03A 笔绘修复版复用本地 `vol01-03a-v1/` 的配音、时间轴和六个音频文件，默认输出 `vol01-03a-pen-v2/`。重新运行时选新目录：

```powershell
$penOutput = 'video/ch03/out/vol01-03a-pen-v3'
python -m video.pipeline.build_contract_handdraw --output $penOutput
python -c "import sys; from video.pipeline.preview_contract_handdraw import build; build(sys.argv[1])" $penOutput
python -m video.pipeline.build_contract_handdraw --output $penOutput --verify-only
```

03B 沿用现有配音，不使用语音克隆模型。复现时使用新目录：

```powershell
$scopeOutput = 'video/ch03/out/vol01-03b-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03b/script.md "$scopeOutput/narration"
python -m video.pipeline.synthesize_narration "$scopeOutput/narration" "$scopeOutput/voice" --count 14 --rate=-5%
python -m video.pipeline.build_tool_scope_lesson --output $scopeOutput
python -c "import sys; from video.pipeline.preview_tool_scope import build; build(sys.argv[1])" $scopeOutput
python -m video.pipeline.build_tool_scope_lesson --output $scopeOutput --verify-only
```

03B 练习只需 Python 3.12+ 标准库，`--test` 应八项通过。语音克隆试验已按用户决定停止，见 [试验状态](voice-clone.md)。

03C 沿用现有配音，输出到新目录：

```powershell
$discoveryOutput = 'video/ch03/out/vol01-03c-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03c/script.md "$discoveryOutput/narration"
python -m video.pipeline.synthesize_narration "$discoveryOutput/narration" "$discoveryOutput/voice" --count 14 --rate=-5%
python -m video.pipeline.build_discovery_lesson --output $discoveryOutput
python -c "import sys; from video.pipeline.preview_discovery import build; build(sys.argv[1])" $discoveryOutput
python -m video.pipeline.build_discovery_lesson --output $discoveryOutput --verify-only
```

03C 练习只需 Python 3.12+ 标准库，`--test` 应十项通过。新旧请求、加载记录和实际库存分别核对；字节统计不等于 token 或计费测量。

03D 沿用现有配音，重建时选择新输出目录：

```powershell
$filteringOutput = 'video/ch03/out/vol01-03d-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03d/script.md "$filteringOutput/narration"
python -m video.pipeline.synthesize_narration "$filteringOutput/narration" "$filteringOutput/voice" --count 14 --rate=-5%
python -m video.pipeline.build_filtering_lesson --output $filteringOutput
python -c "import sys; from video.pipeline.preview_filtering import build; build(sys.argv[1])" $filteringOutput
python -m video.pipeline.build_filtering_lesson --output $filteringOutput --verify-only
```

03D 练习使用 Python 3.12+ 标准库。`--test` 应十项通过；核对全部筛选原因、请求、调用权限和实际库存。教学配置不修改本机的真实工具设置。

03E 复用原有配音和轻电子配乐流程。选一个新目录重建：

```powershell
$commandOutput = 'video/ch03/out/vol01-03e-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03e/script.md "$commandOutput/narration"
python -m video.pipeline.synthesize_narration "$commandOutput/narration" "$commandOutput/voice" --count 8 --rate=-5%
python -m video.pipeline.build_command_lesson --output $commandOutput
```

03E 的练习使用 Python 3.12+ 标准库，`--test` 应五项通过。`--verify-only` 可复核成片与素材摘要；播放器和练习包在渲染时一并生成。

配音阶段需要联网及 `edge-tts`；渲染使用 Pillow、NumPy、OpenCV、PyAV、FFmpeg 和本地字体、笔素材，02B 还需 Node.js 执行实验。已有视频时选择新输出目录，并为构建命令传入 `--output`，不能覆盖旧成片。`--verify-only` 复核全帧、音轨与来源摘要。02A、02C、02D、02E 与 03A 离线练习只需 Python 标准库，02B 练习只需 Node.js 22+ 内置模块。02D 的 `--test` 应通过；`--demo-red` 用于演示故意漏发结果，预期失败并退出 1，不能作为发布检查。02E 的 `--test` 应九项通过，03A 应十二项通过；用 `--case A` 至 `--case D` 先查记录，再用 `--answers` 对照。

03F 复用配音与本地合成配乐流程。选择新目录重建：

```powershell
$fileOutput = 'video/ch03/out/vol01-03f-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03f/script.md "$fileOutput/narration"
python -m video.pipeline.synthesize_narration "$fileOutput/narration" "$fileOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_file_tools_lesson --output $fileOutput
python -m video.pipeline.validate_file_tools_player --output $fileOutput
python -m video.pipeline.build_file_tools_lesson --output $fileOutput --verify-only
python video/series/lessons/vol01-03f/exercise.py --test
```

播放器验证需要本机 Edge 与 Playwright；课程练习只需 Python 标准库。

重建 03G 时使用一个新输出目录。配音服务返回各句时间后，构建器会同步笔绘、字幕和章节，再验证 MP4 和解压后的练习包。

```powershell
$searchOutput = 'video/ch03/out/vol01-03g-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03g/script.md "$searchOutput/narration"
python -m video.pipeline.synthesize_narration "$searchOutput/narration" "$searchOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_search_lesson --output $searchOutput
python -m video.pipeline.validate_search_player $searchOutput
```

重建 03H 时，在新目录生成九段旁白，然后制作成片、练习包和离线播放器。

```powershell
$handoffOutput = 'video/ch03/out/vol01-03h-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03h/script.md "$handoffOutput/narration"
python -m video.pipeline.synthesize_narration "$handoffOutput/narration" "$handoffOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_handoff_lesson --output $handoffOutput
python -m video.pipeline.validate_search_player $handoffOutput
```

03I 用相同的配音和播放器，时间轴取自本集练习。重建时使用新的交付目录。

```powershell
$batchOutput = 'video/ch03/out/vol01-03i-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03i/script.md "$batchOutput/narration"
python -m video.pipeline.synthesize_narration "$batchOutput/narration" "$batchOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_batch_lesson --output $batchOutput
python -m video.pipeline.validate_search_player $batchOutput
```

03J 的四组案例和手绘图共用同一套逻辑时钟。重建时指定新的交付目录。

```powershell
$readyOutput = 'video/ch03/out/vol01-03j-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03j/script.md "$readyOutput/narration"
python -m video.pipeline.synthesize_narration "$readyOutput/narration" "$readyOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_readiness_lesson --output $readyOutput
python -m video.pipeline.validate_search_player $readyOutput
```

03K 的读数、错误和纸条编号来自同一份练习输出。重建时使用新的交付目录。

```powershell
$receiptOutput = 'video/ch03/out/vol01-03k-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03k/script.md "$receiptOutput/narration"
python -m video.pipeline.synthesize_narration "$receiptOutput/narration" "$receiptOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_receipt_lesson --output $receiptOutput
python -m video.pipeline.validate_search_player $receiptOutput
```

03L 的故障时刻、读数和停止回条来自随课练习。重建时使用新的交付目录。

```powershell
$failureOutput = 'video/ch03/out/vol01-03l-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03l/script.md "$failureOutput/narration"
python -m video.pipeline.synthesize_narration "$failureOutput/narration" "$failureOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_failure_lesson --output $failureOutput
python -m video.pipeline.validate_search_player $failureOutput
```

03M 以进程回条和临时目录内的网关配置为例。音频、字幕和渲染都使用同一个新输出目录。

```powershell
$stopOutput = 'video/ch03/out/vol01-03m-v3'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03m/script.md "$stopOutput/narration"
python -m video.pipeline.synthesize_narration "$stopOutput/narration" "$stopOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_stop_lesson --output $stopOutput
python -m video.pipeline.validate_search_player $stopOutput
```

复查已发布的成片时，使用 `python -m video.pipeline.build_stop_lesson --verify-only --output video/ch03/out/vol01-03m-v2`。

03N 把文件读回、进度和验收放在同一张交接单里。复现时使用新的输出目录。

```powershell
$reviewOutput = 'video/ch03/out/vol01-03n-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-03n/script.md "$reviewOutput/narration"
python -m video.pipeline.synthesize_narration "$reviewOutput/narration" "$reviewOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_review_lesson --output $reviewOutput
python -m video.pipeline.validate_search_player $reviewOutput
```

04A 用离线练习演示同一条命令在不同规则和目录下的结果。复现时选择新目录。

```powershell
$permissionOutput = 'video/ch04/out/vol01-04a-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-04a/script.md "$permissionOutput/narration"
python -m video.pipeline.synthesize_narration "$permissionOutput/narration" "$permissionOutput/voice" --count 9 --rate=-5%
python -m video.pipeline.build_permission_lesson --output $permissionOutput
python -m video.pipeline.validate_search_player $permissionOutput
```

04B 延续同一条命令，用八幕讲解四个规则案例。复现时选择新目录。

```powershell
$ruleCardsOutput = 'video/ch04/out/vol01-04b-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-04b/script.md "$ruleCardsOutput/narration"
python -m video.pipeline.synthesize_narration "$ruleCardsOutput/narration" "$ruleCardsOutput/voice" --count 8 --rate=-5%
python -m video.pipeline.build_rule_cards_lesson --output $ruleCardsOutput
python -m video.pipeline.validate_search_player $ruleCardsOutput
```

04C 固定 `git status` 和规则，先换工作目录，再比较处理同一个未决请求的两种模式。复现时选择新的输出目录。

```powershell
$contextOutput = 'video/ch04/out/vol01-04c-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-04c/script.md "$contextOutput/narration"
python -m video.pipeline.synthesize_narration "$contextOutput/narration" "$contextOutput/voice" --count 8 --rate=-5%
python -m video.pipeline.build_context_lesson --output $contextOutput
python -m video.pipeline.validate_search_player $contextOutput
```

04D 接着拆开确认单。用同一条 `git status` 对照命令、目录、请求编号和本次允许的范围。复现时使用新的输出目录。

```powershell
$approvalOutput = 'video/ch04/out/vol01-04d-v2'
python -m video.pipeline.prepare_narration video/series/lessons/vol01-04d/script.md "$approvalOutput/narration"
python -m video.pipeline.synthesize_narration "$approvalOutput/narration" "$approvalOutput/voice" --count 8 --rate=-5%
python -m video.pipeline.build_approval_lesson --output $approvalOutput
python -m video.pipeline.validate_search_player $approvalOutput
```

## 画面样片与复现

增强样片使用 `video.pipeline.visual_episode`，原 v5 渲染器继续保留。运行 `python -m video.pipeline.visual_showcase --samples-only` 先检查关键帧；运行 `python -m video.pipeline.visual_showcase` 渲染四幕并验证画面、音轨和来源。默认输出为忽略目录 `video/ch02/out/collection-visual-v6/`，`index.html` 提供新旧同声对照。已有视频时必须用 `--output` 指定新目录，避免覆盖。

输入是本地 v5 `manifest.json`、成片和 `mix.wav`；先核对摘要，输出直接截取对应原始 PCM，不重新配音。需要 Pillow、NumPy、OpenCV、PyAV、FFmpeg 和本地中文字体。使用 `--verify-only` 可重跑验证；生成文件与技术报告不属于课程完成状态。

2026-12-01 已输出四段样片，共 205.4 秒；6,162 帧解码、86 个抽帧、音轨一致性和浏览器播放检查通过。细节见输出目录的 `REVIEW.md`、`validation.json` 与 `browser-validation.json`。这组新旧同声样片保留用于比较；正式 02A 使用上节的新稿与新配音。

## 制作与覆盖检查

运行 `python -m video.pipeline.collection_curriculum` 从实际十二卷清单生成覆盖登记和各卷备课目录。使用 `--check` 检查登记是否过期。章节或小节调整后同步重建，不能用手写“全部覆盖”代替核对。每集制作状态另以真实交付记录推进，不由覆盖脚本自动判定完成。
