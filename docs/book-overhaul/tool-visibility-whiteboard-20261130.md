# 工具可见性与白板叙事改进

## 范围与落点

第 3 章 §3.2 与附录 B 增补登记、请求提供、执行结果三种证据，收窄“55 个工具”的适用口径。新增标准库库存实验，重用既有校验与权限执行器；原工具台插图改为同一张预留卡的三幕线描。导读、来源范围、画廊说明与署名同步。

## 实际读取的材料

| 材料 | 固定点与用途 |
| --- | --- |
| [上游书籍 PR #30](https://github.com/lintsinghua/claude-code-book/pull/30) | 读取 PR 正文与改动；head `7cba408255416f1e20f6f14bac9deefa79e6ed0c`，base `1c0f3e2e788f809b22b2b6b811736dc85c753f7c`。用作读者混淆的线索；没有复现其中 CLI/SDK 抓包计数，也未采用其计数或提示词内容。 |
| [Claude Code #107247](https://github.com/anthropics/claude-code/issues/107247) | 读取 issue 正文；报告 `--bare` 下 Grep/Glob 缺失，报告版本 2.1.316。2026-11-30 读取时仍开放；未本机复现，不写成通用规则。 |
| [Claude Code #103013](https://github.com/anthropics/claude-code/issues/103013) | 读取 issue 正文；报告子智能体内联 MCP 与 tools 筛选差异，报告版本 2.1.302。2026-11-30 读取时仍开放；未本机复现。 |
| [官方 Python SDK](https://github.com/anthropics/claude-agent-sdk-python/tree/0e89b298e771259378a6cd3734e00d323dff5703) | 读取 `src/claude_agent_sdk/types.py` 与 `_internal/transport/subprocess_cli.py`；复用已登记 v0.2.174，不滚动更新源码基线。核对 `tools`、`allowed_tools`、`disallowed_tools` 与 CLI 映射；只用于公开选项契约。 |
| [白板动画技能](https://github.com/geeklee/srt-whiteboard-animation/blob/696a7243c0e6ffb6827676e539c2ca5ebae2bf6b/SKILL.md) | 读取该提交的 SKILL.md 与 README.md；借鉴单幕单意、语义顺序、同一对象持续出现。原创静态 SVG，无第三方图像，无上游代码执行。 |

另经 Context7 核对现行官方 CLI reference、Agent SDK custom-tools 与 agent-loop 文档条目。现行文档作为交叉核对，不据此推断固定基线的全部内部实现。Linux.Do `https://linux.do/t/1870593.json` 返回 403 challenge，未取得正文，不声称读过论坛讨论。

## 实验边界

五组调用均由脚本指定，每组独立初始化内存库存。未提供的调用由宿主显式拦截；隐藏 schema 本身不是鉴权。`ask` 返回待确认而不模拟 UI；执行次数包括已进入执行函数但库存不足的失败。实验不测模型行为、不接入 SDK/MCP、不证明真实 CLI 的过滤或审批顺序。

## 验证记录

- `python examples/harness/tool_visibility.py`：五组输出与实验文档一致；新增 8 项测试覆盖未提供、待确认、拒绝、成功、业务失败、非法输入、请求快照与独立脚本入口。
- `python scripts/bookctl.py check --fast`：9 步通过，通用测试 532 项（1 项跳过）、构建器测试 669 项通过；视频仅配置检查，15/15 章通过，不代表成片验证。数量测试改为识别带基线说明的句式，仍核对十二类、55 项及正文引用数量。
- `python -m ruff check .` 与 `git -c core.whitespace=cr-at-eol diff --check` 通过。来源范围压缩到现有长度限制内；导读、画廊、知识卡与搜索索引经官方生成器重建。
- 主册中文 HTML 与 EPUB 已重建。EPUB 为 13,933,636 字节、35 个文档、253 条导航；EPUBCheck 5.4.0 为 0 errors / 0 warnings。没有新一轮真实 EPUB 阅读器交互实测。
- 从实际主册 HTML 提取第 3 章与附录 B，以相同样式打印最终样张：39 页、0 空白页；正文中的实验输出与 SDK 字段可提取。目检第 6、8、23 页的插图、实验与附录入口。发现旧“权限模型字段含义”列表缺空行导致连成段落，补齐后复跑样张和站点索引 7 项测试；样张由 38 页变为 39 页，未以减少页数替代正确列表排版。
- 浏览器检查 390px 浅色、390px 暗色、1280px 浅色，均开启减动效：页面无横向溢出、无页面脚本异常；三幕图全部可见，窄屏图宽约 292px。实际查看浅色、暗色截图与打印样张，未做真实读者理解度测试。

本机产物位于仓库外 `D:/Users/claude/.scratch/community-20261130/`：`book/yuyu-agent-harness-zh.html`、同名 `.epub`、`chapter-sample.pdf`、`visual-report.json` 与检查日志。本轮未重建整册 PDF 或十二卷合集 PDF/EPUB，不以既有合集产物代表新增内容。以上为提交前本地验证记录；提交后的远端构建与合并状态以对应 PR 和 Actions 记录为准。
