# 第 2 讲温暖口播整集

本版将已确认的前三幕扩展到 21 幕。口播源文件为 `video/chapters/ch02/script-warm-full.md`，后续 18 幕的语音锚点、重点词及说明为同目录 `warm-storyboard.json`。技术依据仍是中文书稿第 2 章。旧版音视频保留在各自输出目录。

## 声音与画面

前三段正文与已确认样片一致，复用音频与词边界缓存。后续 18 段沿用 `zh-CN-YunxiNeural`，语速 `-5%`、音高 `+0Hz`，重新合成。字幕文字与服务返回的词边界核对后生成；不是强制对齐，不按字数估算时间。

21 幕总计约 14 分 21 秒。保留笔身“小电讲电路”、字形骨架书写、画框、小灯泡反应和原创轻提示音。后半段用事件接收、回填循环、条件分路、预算条、依赖替换、双会话、状态分支和日志观测点解释不同主题。写字与画框串行，字幕固定在独立区域。数字容量与运行过程均明确为教学示意。

状态图把 Continue 与 Terminal 分开；预处理不画成每轮必经的阶梯；折叠恢复优先于响应式压缩；取消已发出、实际退出和完成验收分别表达。完整列出五类事件、十种终止标识、四个 QueryDeps 入口，以及分布在第 16–17 幕的七条 Continue 路径。

## 复现

从仓库根目录运行。需要本机 Windows 字体、Pillow、numpy、OpenCV、PyAV、edge-tts，以及 PATH 中的 FFmpeg / ffprobe。沿用先前手绘版的素材许可，字库不随视频源码分发。

```powershell
python -m video.pipeline.prepare_narration video/chapters/ch02/script-warm-full.md video/ch02/out/narration-warm-full
python -m video.pipeline.synthesize_narration video/ch02/out/narration-warm-full video/ch02/out/chat-v3-full/voice --count 21 --rate=-5%
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-full --full --samples
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-full --full
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-full --verify
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-full --review
```

准备文稿与最终 MP4 均拒绝覆盖已有文件。语音缓存只有正文、参数及音频指纹一致才可复用；可在首次合成前复制已确认样片中前三段的 `scene-01` 至 `scene-03` MP3 和 JSON。`warm_episode.py` 渲染后续各幕，`chat_pilot.py` 共用音频拼接、字幕、校验和审片页。

## 交付与检查

本地输出在忽略目录 `video/ch02/out/chat-v3-full/`，包含 MP4、SRT、无提示音旁白、混音、21 幕目录、制作记录与采样图。所有输出由命令生成，不手工修改最终视频或字幕。

```powershell
python -m unittest discover -s tests -p 'test_video_*.py'
python scripts/bookctl.py check --fast
```

检查覆盖前三幕正文保持一致、各幕锚点有序、笔迹串行及停留、所有版式确定性渲染、字幕区域、完整帧解码、采样像素、音轨内容与素材指纹。

2026-12-01 本地验收：成片 860.57 秒，236 条字幕，25,817 帧完整解码，391 个画面采样通过，音轨相关系数 0.999995。浏览器验证全部 21 个章节跳转后可继续播放、旁白互斥播放；390 px 视口无横向溢出，资源链接完整，无脚本或媒体错误。测得成片综合响度 -17.29 LUFS、真峰值 -1.45 dBTP；这些是成片输入测量值，并非响度滤镜的预测输出值。89 项视频测试、Ruff 和仓库快速检查全部通过。

输出目录的 `index.html` 为预览入口，`REVIEW.md` 汇总验收证据，`chapters.txt` 和 `publication-draft.md` 提供章节时间与本地发布文案草稿。

技术通过后仍需主观审片，特别是英文术语、合成声音听感和整集节奏。是否公开发布属于后续动作，不由自动检查代替。
