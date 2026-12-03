# 口语版前三幕样片

输入为 `video/chapters/ch02/script-long-chat-v2.md` 的前三节。沿用 Python/Pillow/FFmpeg 渲染管线。初版位于 `out/chat-v2-pilot/`；恢复手绘并增加写字的版本位于 `out/chat-v2-handdrawn/`，复用前三段录音和字幕时间。原版不覆盖。

## 配音与时间

使用现有 edge-tts 7.3.1，中文声音 `zh-CN-YunxiNeural`、语速 `-3%`、音高 `+0Hz`。这是合成声音，不是“小电讲电路”的真人录音，也不模仿指定真人音色。

配音按场景生成。字幕从服务返回的 WordBoundary 时间取得，并按原稿还原标点和空格；文字不一致、时间越界或重叠时停止，不按字数猜时间。服务时间边界没有经过独立强制对齐，英文术语仍需试听。

每段声音补静音至整帧边界，另留约 0.4 秒间隔；拼接后统一响度。按钮与事件配原创衰减正弦提示音，保留不含提示音的旁白轨供比较。没有背景音乐。

## 画面

1. 界面与后台分屏，点击后显示“退出待确认”。
2. 代码高亮、事件卡移动和下一次拉取分别对应语音锚点。
3. 取消信号沿调用链传递，响应之后才显示清理退出；切到背压时，独立缓冲区仍可增加。

所有界面、代码和容量均标为示意。身份固定为“小电讲电路”。手绘版复用已确认的同名笔身素材，先画面板轮廓，再显现内容；讲到重点时落笔写字、圈注和连线，保留按钮、事件及取消信号动画。笔和手部避开标题及字幕区。

重点词包括“停止 ≠ 退出”“异步生成器”“交出事件”“继续执行”“取消信号”“背压有范围”。采用本机楷体字形的骨架追踪，逐字累积墨迹，笔尖沿当前笔迹移动；这是书写视觉效果，不是规范汉字笔顺教学。长代码和字幕保持排版文字。

骨架算法摘自 MIT 许可的 `geeklee/srt-whiteboard-animation`，固定提交 `696a7243c0e6ffb6827676e539c2ca5ebae2bf6b`，见 `video/pipeline/whiteboard_strokes.py` 中的来源及完整许可。笔素材许可保留在 `video/ch02/assets/whiteboard/LICENSE-drawing-hand.txt`。楷体使用本机字体，不分发字体文件。

## 复现

从仓库根目录运行，确保 Pillow、numpy、PyAV、edge-tts 及 FFmpeg/ffprobe 可用。手绘版另需 OpenCV 和 `C:/Windows/Fonts/simkai.ttf`；基础版使用本机微软雅黑与 Consolas。

```powershell
python -m video.pipeline.synthesize_narration video/ch02/out/narration-chat-v2 video/ch02/out/chat-v2-pilot/voice --count 3
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-pilot --samples
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-pilot
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-pilot --verify
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-pilot --review
```

首条会把配音正文交给所选的在线语音服务。音频及参数指纹一致时复用缓存，不重复请求；参数或原稿变化时，选择新输出目录。成片已存在时拒绝覆盖。

验证检查完整解码、每帧时间、21 个关键画面的像素差异、尺寸、音画长度、音频内容相关性及文件指纹。最终需在 `index.html` 试听，技术通过不代表主观声音验收。

## 手绘与写字版本

使用新目录，复制现有 `voice/` 即可，不重复合成配音：

```powershell
New-Item -ItemType Directory video/ch02/out/chat-v2-handdrawn
Copy-Item video/ch02/out/chat-v2-pilot/voice video/ch02/out/chat-v2-handdrawn/voice -Recurse
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-handdrawn --handdrawn --samples
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-handdrawn --handdrawn
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-handdrawn --verify
python -m video.pipeline.chat_pilot video/ch02/out/chat-v2-handdrawn --review
python -m unittest discover -s tests -p test_video_handdraw_overlay.py -v
```

手绘版采样增加到 64 个时间点，包含落笔中段与后段。制作记录保存笔素材、楷体及笔迹模块指纹；验证时一并核对。未带 `--handdrawn` 的初版仍按原画面渲染。

## 更活泼、语气更温暖的版本

`video/chapters/ch02/script-warm-pilot.md` 是前三幕的独立改写。保留取消、清理及背压的技术边界，用“咱们先别急”“名字先不用急着记”等衔接陪观众看具体动作。采用同一 `zh-CN-YunxiNeural` 男声、`-5%` 语速与自然音高；实际听感仍需试听，不把语速参数当作温暖程度的证明。

`--lively` 自动包含手绘与写字，并增加原创小灯泡表情、有限时长的抬手反应、卡片缓动和回弹、信号拖尾、缓冲块入列弹跳，以及落笔后的短划线。动画以新配音的词边界定位，字幕和页脚不参与运动。所有动作由时间确定，拖动播放位置不会改变同一帧。

```powershell
python -m video.pipeline.prepare_narration video/chapters/ch02/script-warm-pilot.md video/ch02/out/narration-warm-pilot
python -m video.pipeline.synthesize_narration video/ch02/out/narration-warm-pilot video/ch02/out/chat-v3-lively/voice --count 3 --rate=-5%
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-lively --lively --samples
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-lively --lively
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-lively --verify
python -m video.pipeline.chat_pilot video/ch02/out/chat-v3-lively --review
```

本版另录三段声音，不复用旧音频时间。输出约 145.13 秒、44 条字幕，采样包含 93 个时间点。完成后在独立目录审片，与上一版比较；只覆盖前三幕的制作范围。
