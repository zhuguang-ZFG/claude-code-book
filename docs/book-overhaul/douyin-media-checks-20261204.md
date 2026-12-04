# 抖音待选清单的媒体判断修复（2026-12-04）

本轮修复 `video/pipeline/douyin_inventory.py` 中的媒体误判，范围仍为本地发布准备，没有登录、上传或投稿。

## 问题与修复

- 原统计只排除缺失封面，空文件、损坏图片和摘要冲突也会计入可用封面。现在先验证图片结构，再完整解码像素；只有可解码且没有摘要冲突的封面才计入，报告同时显示尺寸与格式。
- 素材的文件读取异常原先由整条交付记录的异常处理接收，导致课程标题、缺失视频和其他素材信息一起丢失。现在在素材层记录无法读取的状态及具体错误，保留其他字段。
- 原逻辑把第一个 `codec_type=video` 的流当作视频，MP3 的内嵌封面图也符合这一条件。现在读取 ffprobe 的 `attached_pic` 标记并排除封面图，同时要求视频尺寸为正整数。
- 报告原先只显示记录时长，实测尺寸、时长、音轨和媒体错误藏在 JSON 中。现在 Markdown 表格直接显示这些信息；无音轨单独提示；文件摘要匹配与媒体可读分别统计。探测成功不等于全帧解码、试听或平台验证通过。

## 回归与真实素材核验

先增加八项回归，再运行旧实现，确认出现十二个预期断言失败（包含参数化分支）。修复后，17 项盘点测试与 6 项 CLI 入口测试共 23 项通过；Ruff 通过。

真实媒体核验包括：

- 用 FFmpeg 生成一秒、带内嵌 JPEG 封面的 MP3，确认被判定为没有视频流。
- 用上一轮一秒合成 MP4 验证 320 × 180 尺寸、时长和音轨，用新生成 PNG 验证完整图片解码。
- 构造摘要与清单一致、内容却已损坏的 MP4 和封面，确认仍分别显示媒体检测失败。两份样本摘要均匹配，但只有一份读到视频流、一份封面可解码；整条记录保留。

重新盘点实际交付目录：26 份清单无解析错误，26 份成片仍缺失，26 张封面均可解码。未恢复或重新渲染视频，历史试听和平台发布记录没有改变。

```powershell
python -X utf8 -m unittest discover -s tests -p 'test_video_douyin*.py' -v
python -m ruff check video/pipeline/douyin.py video/pipeline/douyin_inventory.py tests/test_video_douyin.py tests/test_video_douyin_inventory.py
python -X utf8 -m video.pipeline.douyin_inventory
$env:PLAYWRIGHT_NODEJS_PATH = 'C:\Program Files\nodejs\node.exe'
$env:PYTHONIOENCODING = 'utf-8'
mingw32-make check
git -c core.whitespace=cr-at-eol diff --check
```

修复前的失败记录、真实样本和报告保存在 `.scratch/douyin-inventory-fixes-20261204/`。实际待选清单位于 `video/.build/douyin-candidates/`，通过脚本生成。

最终 `make check` 九步全部通过：通用测试 721 项（跳过 1 项），构建器测试 683 项；530 份 Markdown 与 277 张 Mermaid 零错误；视频配置 15/15 通过；七项派生产品重复生成后字节一致。完整日志为 `.scratch/douyin-inventory-fixes-20261204/make-check.log`。
