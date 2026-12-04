# Omp 诊断说明与抖音发布入口（2026-12-04）

本轮继续对照 GitHub 修正 Omp 第 11—12 章，并按用户选择“先接入发布流程，稍后选片”安装抖音官方 CLI。没有扫码、上传媒体或提交作品。

## 书稿修正

- 第 11 章原命令只取帮助前 20 行，但仓库保存的 18.16.0 帮助中 `--no-lsp` 位于第 42 行。改为按参数名筛选，补 PowerShell 写法，并区分帮助文本核对与真实禁用验证。
- 自定义的诊断开关与默认值不同，不再被判为实验失败；验收要求读懂生效值，并用故意写错的一行确认检查覆盖。
- LSP 超时补上 `tools.maxTimeout` 限制；重命名练习先预览，再核对残留名字和相关测试。
- 第 12 章修正搜索失败解释：`provider=none` 也可能是选择器没有匹配项；最后尝试的 provider 不能代替完整错误；主动取消仍会抛出取消异常。
- 同步来源、修订记录及课程覆盖清单。两章标题、稳定块标记和图片保持一致；没有改变历史实测范围。

GitHub 连接器返回鉴权失败，随后通过公开 raw 地址成功取得 `v18.16.0` 的 [LSP 文档](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/lsp.md)与[搜索文档](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/web_search.md)全文。另通过 Context7 同版本索引读取设置的超时说明。新来源为 `sources-omp.json` 中的 `omp-diagnostics-search-18-16`，保留 18.15.0 写作基线。

下载的原文保存在 `.scratch/douyin-integration-20261204/`，SHA-256 为：

| 文件 | SHA-256 |
| --- | --- |
| `lsp.md` | `d6904307ded1206f64cd5745bdaa900b78555e408a5790571ac6e0a802df1390` |
| `web_search.md` | `2acc46b9764631b91de36249e166bdeb00d501c0776eff56a6d08273136c534f` |

本轮没有运行 Omp 的 LSP、debug 或搜索会话。帮助过滤在已保存的原文上验证。

## 抖音入口

按用户提供的[官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)，读取 PowerShell 安装器后安装 Windows amd64 **1.0.5**。安装器完成 ZIP 校验，CLI 与随包 Skill 位于工作区 `agent-tools/douyin-open-cli/`，不进入仓库；未修改用户 PATH，也未重定向凭据存储。

新增 `video/pipeline/douyin.py`，提供 `python -m video.pipeline.douyin ...` 入口。它固定选择显式路径、工作区安装或 PATH 中的命令，直接传递参数与退出码，不添加写入开关或重试。显式路径失效时直接报错。

[发布流程](../../video/series/douyin-publishing.md)记录选片、预览、扫码、账号核对、封面上传、可见范围与作品状态核验。它区分媒体 ID 和作品 ID，也区分投稿提交与实际可见。原有 B 站发布记录保持原状。

实际 CLI 检查包括版本、帮助和本地授权状态；当前安装没有正式票据。一秒蓝色合成片带静音音轨，用中文及空格路径完成发布预览，返回 `dry_run=true`、`submitted=false`。另外以明确的本地占位 ID 验证 UTF-8 JSON 参数预览，仍未提交；缺失文件测试返回 `INVALID_ARGUMENT`，入口保留退出码 1。没有用真实作品测试远端写入。

## 验证

```powershell
python -m unittest discover -s tests -p test_video_douyin.py -v
python -m ruff check video/pipeline/douyin.py tests/test_video_douyin.py
python -X utf8 video/pipeline/collection_curriculum.py
$env:PLAYWRIGHT_NODEJS_PATH = 'C:\Program Files\nodejs\node.exe'
$env:PYTHONIOENCODING = 'utf-8'
mingw32-make check
python scripts/bookctl.py build --product omp --check
git -c core.whitespace=cr-at-eol diff --check
```

6 项入口回归及静态检查通过。`make check` 的九步全部通过：通用测试运行 704 项、跳过 1 项；构建器测试 683 项通过；530 份 Markdown 和 277 张 Mermaid 零错误；中文表达检查零项；视频配置 15/15 通过；七项派生产品重复生成后字节一致。

Omp 组装检查通过，包含 39 个单元、32 张图版、49 个引用链接。未重建完整 PDF、EPUB，也未验证视频的试听、画面或抖音账号权限。日志与本地预览保存在 `.scratch/douyin-integration-20261204/`。

## 后续：交付文件盘点

用户要求继续后，新增 `video/pipeline/douyin_inventory.py`，生成本地 Markdown 和 JSON 待选清单。它兼容旧版 `output`/`video_sha256` 与新版 `delivery_hashes` 清单，逐份检查当前 MP4 和封面；文件存在时计算 SHA-256，并用 ffprobe 读取媒体信息。历史技术检查和试听记录独立列出，不自动变成当前文件的验证结果或投稿授权。

实际盘点覆盖 26 份交付记录、23 个不同单元，包含保留的旧版。26 份 MP4 全部缺失，26 份封面仍存在；原记录只有 02B 留有对应摘要的用户试听记录。报告位于 `video/.build/douyin-candidates/inventory.md` 和 `inventory.json`。没有改写历史制作状态，也没有下载平台转码视频替代原片。

新增九项盘点回归，覆盖历史成功但当前文件缺失、替换文件摘要不符、旧版与新版清单、试听范围、错误记录隔离、路径越界及媒体读取失败；连同入口测试共十五项通过。另用一秒合成 MP4 实际调用 ffprobe 与摘要盘点，确认时长、320 × 180 尺寸及音轨可读。该检查没有使用真实投稿或账号请求。

新增盘点功能后再次运行 `mingw32-make check`，九步全部通过；通用测试 713 项（跳过 1 项），构建器测试 683 项，视频配置 15/15，七项派生产品字节一致。日志为 `.scratch/douyin-integration-20261204/make-check-inventory.log`。
