# Omp 第 4—7 章：安装验收与会话恢复（2026-12-04）

本轮精修安装、模型接入、首次任务与会话管理四章，减少重复比喻、训诫和没有依据的效果比较。保留标题、代码示例、稳定块标记及历史验证记录，并修正正文与章末提示之间的矛盾。

## 来源与采用范围

通过 Context7 的 `/can1357/oh-my-pi/v18.16.0` 索引读取 GitHub 官方文档的相关段落，未直接取得完整上游文件。公开网页检索没有返回可用正文。来源登记为 `sources-omp.json` 的 `omp-onboarding-18-16`，保留固定标签，不推断未知提交号。

| 固定版本来源 | 本轮采用的说明 |
| --- | --- |
| [模型配置](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/models.md)与[供应商](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/providers.md) | 模型定义和角色选择分属不同文件；作为密钥名称的环境变量缺失或为空时，名称本身会被当作密钥。 |
| [设置](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/settings.md) | 默认 profile 可重定位 agent 目录；命名 profile 使用自己的目录，查询时也需选择同一 profile。 |
| [会话操作](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/session-operations-export-share-fork-resume.md)与[CLI](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/cli-reference.md) | 已保存模型无法恢复且策略禁止替换时，隐式交互恢复会警告后新开会话；显式恢复在同样条件下失败。restore 还会继续进程异常终止时未完成的工作。 |

编辑方法沿用本地 `humanizer-zh`，以及此前读取的 [Humanizer v3.0.0](https://github.com/blader/humanizer/blob/9862685f575c65a8247f90369951df1b3416e3d6/SKILL.md)：保留事实、条件和确定程度，只处理妨碍理解的表达。不用 AI 检测分数评价书稿，也不将写作项目作为 Omp 行为的证据。

本轮不更新 18.15.0 写作基线。18.16.0 历史本机记录保持原日期；新增结论来自文档核对，没有运行模型请求、TUI 恢复失败、会话分叉或协作分享。两次文档查询的原始返回保存在 `.scratch/prose-onboarding-20261204/research-0.json` 与 `research-1.json`。

## 修改范围

- 第 4 章明确安装记录应包含路径和版本，精简重复验收说明；脚本的版本参数限定为二进制安装路径。
- 第 5 章补清环境变量缺失时的字面密钥行为，保持模型列表与请求验证的区别。
- 第 6 章围绕实际路径、文件差异和同一组测试组织验收；删除“换更贵模型不如这些动作”等无测量依据的比较。
- 第 7 章区分显式与隐式恢复，修正按默认目录查找会话的练习，补 PowerShell 查看方式，强调目录存在不等于当前会话已保存。
- 同步导读、四章按语、来源及修订记录。第 6 章按语改为练习验收，去掉与正文冲突的 print mode 建议；第 5 章按语纠正 `modelRoles` 大小写。

## 验证记录

与本轮编辑前快照相比，四章共替换 68 行，分别为 13、14、19、22 行；行数保持 377、324、258、287。标题、稳定块标记、全部代码块（含 Mermaid）、图片及既有链接保持完整。第 5、7 章各新增一个固定版本文档链接；第 7 章新增 profile 查询与 PowerShell 行数查看示例，替换一处重复的默认目录查询说明。其余三章行内代码内容及数量不变。

第 6 章练习在临时副本中复验：初始收集到 5 项测试，因未实现函数而失败，退出码 1；仅补齐函数体后，同样 5 项测试通过，退出码 0。测试文件逐字节一致，原始模板仍保留未实现状态。两条 `git diff --no-index` 的退出码分别为 1（函数有差异）和 0（测试无差异）。PowerShell 行数示例用含空格路径的两行模拟文件验证，未读取真实会话。

Windows 浏览器检查沿用进程级环境配置：

```powershell
$env:PLAYWRIGHT_NODEJS_PATH = 'C:\Program Files\nodejs\node.exe'
$env:PYTHONIOENCODING = 'utf-8'
python -X utf8 .scratch/prose-onboarding-20261204/verify_structure.py
python -X utf8 video/pipeline/collection_curriculum.py --check
mingw32-make check
python scripts/bookctl.py build --product omp --lang zh --out-dir .scratch/prose-onboarding-20261204/edition
python -X utf8 .scratch/prose-onboarding-20261204/verify_visual.py
```

首轮检查发现第 7 章有一句超过中文表达检查预算，已拆开条件和处理结果；HTML 首次构建发现按语长度与术语约束未满足，已修正文案。没有放宽检查规则。最终 `mingw32-make check` 九步全部通过：两套测试分别运行 698 项（跳过 1 项）和 683 项，均通过；内容检查覆盖 530 份 Markdown 和 277 张 Mermaid，零错误，中文表达检查为零项。视频配置 15/15 通过，七项派生产品重复构建后字节一致。视频检查未验证音频、画面和成片质量。

Omp 中文 HTML 构建成功，52,479,583 字节，包含 39 个单元、32 张图版和 48 个引用链接。第 4—7 章在 320、390、1280 像素宽度及明暗配色下共检查 24 组，未发现整页横向溢出或所检查正文元素越界。目视抽查手机明暗章首、桌面表格和打印章首。

四章打印样张为 54 页，章首页为第 1、16、29、41 页，没有空文本页。屏幕和打印检查报告位于 `.scratch/prose-onboarding-20261204/visual/report.json`。完整分册 PDF、合订本与 EPUB 未在本轮重建，未发布站点。

课程清单只更新四章哈希和导读副本，制作状态保持不变。临时快照、检查日志和产物统一保存在 `.scratch/prose-onboarding-20261204/`，未手改发布目录。
