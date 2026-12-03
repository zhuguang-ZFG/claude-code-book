# 02E：特效与轻电子配乐工作流

核对日期：2026-12-01。用户选择“科技感：轻电子与柔和氛围”。GitHub 连接器凭据失效，改用公开 REST 接口取得仓库信息、完整提交号与固定版本源文件。研究副本在忽略目录 `video/ch02/out/02e-fx-research/`。

## 已核对的上游方法

| 仓库 | 查询时星数 | 固定提交 | 实际阅读 |
| --- | ---: | --- | --- |
| `motion-canvas/motion-canvas` | 20,625 | `7b91435c301d530351dcf5ebb91dd139c002e405` | `packages/docs/docs/getting-started/time-events.mdx`、`packages/2d/src/lib/components/Camera.ts`、`packages/core/src/tweening/tween.ts` |
| `remotion-dev/remotion` | 76,943 | `3831a5018c0bf3e1bd0e91bf9e8067aee1e15279` | `packages/docs/docs/audio/volume.mdx`、`packages/docs/docs/transitions/presentations/fade.mdx`、`packages/transitions/src/presentations/fade.tsx` |
| `ManimCommunity/manim` | 43,179 | `637c86fd63af247eee6adde55fb9280a8e2ac422` | `manim/animation/indication.py`、`manim/scene/zoomed_scene.py` |

原文地址按 `https://github.com/<仓库>/blob/<完整提交>/<路径>` 固定。星数只记录关注度，不作为效果质量保证；API 将前后两个仓库许可标为 MIT，Remotion 返回 `NOASSERTION`，未据此认定它是 MIT。本次借鉴动作组织方法，由仓库内 Python 实现，没有复制上游实现或引入其运行时。

Motion Canvas 的时间事件把动作与讲述锚点关联；本集沿用实际配音词边界，让光点和故障圈在相应解释后出现。Manim 的 Indicate、Circumscribe、ShowPassingFlash 与局部镜头提供强调思路；本集只放大正在检查的请求或异常记录。Remotion 的 fade 与按帧音量渐变用于参考转场和自动混音的组织方式，不改变原讲解的时长。

## 本集落地

- 正常执行路线：事件光点沿节点移动，当前步骤变色；工具执行、返回和后续请求分别触发。
- 故障案例：单次红色强调圈和短提示音，定位拒绝、漏发或回执丢失；无连续闪烁。
- 请求与异常记录：短暂放大，淡出周围材料，然后返回总览；不提前显示答案。
- 幕间：短滑入与淡入；幕内进度条随讲解推进；预测和练习停顿显示轻量进度提示。
- 手写重点、署名笔和字幕保持原有区域；特效不改变实验数据或未知状态。

## 音乐与混音

`lesson_soundtrack.py` 本地合成原创的 74 BPM 轻电子氛围底乐，包括柔和和弦、稀疏合成器音符、低频节拍和少量转场提示；没有下载音乐、使用采样录音或克隆创作者声音。旋律与合成参数随代码保存，音轨可重复生成。

参考本地 `media-use/references/mixing.md` 的分轨、渐变和避让方法。旁白使用基础版相同 WAV，摘要核对；音乐在旁白期间自动降到 0.32 倍，攻击 0.18 秒、释放 0.55 秒。每幕按实际旁白 RMS 再约束，活跃旁白对背景音乐至少高 20 dB；转场音效另留独立轨。成片统一测量响度和真峰值，技术指标不代替试听。

输出保留 `narration-voice.wav`、`music-bed.wav`、`music-ducked.wav`、`effects.wav`、混音文件与摘要。增强版目录为 `video/ch02/out/vol01-02e-fx-v3/`，90 秒集中对照样片为 `fx-preview.mp4`；实际渲染与检查状态见合集制作记录。v2 首轮底乐比旁白低约 31 dB，保留其未完成输出用于追溯；v3 适度提高底乐，并保持逐幕避让约束。
