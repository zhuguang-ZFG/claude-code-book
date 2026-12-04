# 窄屏阅读与开场摘要修复（2026-12-03）

本轮处理上一轮 Omp 文字校对留下的三类问题：手机表格中的命令被逐字拆开，长标题中的英文词断行，以及导读和正文重复显示同一句开场摘要。

## 修改

- 表格内代码在屏幕上按正常单词边界换行。超宽表格继续由原有的可聚焦容器承接横向滚动，不撑宽整页。打印规则保持原样。
- 480 像素及以下的屏幕把章号、章徽放在上一行，标题独占下一行。`compaction` 和 `AbortController` 在 320、390 像素测试中保持完整。
- 2026-12-04 发布检查发现 Linux 默认字体较宽，320 像素下仍会拆开 `AbortController`。手机标题改为随视窗在 24—29.6 像素间调整字号；测试增加宽字体回退场景，先复现拆词，再确认完整单词及页面宽度同时满足要求。文中截图来自原始 390 像素检查，最终跨平台结果见本次 CI。
- 导读位于章首且摘要与正文开场句一致时，把正文句子的行内内容移入导读，只显示一次。比较时忽略格式标记和悬浮解释的文字，但保留代码格式与完整术语解释。含链接、锚点、额外段落、不同内容或后续小节中的引用不合并；关闭通俗层或导读放在章末时也不合并。
- 摘要框会裁切装饰背景，因此其术语解释使用窗口底部弹层，避免桌面端弹层被摘要框裁掉。查看术语时停止摘要框的位移动画并提高显示层级，防止动画改变弹层定位或后续卡片遮住解释。键盘聚焦即可查看。

改动位于共享的 `app.py`、`render.py`、`style_screen.py`、`style_components.py`。通过现有脚本同步 `docs/sample-chapter.html`，并追加主册修订记录。章节 Markdown 没有在本轮继续改写，已有其他工作保持原状。

## 内容与视觉核对

与上一轮 Omp HTML 对照，39 个单元中有 32 处相同开场句合并到导读，其中包括第 13—16 章。逐章术语标注的内容与数量一致；除了开场句的移位和删重，其余 article 标记保持一致。报告为 `.scratch/reading-layout-20261203/content-comparison.json`。

第 13—16 章在 320、390、1280 像素及明暗配色下检查，共 24 组。页面未出现整页横向溢出，检查的正文元素未越界。留存章首和表格截图，并目视检查窄屏长标题、完整命令、桌面正文和打印页。

四章打印样张仍为 44 页，章首页为第 1、12、23、34 页。该样张用于检查文字与版面，不是完整分册的发布 PDF。

以下为上述检查留存的截图：

| 390 像素长标题 | 390 像素命令表格 |
| --- | --- |
| ![长标题独占一行，compaction 单词完整](screenshots/reading-title-390.png) | ![窄屏表格中的命令保持完整](screenshots/reading-table-390.png) |

![1280 像素页面中，摘要术语的解释显示于视窗底部](screenshots/reading-gloss-1280.png)

术语弹层另在实际 Omp 第 13 章中通过键盘聚焦检查，覆盖 390、1280 像素和正常动画设置，检查弹层上、中、下部均未被遮挡；截图与数据保存在 `visual/summary-gloss-*.png` 和 `popover-check.json`。

## 回归与构建

新增八项回归，覆盖中英文开场句、保护额外信息、代码与实体字符、术语解释保留、关闭通俗层与章末导读、手机标题、表格滚动和弹层可见性。先确认旧行为不能通过对应检查，再验证修复。另用原弹层样式复现桌面裁切，确认回归能捕捉此问题。

```powershell
python -m unittest discover -s yuyu-book/tests -p test_reading_layout.py -v
mingw32-make check
python scripts/bookctl.py build --product book --lang zh --out-dir .scratch/reading-layout-20261203/book
python scripts/bookctl.py build --product omp --lang zh --out-dir .scratch/reading-layout-20261203/omp
python scripts/bookctl.py build --product omp --check --no-plain
python scripts/bookctl.py build --product collected --check
git -c core.whitespace=cr-at-eol diff --check
```

最终 `mingw32-make check` 的九个步骤全部通过：通用测试运行 698 项（跳过 1 项），构建器测试 683 项全部通过；277 张 Mermaid 图无错误，15 章视频配置检查通过，七项生成产物重复构建后逐字节一致。视频检查只验证配置，不涉及音频、画面或成片质量。日志保存在 `.scratch/reading-layout-20261203/make-check-final-pass.log`。

主册和 Omp 中文 HTML 重建通过；关闭通俗层的 Omp 组装检查通过。十二卷合订本组装检查通过，包含 286 个单元、403 张图和 1,104 处术语标注。最终产物的 24 组页面检查与两组术语弹层检查均通过，四章打印样张仍为 44 页。

本轮没有重建完整分册 PDF、合订本 PDF 或 EPUB，也没有发布站点。生成的分册和样张保存在 `.scratch/reading-layout-20261203/`。英文分支由合成回归用例验证；当前命令行只接受中文整书构建。
