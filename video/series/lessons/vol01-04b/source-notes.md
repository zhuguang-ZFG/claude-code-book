# 04B 的依据与实验设定

参考[中文书稿第 4 章](../../../../第一部分-基础篇/04-权限管线-Agent的护栏.md)的 §4.1.2 和 §4.4.1，以及[来源登记](../../../../yuyu-book/sources.json)中的 `docs-permissions`。[Claude Code 权限文档](https://code.claude.com/docs/en/permissions)给出的规则检查顺序是 deny、ask、allow。卡上的 `Bash(git status)`、`Bash(git diff)` 和 `Bash(git log)` 都用精确命令形式。

练习用固定卡片演示匹配和规则冲突。案例 A 的固定回条在模拟执行步骤才生成，案例 B 停在待确认，案例 D 停在规则未命中。真实调用的后续判断取决于工具上下文与运行设置。

动画延续[固定版本的白板工作流](https://github.com/geeklee/srt-whiteboard-animation/tree/696a7243c0e6ffb6827676e539c2ca5ebae2bf6b)的字幕定时思路。卡片移动和结果出现跟随口播，署名笔沿路径描线并留下墨迹。配音为 Yunxi，语速 −5%。轻电子配乐在本地合成。
