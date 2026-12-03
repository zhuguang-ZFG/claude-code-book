# 第 2 讲视频工作流选型

核对日期：2026-11-30。读取公开仓库 README，并通过 GitHub REST API 获取下列完整提交 SHA。选型针对现有 Python 动效、白板素材和 HTML 工程，不以项目星数判断成片质量。

## 可复用的项目

| 项目 | 固定参考版本 | 采用位置与当前状态 |
| --- | --- | --- |
| geeklee/srt-whiteboard-animation | `696a7243c0e6ffb6827676e539c2ca5ebae2bf6b` | 已有本地参考副本；现有手绘素材来自这条流程。继续用于需要展示结构生成过程的局部镜头 |
| geeklee/srt-vox-director | `da88703c30ccb3ff9f5449255bdbe3afc230bbb6` | 从字幕或文稿组织分镜，并为图表、代码、标签和强调动画选择呈现方式。采用“表达目标先于素材选择”的规划方法；未安装其 skill 或调用外部渲染服务 |
| heygen-com/hyperframes | `3dea0cddce46aed4e36621ce09832b3ea4c4c8e5` | HTML、CSS、JavaScript 动效渲染为视频；仓库已有 hf-remake 工程。参考可编辑时间轴与字幕组件，本轮未升级依赖或迁移整集 |
| m-bain/whisperX | `8d8e43bf3698dd1df4b011c0f1a8dd1d468ae365` | 转写及强制对齐候选，用于新录音的时间戳；本轮未安装、未下载模型，中文混合代码术语仍需实际验证 |
| remotion-dev/remotion | `89c19629321178d1c4e132a9f94565dc12cef87e` | React 视频编排、参数化组件和批量渲染的参考；本轮不引入第二套前端渲染框架。上游使用专门许可证，采用前应核对适用条款 |

源文件以 `https://github.com/<owner>/<repo>/blob/<完整 SHA>/README.md` 定位。上述 SHA 是研究快照，不代表本机已安装该版本。白板项目的安装和使用规则见本地 `.scratch/reference-srt-whiteboard-animation/SKILL.md`；已有素材的许可声明保留在素材目录。

## 本集采用的流程

口语稿 → 按场景导出配音文本 → 新录音 → 转写及对齐 → 人工核对术语 → 按声音安排画面 → 字幕与声音合成 → 自动检查与试听。

1. **文本导出已接入。** 新增 `video.pipeline.prepare_narration`，复用仓库已有 Markdown 口播解析器，导出每节正文及 SHA256。标题不进入配音，未录音的时间字段为 null；已有输出目录拒绝覆盖。
2. **前三段配音已生成。** 使用 `script-long-chat-v2.md` 的前三节合成新声音，以原文核对服务返回的词边界，并生成配套样片。文本、声音标识、参数与文件指纹记录在输出目录。其余 18 段仍待合成，整体保持“小电讲电路”身份。
3. **对齐待验证。** WhisperX 候选先在一段实际录音上验证：转写文字与稿件比较，核对中文、英文标识和数字；缺少对齐结果的词标待检查，不用字数估算伪装精确时间。记录语言、模型、版本及实际音频时长后，再扩展全片。
4. **画面按句意编排。** 参考 srt-vox-director 的分镜规划方式，先写每幕的表达目标，再选择证据与动作。白板负责结构出现；流程状态、局部代码、界面示意和日志负责说明变化。详见 `chat-v2-production.md`。字幕不随镜头缩放；时间轴以帧号或固定时间定位，保证重复渲染一致。
5. **前三幕已有独立验证。** `video.pipeline.chat_pilot --verify` 检查新版样片的完整解码、帧时间、关键画面、音轨内容与指纹。整集仍待生成；现有 `verify_full.py` 绑定 v1 的声音和画面，不能拿旧报告证明新片通过。

## 已可运行的准备命令

从仓库根目录执行：

```powershell
python -m video.pipeline.prepare_narration video/chapters/ch02/script-long-chat-v2.md video/ch02/out/narration-chat-v2
python -m unittest discover -s tests -p test_video_prepare_narration.py -v
```

第一条产生 21 份 `scene-XX.txt` 和一个 `manifest.json`。它不联网，不合成声音，也不产生字幕时间戳；重复运行时选择新的输出目录。

本轮本地验证：已导出 21 段，所有文本 SHA256 一致；4 项导出测试及 Ruff 通过。设置 `NODE_OPTIONS=--preserve-symlinks-main` 后，`python scripts/bookctl.py check --fast` 的 9 步检查通过。这些结果验证文稿准备和仓库检查，不代表配音、对齐或新成片已经验收。

## 验收标准

- 口播只讲一遍同一信息，术语旁有具体操作；不靠每句升调或固定口头禅制造“聊天感”。
- 演示中的停止请求、实际退出和资源清理可以分别辨认；示意日志明确标注。
- 新声音、字幕和画面都对应同一份文本指纹，不混用旧成片的估算时序。
- 自动检查与主观试听分别记录；没有听过的声音不标“自然”，没有渲染的新稿不标“成片完成”。
