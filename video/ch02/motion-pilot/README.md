# 第 2 讲动效样片

针对连续作画过长、完成后的对象缺少动作的问题，先重剪前两幕，时长约 63 秒。
此目录保存分镜与审片模板；脚本在 `video/pipeline/whiteboard_motion/`，
输出位于已忽略的 `video/ch02/out/motion-pilot/`。

## 镜头设计

| 时间 | 视觉变化 | 讲解目的 |
| --- | --- | --- |
| 00:00 | 标题进入、心脏轻微缩放、脉冲轨迹 | 建立“Agent 的心跳”主题 |
| 00:07 | 加速手绘片段、逐项强调能力 | 缩短等待作画的时间 |
| 00:14 | 马车局部推近、脉搏流动 | 把注意力移向主循环 |
| 00:22 | 三个选项依次进入，随旁白高亮 | 为问题留出思考空间 |
| 00:34 | 答案切入、关键词下划线 | 明确 AsyncGenerator |
| 00:39 | 心跳、事件沿路径移动、UI 逐项响应 | 显示 yield 与界面更新的关系 |
| 00:48 | 示意代码与 UI 同时高亮 | 把概念连接到代码 |
| 00:57 | 暂停、恢复、取消请求状态变化 | 补充取消依赖底层 I/O 的边界 |

## 构建与验证

从仓库根目录执行，使用已有白板技能虚拟环境（Pillow、OpenCV、numpy），
并确保 `ffmpeg` 在 PATH 中。字体沿用 Windows 微软雅黑与 Consolas。

```powershell
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/render.py --samples
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/render.py
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/verify.py
```

先查看联系表，再渲染；脚本拒绝覆盖已有成片。时间均取自现有字幕，
全部视觉由帧号确定，不访问外部资源。字幕固定在下方，不随镜头缩放。
音频直接复制已确认版本的 AAC 流；不改变语速或增益。
样片使用原图和已完成的手绘片段重新剪辑，不更改原始标注与完整视频。
UI 与代码属于概念示意，不声称是 Claude Code 实际界面或逐字源码。

成片需检查完整解码、帧数、音视频时长、字幕安全区、转场和移动端播放。
现有旁白和字幕时间来自估算对齐；技术检查不能替代主观试听。
手部素材版权声明仍见 `../assets/whiteboard/LICENSE-drawing-hand.txt`。

打开同目录的 `review.html`，可在同一时间点切换样片和原手绘版。
音视频检查结果保存在输出目录的 `validation.json`；此报告只验证样片，
不代表全片的检查结果。用户随后已确认样片方向，并授权扩展到全片。

## 完整动效版

`full-storyboard.json` 保存 21 段、102 个讲解节点及其旁白时间。
`full_scenes.py` 负责各段的状态与图形，`render_full.py` 生成完整 1080p30 视频。
前两段复用已确认样片，后续加入事件分流、五阶段循环、上下文预算、
终止原因、依赖替换、会话隔离、状态分支与调试探针。

```powershell
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/render_full.py --samples
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/render_full.py
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/verify_full.py
.scratch/reference-srt-whiteboard-animation/.venv/Scripts/python.exe video/pipeline/whiteboard_motion/build_full_review.py
```

输出在 `video/ch02/out/motion-full/`。`index.html` 支持全片目录、重点镜头跳转
和同时间点的新旧对比。MP4、SRT、VTT、联系表、指纹与检查报告均留在本机。
渲染器按场景保存临时片段；源脚本、分镜、字幕和使用的素材发生变化时，
会换用新的缓存目录。完整成片已存在时拒绝覆盖。

旁白与字幕沿用原版。画面依据当前书稿补充取消、拉取链背压、内部
SystemMessage、状态共享与依赖注入的适用边界，不将示意容量当成真实测量值。
自动检查逐帧解码，并对各讲解节点及段落边界抽样比对渲染内容；音轨以
完整解码 PCM 的 SHA256 和字节数核对。完整成片仍需主观审阅。
