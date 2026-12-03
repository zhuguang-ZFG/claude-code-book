# 第 2 讲通俗讲解版

当前口播源文件为 `video/chapters/ch02/script-plain-full.md`，分镜文字为 `video/chapters/ch02/plain-storyboard.json`，包含 21 幕。讲解从一次读文件的过程出发，先用日常话说明动作，再介绍必要的代码名；保留有助于查代码的关键标识。技术边界依据中文书稿第 2 章。

相较 `script-warm-full.md`，易懂版补充了“工具是什么”“上下文是什么”等简短解释，并用电话通知、收拾箱子、共用记录本等例子说明取消传递、容量限制和状态共享。配音沿用 `zh-CN-YunxiNeural`、`-5%` 语速、`+0Hz` 音高。字幕时间按当前配音服务返回的词边界重新生成，没有使用旧版时间戳或强制对齐。

## 第 3、13 幕的节奏调整

当前稿精简了这两幕的重复解释。第 3 幕先说取消怎样传给工具，再单独解释背压与缓冲区；保留“请求结束不等于工具退出”和独立缓冲区的容量限制。第 13 幕保留四个可替换入口、记录编号的解释、原设计注释的历史数字，以及“测试替身只接管对应入口”的边界。

2026-12-01 的本地 v5 审片版位于 `video/ch02/out/chat-v5-plain-paced-final/`。第 3、13 幕重新配音，其他 19 幕在核对文本与音频哈希后复用 v4 录音。两幕原始录音分别约 53.4 秒和 54.1 秒，整集约 18 分 43 秒。审片页附有两幕的新旧旁白对照；旧整集仍在 `chat-v4-plain-full/`。缩短时长不代表主观听感已通过。

## 重建

从仓库根目录运行，需要 FFmpeg / ffprobe、Pillow、numpy、OpenCV、PyAV、edge-tts 和本机中文字体。以下命令从零重建；如目录已存在，先换用新的输出目录名称。准备命令不会覆盖已有讲稿包，渲染命令不会覆盖同名最终 MP4。

```powershell
python -m video.pipeline.prepare_narration video/chapters/ch02/script-plain-full.md video/ch02/out/narration-plain-v5-final
python -m video.pipeline.synthesize_narration video/ch02/out/narration-plain-v5-final video/ch02/out/chat-v5-plain-paced-final/voice --count 21 --rate=-5%
python -m video.pipeline.chat_pilot video/ch02/out/chat-v5-plain-paced-final --plain
python -m video.pipeline.chat_pilot video/ch02/out/chat-v5-plain-paced-final --verify
python -m video.pipeline.chat_pilot video/ch02/out/chat-v5-plain-paced-final --review
```

从零重建会合成全部 21 段语音。若复用已有录音，必须逐段核对讲稿哈希、声音参数、引擎版本和音频哈希；改过台词的片段必须重录。程序用各段录音的词边界重新计算画面动作、重点字、字幕和章节起点。成片文件名仍沿用渲染器的 `ch02-xiaodian-plain-full-v4.mp4`，版本以输出目录和制作记录区分。

笔迹是字形骨架视觉追踪，不宣称符合规范汉字笔顺。屏幕、容量条与日志均为教学示意。

## 术语短句试听

v5 输出目录的 `terms.html` 提供 12 段上下文试听，共约 2 分 55 秒；`yield`、`return`、`QueryDeps` 和“背压”四段重点合计约 73 秒。声音直接取自最终成片，保留原速和提示音。页面附中文解释、完整讲稿、词语时间点与整片跳转，可记录意见并导出 JSON；播放不会自动标记通过。

点击“连续听 4 段重点”可按成片先后顺序播放，支持暂停、续播、停止和当前片段定位。单独播放其他片段或修改筛选、搜索时，连续模式退出。`queue-validation.json` 记录四段正常速度自然播放、切换互斥、异常处理和手机布局验证；自动播完不会替听者填写意见。

`term-review.json` 记录来源与采样区间，`term-validation.json` 记录 12 段音频与成片逐样本一致、浏览器播放与跳转、筛选、意见保存导出和手机布局检查。构建及复核脚本也保存在同一忽略目录，使用方法见该目录的 `REVIEW.md`。这些检查尚未判定发音和主观听感合格。

验收时检查全部帧可解码、画面采样一致、音轨指纹及字幕时序；浏览器检查 21 个章节、手机宽度和视频/旁白互斥播放。技术检查不能替代完整试听。需重点确认定义听起来是否自然，类比是否帮到理解，以及 19 分钟左右的整集节奏是否合适。
