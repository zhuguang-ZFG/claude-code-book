# 第 2 章白板动画素材

`agent-harness-ch02/` 包含 21 张线稿和同名 `.annotation.json`。
字幕、绘制顺序和时间来自已确认的分镜。每幕结束保留 500 毫秒。

`drawing-hand-xiaodian.png` 是项目使用的透明手部素材，笔身文字为
“小电讲电路”。尺寸为 1069 × 1472，保留原始透明通道和笔尖位置。
渲染时显式传入此文件，避免误用参考技能中未经定制的默认素材。

手部素材改编自 `geeklee/srt-whiteboard-animation` 的
`assets/drawing-hand.png`，固定版本为
`696a7243c0e6ffb6827676e539c2ca5ebae2bf6b`。
上游源码：`https://github.com/geeklee/srt-whiteboard-animation`。
原始素材的 MIT 许可证和作者声明保留在 `LICENSE-drawing-hand.txt`。
笔身文字更换不改变上游版权归属。

## 渲染参数

使用参考技能的 `scripts/render_stream_whiteboard.py`，参数为
`--ink-path skeleton --cap-long-edge 1920 --fps 30`，上色方式为默认的
`contour-wipe`。输出应为 1920 × 1080、30 fps 的 H.264 MP4。
源线稿为 1600 × 900；全高清输出会放大源图，并不增加源图细节。

单幕视频是无旁白的视觉素材，合并、配音和字幕对齐属于后续步骤。
生成的 MP4 不提交到 Git。进入渲染前，确认最新的标注和时间安排；
标注或手部素材改变后，旧视频必须重建。

## 旁白字幕审片版

`ch02-whiteboard-xiaodian-narrated-v1.mp4` 为 21 幕合并后的旁白字幕版，
时长约 10 分 37.1 秒。字幕直接嵌入画面，同名 `.srt`、`.vtt` 可单独使用。
沿用现有旁白，修复英文术语断词，在静音位置补入场景停顿，并统一响度、
限制音频峰值。画面左上角增加场景编号和标题。

字幕基于现有估算时间轴做场景校准，尚未逐词强制对齐；发布前需试听确认。
本地审片入口为 `.scratch/video-quality-20261130/narrated-review/index.html`，
同目录保存音视频检查、场景对齐和浏览器播放报告。
