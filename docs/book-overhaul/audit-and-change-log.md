# 十二卷合集精修审计与修改记录

## 基线

- 执行方案：`D:/Users/claude/collected-polish-plan.md`（2026-11-27）。
- 远程 `main` 与本地 `HEAD`：`02f9e1333e71c1dce3d7af400a3425f6a3f9fd55`，无差值。
- 合集真源：`yuyu-book/manifest-collected.json`，十二卷、286 个单元。
- 当前工作树含此前未提交改动；本记录区分“已在工作树、待提交”与“本轮新增”，不回滚用户或前序工作。
- `python scripts/bookctl.py check --fast`：9 步通过；通用测试 487 项、构建器测试 638 项、498 份 Markdown、280 个 Mermaid、7 个产品输出字节一致。
- `task_verify run`：未验证，原因 `project-or-git-baseline-unavailable`。
- 既有警告：`Duplicate name: 'EPUB/package.opf'`；不改变门禁结论。

## 缺口总表

| 卷 | 产品 | 单元 | 正文手绘 `ill` | Mermaid | Markdown 图 | 无任何正文图单元 | 专属封面 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 卷一 | `book` | 20 | 31 | 160 | 0 | 0 | `illustrations/cover.svg` |
| 卷二 | `llm` | 17 | 31 | 0 | 0 | 1 | `illustrations-agents/cover-llm.svg` |
| 卷三 | `omp` | 39 | 1 | 13 | 212 | 0 | `illustrations-agents/cover-omp.svg`（工作树已有） |
| 卷四 | `pi` | 31 | 11 | 23 | 0 | 9 | `illustrations-agents/cover-pi.svg`（工作树已有） |
| 卷五 | `opencode` | 23 | 0 | 26 | 0 | 6 | `illustrations-agents/cover-opencode.svg` |
| 卷六 | `deepseek` | 23 | 0 | 14 | 0 | 13 | `illustrations-agents/cover-deepseek.svg` |
| 卷七 | `hermes` | 23 | 0 | 17 | 0 | 11 | `illustrations-agents/cover-hermes.svg` |
| 卷八 | `codex` | 23 | 0 | 15 | 0 | 12 | `illustrations-agents/cover-codex.svg` |
| 卷九 | `kimi` | 23 | 0 | 6 | 0 | 17 | `illustrations-agents/cover-kimi.svg`（工作树已有） |
| 卷十 | `prompt` | 23 | 0 | 2 | 0 | 21 | `illustrations-agents/cover-prompt.svg`（工作树已有） |
| 卷十一 | `vibe` | 17 | 12 | 2 | 0 | 5 | `illustrations-agents/cover-vibe.svg`（工作树已有） |
| 卷十二 | `t3code` | 23 | 0 | 2 | 0 | 21 | `illustrations-agents/cover-t3code.svg` |

### 优先级结论

1. 《御舆》先定尺度：十五章仍保留“三句话带走”模板标签；先去掉标签，保留具体检查项与派生页提取能力。
2. 《大模型》高优先级：17 单元逐段通俗化；优先前言及第 2、3、4、7、9、10 章。保留 11 月下旬正确性修订、来源钉点、数值与边界。
3. 五张封面已在此前工作树补齐，`test_art.py` 的产品列表也已扩展；本轮验收其加载、独特性和印刷效果，不重复新增资产。
4. 提示词、Kimi 缺图最严重；OpenCode、DeepSeek、Hermes、Codex 几乎只有 Mermaid；T3 有章徽但缺解释性正文图；Pi 有 9 个无图单元。按“每卷 3–6 个关键机制”补手绘，不凑装饰章徽。
5. 合订本窄屏深层锚点遮挡已在前序工作中修复并回归；本轮纳入最终合订本验收，不重复修改。

## 单元清单

### 卷一 · 御舆：解码 Agent Harness（`vol1`）

manifest：`manifest.json`；sources：`sources.json`；20 单元。

| unit | path |
| --- | --- |
| `front` | `00-前言.md` |
| `ch01` | `第一部分-基础篇/01-智能体编程的新范式.md` |
| `ch02` | `第一部分-基础篇/02-对话循环-Agent的心跳.md` |
| `ch03` | `第一部分-基础篇/03-工具系统-Agent的双手.md` |
| `ch04` | `第一部分-基础篇/04-权限管线-Agent的护栏.md` |
| `ch05` | `第二部分-核心系统篇/05-设置与配置-Agent的基因.md` |
| `ch06` | `第二部分-核心系统篇/06-记忆系统-Agent的长期记忆.md` |
| `ch07` | `第二部分-核心系统篇/07-上下文管理-Agent的工作记忆.md` |
| `ch08` | `第二部分-核心系统篇/08-钩子系统-Agent的生命周期扩展点.md` |
| `ch09` | `第三部分-高级模式篇/09-子智能体与Fork模式.md` |
| `ch10` | `第三部分-高级模式篇/10-协调器模式-多智能体编排.md` |
| `ch11` | `第三部分-高级模式篇/11-技能系统与插件架构.md` |
| `ch12` | `第三部分-高级模式篇/12-MCP集成与外部协议.md` |
| `ch13` | `第四部分-工程实践篇/13-流式架构与性能优化.md` |
| `ch14` | `第四部分-工程实践篇/14-Plan模式与结构化工作流.md` |
| `ch15` | `第四部分-工程实践篇/15-构建你自己的Agent-Harness.md` |
| `apxa` | `附录/A-源码导航地图.md` |
| `apxb` | `附录/B-工具完整清单.md` |
| `apxc` | `附录/C-功能标志速查表.md` |
| `apxd` | `附录/D-术语表.md` |

### 卷二 · 大模型：写给 Agent 工程师的原理与实战（`vol2`）

manifest：`manifest-llm.json`；sources：`sources-llm.json`；17 单元。

| unit | path |
| --- | --- |
| `llm-front` | `llm/00-前言.md` |
| `llm-ch01` | `llm/ch01.md` |
| `llm-ch02` | `llm/ch02.md` |
| `llm-ch03` | `llm/ch03.md` |
| `llm-ch04` | `llm/ch04.md` |
| `llm-ch05` | `llm/ch05.md` |
| `llm-ch06` | `llm/ch06.md` |
| `llm-ch07` | `llm/ch07.md` |
| `llm-ch08` | `llm/ch08.md` |
| `llm-ch09` | `llm/ch09.md` |
| `llm-ch10` | `llm/ch10.md` |
| `llm-ch11` | `llm/ch11.md` |
| `llm-ch12` | `llm/ch12.md` |
| `llm-ch13` | `llm/ch13.md` |
| `llm-ch14` | `llm/ch14.md` |
| `llm-ch15` | `llm/ch15.md` |
| `llm-ch16` | `llm/ch16.md` |

### 卷三 · Omp 从入门到精通：原理与实战（`vol3`）

manifest：`manifest-omp.json`；sources：`sources-omp.json`；39 单元。

| unit | path |
| --- | --- |
| `omp-front` | `omp/00-前言.md` |
| `omp-ch01`–`omp-ch33` | `omp/ch01.md`–`omp/ch33.md` |
| `omp-apxa`–`omp-apxe` | `omp/appendix-A.md`–`omp/appendix-E.md` |

### 卷四 · Pi Agent：从原理到实战（`vol4`）

manifest：`manifest-pi.json`；sources：`sources-pi.json`；31 单元。

| unit | path |
| --- | --- |
| `pi-front` | `pi/00-前言.md` |
| `pi-ch01`–`pi-ch25` | `pi/ch01.md`–`pi/ch25.md` |
| `pi-apxa`–`pi-apxe` | `pi/appendix-A.md`–`pi/appendix-E.md` |

### 卷五 · OpenCode：从原理到实战（`vol5`）

manifest：`manifest-opencode.json`；sources：`sources-opencode.json`；23 单元。

| unit | path |
| --- | --- |
| `opencode-front` | `opencode/00-前言.md` |
| `opencode-ch01`–`opencode-ch18` | `opencode/ch01.md`–`opencode/ch18.md` |
| `opencode-apxa`–`opencode-apxd` | `opencode/appendix-a.md`–`opencode/appendix-d.md` |

### 卷六 · DeepSeek Harness：插件化运行时（`vol6`）

manifest：`manifest-deepseek.json`；sources：`sources-deepseek.json`；23 单元。

| unit | path |
| --- | --- |
| `deepseek-front` | `deepseek/00-前言.md` |
| `deepseek-ch01`–`deepseek-ch18` | `deepseek/ch01.md`–`deepseek/ch18.md` |
| `deepseek-apxa`–`deepseek-apxd` | `deepseek/appendix-a.md`–`deepseek/appendix-d.md` |

### 卷七 · Hermes Agent：记忆、技能与持续任务（`vol7`）

manifest：`manifest-hermes.json`；sources：`sources-hermes.json`；23 单元。

| unit | path |
| --- | --- |
| `hermes-front` | `hermes/00-前言.md` |
| `hermes-ch01`–`hermes-ch18` | `hermes/ch01.md`–`hermes/ch18.md` |
| `hermes-apxa`–`hermes-apxd` | `hermes/appendix-a.md`–`hermes/appendix-d.md` |

### 卷八 · Codex CLI：执行边界与工程实践（`vol8`）

manifest：`manifest-codex.json`；sources：`sources-codex.json`；23 单元。

| unit | path |
| --- | --- |
| `codex-front` | `codex/00-前言.md` |
| `codex-ch01`–`codex-ch18` | `codex/ch01.md`–`codex/ch18.md` |
| `codex-apxa`–`codex-apxd` | `codex/appendix-a.md`–`codex/appendix-d.md` |

### 卷九 · Kimi Code：从插件到审查助手（`vol9`）

manifest：`manifest-kimi.json`；sources：`sources-kimi.json`；23 单元。

| unit | path |
| --- | --- |
| `kimi-front` | `kimi/00-前言.md` |
| `kimi-ch01`–`kimi-ch18` | `kimi/ch01.md`–`kimi/ch18.md` |
| `kimi-apxa`–`kimi-apxd` | `kimi/appendix-a.md`–`kimi/appendix-d.md` |

### 卷十 · 提示词工程：从提问到 Agent 协作（`vol10`）

manifest：`manifest-prompt.json`；sources：`sources-prompt.json`；23 单元。

| unit | path |
| --- | --- |
| `prompt-front` | `prompt/00-前言.md` |
| `prompt-ch01`–`prompt-ch18` | `prompt/ch01.md`–`prompt/ch18.md` |
| `prompt-apxa`–`prompt-apxd` | `prompt/appendix-a.md`–`prompt/appendix-d.md` |

### 卷十一 · Vibe Coding：把想法做成能跑的软件（`vol11`）

manifest：`manifest-vibe.json`；sources：`sources-vibe.json`；17 单元。

| unit | path |
| --- | --- |
| `vibe-front` | `vibe/00-前言.md` |
| `vibe-ch01`–`vibe-ch12` | `vibe/ch01.md`–`vibe/ch12.md` |
| `vibe-apxa`–`vibe-apxd` | `vibe/appendix-a.md`–`vibe/appendix-d.md` |

### 卷十二 · T3 Code：coding agent 的控制平面（`vol12`）

manifest：`manifest-t3code.json`；sources：`sources-t3code.json`；23 单元。

| unit | path |
| --- | --- |
| `t3code-front` | `t3code/00-前言.md` |
| `t3code-ch01`–`t3code-ch18` | `t3code/ch01.md`–`t3code/ch18.md` |
| `t3code-apxa`–`t3code-apxd` | `t3code/appendix-a.md`–`t3code/appendix-d.md` |

## 修改记录

### 2026-11-27 · 阶段 A：基线审计

- 核对远程与本地 SHA 一致。
- 建立十二卷单元、封面、`ill` / Mermaid / Markdown 图计数。
- 确认五张缺失封面已在前序工作树存在，避免重复绘制。
- 确认合订本深层锚点遮挡已修复并回归。
- 下一步：以《御舆》去掉 15 处模板标签并校准派生页提取。

### 2026-11-27 · 阶段 B：《御舆》校准

- 十五章章末的“三句话带走”统一标签已移除；三条具体检查项逐字保留。
- `chapter_copy.recap` 改为结构提取：从后向前找最后一个含三条带圈检查项的引用块，兼容旧标签；知识卡与样章标题改为“本章核对”。
- 重建 `docs/knowledge-cards.html`、`docs/sample-chapter.html`、`docs/search-index.json`、`docs/concept-map.json`。
- 回归证据：改标签后旧提取器在 `ch01`/`ch02` 报 `expected 3 ... found 0`；改为结构提取后，知识卡、样章和产品 token 共 16 项通过。
- `check_block_markers.py`：20 个主册文件通过，锚点、锁定词形和 Mermaid 围栏数未变。
- 图稿契约：`test_art.py` 21 项、`test_illustrations.py` 19 项、`test_diagram_style.py` 3 项通过。
- 校准尺度：保留章节结构；章首先给具体问题；总结保留可执行检查项，不用统一营销标签；图注必须说明图在做什么，不只重复节标题。

### 2026-11-27 · 阶段 D 前置：十一册封面契约

- 前序工作树已有 `cover-llm/opencode/deepseek/hermes/codex/t3code/omp/pi/kimi/prompt/vibe.svg`。
- `test_art.py` 的封面测试更名为 `test_all_nonbook_products_have_distinct_offline_covers`，产品列表补齐 `llm`，覆盖全部 11 本非主册。
- 脚本核对：11 个封面加载成功、互不重复、均不等于御舆 `cover.svg`；21 项 art 测试通过。

### 2026-11-27 · 阶段 C：《大模型》通俗化收尾

- 完成前言、第 1–16 章审阅；保留公式、数值、正确性修订、来源钉点与实验边界。
- 第 2 章合并 ANN 的重复说明；第 3–8 章压缩过度比喻与重复解释，补足 GQA/MQA、Norm、SwiGLU、采样、KV cache、LoRA 与分类微调的条件。
- 回归证据：`test_llm_examples.py` 136 项、`test_llm_product` 9 项全部通过。
- HTML/PDF/EPUB 已构建一轮；最终文本改动后随全产品构建重新生成。

### 2026-11-27 · 阶段 D：八卷关键手绘图

- 为提示词、Kimi、OpenCode、DeepSeek、Hermes、Codex、T3、Pi 各新增 3 张原创机制图，共 24 张；不调用生图服务。
- 图直接解释证据链、输出契约、请求往返、重载边界、模块缓存、Hook 关联、依赖门禁、资源所有权、工具输出、目录边界、记忆快照、调度状态、执行入口、权限闸门、修复证据、控制平面、事务 outbox、逐 RPC 授权、上下文预算、turn 生命周期与信任边界。
- 所有新图使用 `currentColor`、无 ID、无外部引用；720 单位宽的画面标签不低于 28 单位，适配 390px 窄屏。
- `test_art.py` 与 `test_illustrations.py` 共 40 项通过，其中窄屏标签宽度与图稿加载契约均通过。
- 同步压缩 Omp、Pi、Vibe、OpenCode、T3 与 LLM 的重复 framing；保留命令、版本、权限条件和技术限定。
- Pi 的 `pi-plate-p1` / `pi-plate-p3` 只重复空框与抽象圆环，已删除对应 `ill` 引用和资产；第 1、9 章改由新的上下文预算图与 run/turn 生命周期图承担解释。

### 2026-11-27 · 阶段 E：合订本 PDF 打印边界

- 76.3 MB 合订本 HTML 在 Playwright 默认 30 秒导航超时；独立计时显示 Chromium 加载需 32.72 秒，已将 PDF 导航超时调整为 120 秒。
- Edge 全册 `Page.printToPDF` 在约 10 分钟后返回 `Printing failed`；10 页与 500 页探针成功，Chrome 全册探针最终输出 101.8 MB PDF，说明失败与浏览器/规模相关。
- `_launch` 改为优先 Chrome，并保留 Edge 与 Chromium 回退；正式合订本 PDF/EPUB 正在用该路径重建。
- Chrome 全册打印成功后的 PDF 审计发现第 26 页只有“主题索引”孤行；真实 24–28 页探针证明它是目录最后一组链接，不是索引正文。打印样式改为压缩倒数第二组，同时保留最后一组 4px / 2.4px 的既有契约；探针中卷一扉页回到第 26 页，孤行消失。

### 2026-11-27 · 阶段 F：最终门禁与产物

- `python scripts/bookctl.py check --fast`：通用测试 487 项、构建器测试 638 项通过；内容、Omp 白话、Mermaid、视频配置与产品幂等门禁通过。
- 分册 PDF 页数：御舆 555、LLM 182、提示词 99、Kimi 88、OpenCode 156、DeepSeek 146、Hermes 137、Codex 151、T3 129、Pi 186、Omp 439、Vibe 81；对应 EPUB 均由正式构建器生成。
- 390px 下已目检御舆、LLM、八卷新增图、Omp 与 Vibe 的代表章；PDF 封面与代表章页已生成接触表目检。
- `task_verify run`：未验证，原因 `project-or-git-baseline-unavailable`；不把窄测试或完整门禁写成 task_verify 通过。
- 合订本最终产物：HTML 76,277,501 字节；PDF 101.6 MB、2260 页、383 书签、97 条索引页码，`empty_sheets()` 为 0；EPUB 56,449,387 字节、2791 条导航、387 个文档、716 张图（659 张栅格化 SVG）。第 26 页已恢复为卷一扉页。
- 发布前仍需处理：合订本封面元数据仍为 `LinTsinghua v0.2.0 · 2026-11-21`；24 张新图的信息密度与图注需第二轮加深；多数分册 PDF 早于最终打印样式加固，应按发布门槛重新生成。

### 2026-11-27 · 阶段 G：插图与图注第二轮

- 复核 24 张新图后，保留全部图位，先深化信息密度最低的六张：Pi 上下文预算、提示词配对评测、Kimi 工具证据、DeepSeek 输出拆分、Hermes 记忆快照、Codex 权限门禁。
- 六张图分别补入每轮重复占用、固定题目与重复次数、四类证据链、规范值/模型文本/UI 卡片、写入与冻结快照、许可与运行结果等机制信息；不新增原文没有的数字或实现细节。
- 24 张图前均补描述性 H3。实测 H3 不参与旧图注后，用户明确授权最小渲染器调整：手绘图经 `drawing_slots` 显式启用最近 H2/H3 图注；Mermaid 默认仍取 H2，避免改变既有 144 个图题。
- 新增两项回归：Mermaid 默认忽略 H3、显式启用后取 H3；手绘图通过 `drawing_slots` 取描述性 H3。旧实现分别返回 H2，因此回归能在旧行为上失败。
- 实际检查八卷 HTML 的目录链接：24 个描述性 H3 均为 0 命中；现有目录只收录单元入口，TocExtension 的默认行为没有把 H3 暴露到成品目录。
- 本轮先重建受影响分册与合订本 HTML；PDF/EPUB 尚未随本轮插图与图注更新，继续作为发布阻塞项保留。


### 2026-11-28 · 学习路线与故障恢复

- 主册前言、合集导读与第 15 章新增可验收的阅读路线；恢复案例区分检查点、业务键、调用尝试与外部副作用，压缩无依据的性能排名和架构口号。
- 参考 Z-Library 的两本书目及简介，读取 LangGraph 与 AI Engineering 作者仓库的固定公开资料；读取范围和完整提交见[本轮记录](learning-and-recovery-20261128.md)。
- 新增原创双数据库恢复实验、8 项回归与回执丢失机制图；支持新进程恢复。桌面、390px 窄屏、深色模式和 3 页打印样张均已核对。
- 主册登记为 58 份 SVG、32 张正文手绘、158 张 Mermaid、190 张编号图版，来源 57 条；相关计数、画廊、知识卡、搜索、门户及视频内容包同步。
- `python scripts/bookctl.py check --fast`：9 步通过，495 + 639 项测试通过；Ruff 通过。主册 HTML 输出到 `.scratch/edition-20261128/`，本轮未重建整册及合订本 PDF/EPUB。

### 2026-11-28 · 阶段 H：插图重绘与合订本封面元数据

- 复核 17 张信息密度偏低的分册插图，统一为 720 宽机制图（正文 28px、标题 30px），沿用 `currentColor`、无 id、无外链，并逐图核对章节来源。
- 按章节修正标签：T3 第 12 章授权落点改为 `RpcAuthorization.ts`，`McpToolAccess.ts` 只声明 MCP 工具访问级别；Pi 第 22 章拒绝信任改为跳过项目资源，并标出 `sessionDir` 在信任决定前读取；OpenCode 第 9 章标题改为重建实例触发 re-init；OpenCode 第 1 章实例圆去掉 serve 字样；T3 第 16 章删除悬空的回边箭头。
- 浏览器 `getBBox()` 实测 17 张图：无文字越出 viewBox；此前 3 处横向裁切已消除。
- 合订本封面元数据由 `v0.2.0 · 2026-11-21` 更新为 `v0.3.8 · 2026-11-28`，与主册版本对齐；12 张分册封面与合订本封面已复检，未改动封面美术。
- 测试：`test_art` + `test_illustrations` 41 项、`test_diagram_style` 3 项、`test_collected_edition` 19 项、`test_release_contracts` 12 项通过；`check --fast` 9 步通过。
- 仍未完成：合订本与分册 PDF/EPUB 未随本轮插图重建；`task_verify` 未验证（project-or-git-baseline-unavailable）。

### 2026-11-28 · 阶段 E（续）：Kimi 与 Codex 卷章首节奏

- 逐章抽读 Kimi 18 章与 Codex 18 章章首，问题不在套话密度，而在“抽象结论先行、具体情境后置”。
- Kimi 18 章、Codex 17 章改为情境先行、结论后置；Codex 第 13 章首句后紧接 MCP 术语块，保留原序。只动 opening 块首段，不改标题、代码、图、交叉引用与块标记。共 35 个文件，51 行增、87 行删。
- Codex 段序调整后，4 处白话层证据形式（CLI、AGENTS.md、工具、工作树）离开首段，已在首段自然补回；`glosses-codex.json` 未改。
- T3 18 章审计后保留：章首本身具体，且多数 opening 块是术语白话证据的锚点，改序会破坏证据链。
- 分卷检查：`build --product kimi --check` 与 `build --product codex --check` 均 CHECK OK；`check --fast` 9 步通过（通用 509 项、构建器 639 项）。
- 派生页无需重建：知识卡、入门分册、样章、搜索/概念图与门户只读取《御舆》中英双版；门禁中的产品幂等步骤输出 7 份 byte-identical 产物。
- 未完成：分册与合订本 HTML/PDF/EPUB 留待全部文本定稿后统一重建；`task_verify` 仍未验证（project-or-git-baseline-unavailable）。

### 2026-11-28 · 阶段 E（续二）：提示词与 OpenCode 章首节奏

- 提示词卷 14 章（第 2、4–6、8–15、17–18 章）原为“结论先行、情境后置”，交换 opening 块前两段；第 1、3、7、16 章已从具体情境或引文开场，保留。OpenCode 第 2、6 章同样交换；其余章首已具体。
- 16 个文件各只改 opening 块两段，+32/−32 行；未增删事实、代码、图、标题或块标记，两卷均无白话层证据锚定 opening。
- Omp、Pi、DeepSeek、Hermes、Vibe 逐章抽读后保留：多数以具体故障、任务或决策开场；DeepSeek 第 7、13 章等以机制陈述开场，但信息具体，未为改序而改序。
- 结局抽样十卷：章末多为验证清单、可复核判断或下一步入口，未见模板化“本章小结”或“三句话带走”；全卷短语扫描未发现“值得注意的是”“综上所述”等套话集中出现。
- 分卷检查：`build --product prompt --check`（23 单元、5 图版、74 来源）与 `build --product opencode --check`（23 单元、29 图版、95 来源）均 CHECK OK；`check --fast` 9 步通过（通用 509 项、构建器 639 项）。
- 未完成：分册与合订本 HTML/PDF/EPUB 尚未随本轮文本重建；`task_verify` 仍未验证（project-or-git-baseline-unavailable）。

### 2026-11-29 · 三章阅读体验样稿

- 御舆第 2 章前置场景与离线实验；Codex 第 1 章补可保留的手动修复副本，并衔接第 3、11 章；T3 第 1 章先解释跨设备执行位置，重绘中文机制图。合集任务路线改为单列条目。
- 三章导读与来源移到章末，新增可选 placement 配置与回归；来源和边界仍各保留一次。修复 Codex 图号指代、Omp 跨卷源链接与样章本地链接解析；补齐已有合集封面的画廊登记和计数，刷新派生页与 ch02 内容包。
- 实测运费失败到通过的手动路径；浏览器 12 个入口组合无整页横向溢出，T3 手机图最小有效字号 14.6px；检查 31 页打印样张中的 10 页。未进行真实读者试读。
- check --fast 的 9 步通过（511 + 642 项测试），276 张 Mermaid 零错误，7 份派生输出字节幂等；Ruff 与识别 CRLF 的 diff 检查通过。
- 主册、Codex、T3 与合集 HTML 预览生成到 .scratch/reader-audit-20261129/edition/。整套 PDF/EPUB 未重建；合集体积与部分打印留白仍待处理。参考资料的实际读取范围、测量和限制见 [本轮记录](reader-experience-20261129.md)。

### 2026-11-29 · 小节导航与图文第二轮

- 参考 Hello 算法、Generative AI for Beginners 与动手学深度学习的固定提交，采用围绕同一问题画图、先运行后解释、每次只改一个条件的安排；星数、实际读取范围与来源见[本轮记录](readability-deepening-20261129.md)。
- 合集 227 章增加默认收起的小节导航，1,939 个链接均在本章内有目标；修复样章中本章小节链接被改到全书的问题。打印隐藏入口，EPUB 使用自身导航。
- Omp 前两章以 6 张原创中文 SVG 替换 11 处文字 JPEG 引用，说明同步进入正文；纠正遗忘归因、百分比分母与性能数据的适用范围。LLM 第 1 章前置离线实验，补控制变量练习，实测同一样本的 token 数随训练语料从 8 变为 1。
- 390px 下新图最小有效字号约 14.6px，57 条文字无 viewBox 越界；浅色、深色与打印均核对。三章打印样张 25 页，无纯空白页，第 10、25 页仍有较多留白。合集 HTML 净减约 3.2 MB；手机章节总高度略增，不宣称阅读时间缩短。
- 主册、Omp、LLM、合集 HTML 与站点派生页已重建；LLM EPUB 的 974 条内部片段链接通过，未在实体阅读器上试读。整套 PDF/EPUB 未重建。
- `check --fast` 9 步通过（511 + 644 项测试），Ruff 与识别 CRLF 的 diff 检查通过。三章 H2 与稳定块 ID 保留；未进行真实读者试读。

### 2026-11-29 · Omp 架构与安装章

- 第 3、4 章退出 11 处文字 JPEG 引用，改为 5 张原创中文 SVG 与正文表格；导读移到章末，安装按平台分流，练习交付为命令路径、版本、活动目录记录。
- 修正命令条目数证明架构、print 成功直接归因 TUI、未指定版本的 mise 命令保证复现等说法。mise 文档链接固定到完整提交；当前 PowerShell 验收为 omp/19.3.0，与书中 18.16.0 历史记录分开。
- 5 张图手机最小有效字号约 14.6px，46 条文字无 viewBox 越界；两章打印样张 29→26 页，无纯空白文本页，仍有章末导读和大图后留白。
- 上轮打印留白的三种独立探针均未减少 25 页样张的页数，未改正式打印样式。合集 HTML 再减 3,031,092 字节，现为 69,936,764 字节；Omp 正文章剩 160 处 JPEG 引用。
- Omp 与合集 HTML、站点派生产品已重建；`check --fast` 9 步通过（511 + 644 项测试），Ruff 和 CRLF diff 检查通过。整套 PDF/EPUB 与真实读者试读未完成；详见[本轮记录](architecture-installation-20261129.md)。

### 2026-11-29 · Omp 模型接入与第一次任务

- 第 5、6 章分开模型目录、凭证来源、请求回复与修改验收；纠正所有编辑必须先 Accept 的概括，固定到 v18.16.0 工具与审批文档。没有新增模型请求或 TUI 审批实跑。
- 新增标准库 clamp 练习：五个测试基线失败，只改函数后同样五个测试通过；错误的直接返回输入实现会被拦住，模板及测试文件未改。
- 10 处文字 JPEG 引用换为 6 张原创 SVG 与正文，导读移到章末，H2 与稳定块 ID 保留。手机首段从约 808px 提前到 298px；51 条图中文字最小约 14.6px，无越界，浅色与深色均目检。
- 合集 HTML 减少 2,665,755 字节，现为 67,271,009 字节；Omp 正文章剩 150 处 JPEG 引用。两章样张 27→26 页，仍有章末回看单页和短命令跨页，正式打印样式未改。
- Omp、合集 HTML 与站点派生页已重建；check --fast 的 9 步通过（511 + 644 项测试），Ruff 与 CRLF diff 检查通过。整套 PDF/EPUB 与真实读者试读未完成；参考范围、测量和限制见[本轮记录](model-first-task-20261129.md)。

### 2026-11-29 · 打印分页与短命令连续性

- 章末回看仅收紧打印间距，保留字号、内容和来源；共享渲染器识别至多六行、600 可见字符的短代码块，打印时整体换页。长代码及含连续空行的长块继续流动。
- 新增真实 PDF 回归：短命令与回看先复现失败再修正，90 行代码完整性、超长单行、连续空行均验证。
- 11 章 A4 样张合计 118→116 页，Omp 第 5 章回看独立页消失，第 6 章三行准备命令同页；33 个屏幕组合的高度、文字与代码哈希不变。排除重复表头后打印文字计数完整。部分章末与大图留白仍在。
- Omp 整册 PDF 433 页、49 个书签、0 空白页；合集与 Omp HTML、站点派生页已重建。check --fast 9 步通过（511 + 648 项测试），Ruff 与 CRLF diff 检查通过。整套合集 PDF/EPUB 未重建；详见[本轮记录](print-flow-20261129.md)。
