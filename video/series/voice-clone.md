# 免费模型配音试听

**当前状态：已停止采用。** 2026-12-01 用户决定取消语音克隆方案。后续合集沿用现有配音方式；以下保留为实验记录，不作为继续下载、运行模型或整集换声的任务。

已完成的一句 CPU 实测生成了 3.76 秒音频，生成耗时 34.89 秒，进程总耗时 68.98 秒。Windows 记录的主推理进程峰值工作集约 5.53 GiB，系统可用内存最低约 0.81 GiB。它能运行，但本机资源余量较小。该样本未用于正式成片，也未登记试听认可。

本次按用户要求，先使用 Qwen 官方中文示例参考音频测试语音克隆。正式合集仍保留原配音；试听不代表整集已换声，也不代表用户已认可音色。

## 本地方案

- 引擎：`qwen-tts==0.1.1`，独立 Python 3.12 环境。
- 模型：`Qwen/Qwen3-TTS-12Hz-0.6B-Base`，固定修订 `5d83992436eae1d760afd27aff78a71d676296fc`。官方模型卡声明 Apache-2.0；模型权重和参考录音只存本地忽略目录。
- 本机：Ryzen 7 7735H、16 GB 内存、AMD 核显。采用 CPU 与 float32，具体速度以实际试听记录为准。
- 参考：官方示例 `clone_1.wav`，对应原文“甚至出现交易几乎停滞的情况。”用于本次流程试听；后续个人音色使用本人或已获授权的清晰录音。
- 输出：逐句原始浮点音频、拼接纯人声、实际时长与来源摘要。没有付费推理接口，也不把参考音频上传到推理服务。

官方出处：

```text
https://pypi.org/project/qwen-tts/0.1.1/
https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base/tree/5d83992436eae1d760afd27aff78a71d676296fc
https://github.com/QwenLM/Qwen3-TTS/blob/main/examples/test_model_12hz_base.py
https://qianwen-res.oss-cn-beijing.aliyuncs.com/Qwen3-TTS-Repo/clone_1.wav
```

模型文件使用固定修订的大小和 SHA-256 核对。下载可以走官方 Hugging Face 或 ModelScope，但核对标准不能随下载源变化。环境、权重和示例录音位于 `.scratch/qwen3-tts/`，不得加入 Git。

## 生成短试听

在独立环境安装 `video/pipeline/requirements-voice-clone.txt`。本机 SoX 的隔离构建生成了错误版本号；用环境内的 `setuptools==78.1.0`、`wheel==0.45.1` 执行 `pip install --no-build-isolation --no-deps sox==1.5.0` 后，再正常安装其余依赖。

从仓库根目录运行。`--output` 必须是新目录；文本 UTF-8 编码，先用短句检查音色和读音。

```powershell
$voicePython = '.scratch/qwen3-tts/venv/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $voicePython -m video.pipeline.clone_narration `
  --model .scratch/qwen3-tts/model `
  --model-revision 5d83992436eae1d760afd27aff78a71d676296fc `
  --reference .scratch/qwen3-tts/reference-official-zh.wav `
  --reference-text .scratch/qwen3-tts/reference-official-zh.txt `
  --text .scratch/qwen3-tts/audition.txt `
  --output video/ch03/out/voice-clone-official-v1
```

`clone_narration.py` 拒绝空文本、超长单句、无效参考时长、静音和非有限采样；PCM 导出必要时降幅，保留原始音频。句间停顿默认 0.3 秒，清单记录每句真实采样边界；这些是句级时间，不能冒充词级强制对齐。

## 整集换声前

先听短试听，检查“电路入门”等关键词、漏字、重复和停顿。确认音色后，再逐句重做完整配音、字幕、分镜触发和背景音乐避让。现有 v2 笔绘版会保留，不把新声音硬塞进旧时间轴。
