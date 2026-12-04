# Omp 第 1 章编辑工具评测来源核对（2026-12-03）

## 核对结论

第 1 章的 `6.7% → 68.3%` 指 Grok Code Fast 1 在 patch 与 hashline 两种编辑工具下的通过率。上游 README 报告结果；Can Bölük 的文章补充评测方法：从 React 文件构造 180 个修复任务，每个任务运行三轮，每轮使用新的 agent 会话。任务是在代码中注入缺陷后要求模型修复，模型停止后将格式化前后的结果文件与原文件比对计分。

这是项目作者自行报告的一组定向评测。它不能代表真实仓库中的总体成功率，本书也没有独立复跑。原文另谈 `str_replace`，但 `6.7%` 的对照对象是 patch；正文已把两者分开解释。

## 来源

- 上游 README 固定于 `can1357/oh-my-pi` commit `88a69582c755bd000e8dc0290981fc787a4f400c`，见 `yuyu-book/sources-omp.json` 的 `omp-readme`。
- Can Bölük, “We improved 15 LLMs at coding in one afternoon. Only the harness changed.”，2026-02-12，<https://stencil.so/blog/the-harness-problem/>；已登记为 `blog-harness-problem`。

## 修改与验证

修正文案以明确比较对象和评测范围；同步修正配图源代码、已生成插图、插图规格、第 1 章核对清单、来源登记、`CREDITS.md`、分册修订记录与视频课程目录。没有改写其他章节，也没有复跑上游评测。
