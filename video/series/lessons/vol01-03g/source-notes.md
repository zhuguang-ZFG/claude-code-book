# 03G 来源与边界

本集依据《第一部分-基础篇/03-工具系统-Agent的双手.md》“搜索双雄：GlobTool 与 GrepTool”小节（约第 303–316 行）制作。该节说明 GlobTool 以文件名模式返回路径，使用 `fast-glob`，支持 ignore 和结果数量限制；GrepTool 以正则搜索内容，使用 `ripgrep`，可返回文件名、内容行或计数，并支持文件类型与 glob 等过滤。

“先 Glob、后 Grep、再 Read”是本集围绕配置搜索安排的教学顺序，不表示每个任务都必须按这三步运行，也不声称所有实现都采用相同内部流程。画面是明确标注的流程示意，不是 Claude Code 实际界面。

离线练习只使用 Python 标准库和临时目录，展示文件名模式、路径筛选、正则内容搜索和几类空结果。它不复刻 `fast-glob`、`ripgrep`、产品权限、隐藏文件规则、符号链接规则或真实性能；练习输出不能用于推断产品实现细节。

面向使用者的名称 `Glob`、`Grep` 以仓库 `yuyu-book/sources.json` 登记的 `docs-tools-reference` 为准。清单记录的文档快照日期是 2026-10-25。[官方工具参考](https://code.claude.com/docs/en/tools-reference)

插图取材于本课临时目录的运行结果。程序按配音词时间绘制文件袋、目录树和放大镜，笔尖沿线落墨，结尾手写文字使用字形骨架。分区与连续落笔参考 [srt-whiteboard-animation 的固定版本](https://github.com/geeklee/srt-whiteboard-animation/tree/696a7243c0e6ffb6827676e539c2ca5ebae2bf6b)。笔身沿用系列的「小电讲电路」署名素材。配音使用 Yunxi（−5%），轻电子配乐与提示音由本地程序合成。
