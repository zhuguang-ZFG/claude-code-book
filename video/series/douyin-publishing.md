# 抖音官方 CLI 投稿流程

视频制作完成后，用 `douyin-open-cli` 上传和投稿。仓库入口是 `python -m video.pipeline.douyin`，后面的参数直接交给官方 CLI。它保留标准输入、JSON 输出和退出码，不自动加 `--yes`，不重试请求，也不改变登录凭据目录。

所有命令从仓库根目录执行。当前仅接入流程，待用户选片；尚未扫码、上传或投稿。已有制作记录中的“published”或 B 站链接不能证明作品已在抖音发布。

## 安装与版本

按[官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)安装。2026-12-04 在 Windows amd64 安装并核对 CLI **1.0.5**；安装器校验了版本化 ZIP 的 SHA-256。官方随包 Skill 仍称其为实验性客户端，接口可用性取决于服务端、应用权限和用户授权。

本工作区的安装位置：

- 可执行文件：工作区 `agent-tools/douyin-open-cli/bin/douyin-open-cli.exe`。
- 官方 Skill：工作区 `agent-tools/douyin-open-cli/skills/douyin-open-cli/SKILL.md`。
- 官方投稿说明：同一 Skill 下的 `references/video/publish.md`；认证说明为 `references/auth.md`。

入口依次选择 `DOUYIN_OPEN_CLI_BIN` 指定的文件、工作区上述安装、`PATH` 中的命令。显式路径无效时直接报错，不换到另一份安装。安装包、凭据与 Skill 不加入书稿仓库。

```powershell
python -m video.pipeline.douyin --version
python -m video.pipeline.douyin video publish --help
python -m video.pipeline.douyin auth status
```

其他机器可按官方指南安装到 PATH，或在 PowerShell 指定 `$env:DOUYIN_OPEN_CLI_BIN = 'C:\完整路径\douyin-open-cli.exe'`。macOS/Linux 使用 `export DOUYIN_OPEN_CLI_BIN='/absolute/path/douyin-open-cli'`。一个任务固定使用同一份安装。Windows 更新时重跑官方安装脚本，使用原来的 `-BinDir`、`-SkillsDir` 和 `-Force`。

## 选片与授权

从单集交付目录选定完整成片或短片，按该集制作记录完成试听与画面复核；不能因为找到 MP4 就认定它可发布。记录实际文件、大小、时长、封面、完整文案与话题、可见范围。下面的路径和文案是待替换示例。

选片前先盘点本地交付目录：

```powershell
python -m video.pipeline.douyin_inventory
```

报告写入 `video/.build/douyin-candidates/inventory.md` 和 `inventory.json`，检查各版清单对应的成片、封面、SHA-256 和试听记录。成片存在时用 `ffprobe` 读取实际时长、尺寸和音轨。历史技术检查与当前文件状态分开显示，旧版试听不会沿用到不同摘要的新文件；所有版本均保留供选择，不自动选择最新目录。命令只读取本地素材，不登录或请求抖音。

表格同时显示记录时长与当前媒体信息。带内嵌封面图的纯音频不算视频；没有音轨的成片会单独提示。封面必须能完整解码，空文件、损坏图片和摘要冲突不计入可用封面。单个素材无法读取时保留该课程及其他素材的信息，并列出原因。摘要匹配不能证明媒体可播放，检测可读也不能证明平台接受格式或画面、声音质量合格。

2026-12-04 盘点发现 26 份交付记录对应的 MP4 均已缺失，26 份封面仍在。它们的历史时长与技术报告继续保留，但当前不能用于上传。恢复原始文件后重跑盘点；若重新渲染得到不同摘要，需按该集流程重新验证。命令完成表示盘点完成，不表示可以投稿。

```powershell
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height -of json '实际成片.mp4'
Get-FileHash -Algorithm SHA256 -LiteralPath '实际成片.mp4'
python -m video.pipeline.douyin video publish --file '实际成片.mp4' --title '待确认的完整文案 #话题' --dry-run
```

`--dry-run` 只做本地预览，不上传媒体，也不能验证账号权限或服务端是否接受参数。CLI 的常规版本检查仍可能访问网络。上面快捷参数的预览没有指定封面与可见范围，不能替代下面的最终投稿请求。

选片后再授权；有效登录可复用。Windows 默认凭据由官方 CLI 使用注册表与 DPAPI 管理，不为本流程另设明文认证目录。

```powershell
python -m video.pipeline.douyin auth login --begin
# 在当前对话中展示返回的 qr_image_path 图片；用户扫码确认后检查同一流程。
python -m video.pipeline.douyin auth login --complete
python -m video.pipeline.douyin user profile
```

Agent 展示二维码与处理 pending 时遵循官方认证说明。登录会申请本版全部默认权限，不限于视频投稿；扫码界面供用户核对。pending 表示仍在等待，不能报告登录成功。

## 确认后上传与投稿

先向用户展示实际成片、目标账号、完整文案、封面、可见范围和已知重复情况。用户确认同一方案后执行上传与投稿；本轮“先接入流程”的选择不包含这些写入操作。

```powershell
python -m video.pipeline.douyin video upload --file '已确认的成片.mp4' --yes
# 仅在用户选了自定义封面时执行。
python -m video.pipeline.douyin video upload-image --file '已确认的封面.png' --yes
```

保存真实返回的媒体 `video_id`；它还不是发布后的作品 ID。封面上传返回 `image_id`。任何一步失败或结果不明确，先核实结果并保留已有 ID，不自动重传。

在 `.scratch/douyin/` 保存无 BOM 的 UTF-8 `publish.json`，将真实 ID 与已确认文案填入。以下是字段示例，不能原样提交：

```json
{
  "video_id": "替换为上传返回的媒体ID",
  "text": "替换为已确认的完整文案 #话题",
  "custom_cover_image_url": "替换为封面上传返回的image_id",
  "private_status": 0,
  "publish_way": 0
}
```

`private_status` 的 `0`、`1`、`2` 分别代表全部人、自己、好友可见，按已确认方案填写。`publish_way: 0` 表示普通视频。`custom_cover_image_url` 只能填上传返回的 image_id，不能填本地图片路径或普通 URL；没有自定义封面时删除它，如需指定视频帧则使用以秒计的 `cover_tsp`。PowerShell 5.1 的 `Set-Content -Encoding UTF8` 会带 BOM，可用 `[IO.File]::WriteAllText($path, $json, [Text.UTF8Encoding]::new($false))` 写入。

```powershell
python -m video.pipeline.douyin video publish --data '@.scratch/douyin/publish.json' --dry-run
python -m video.pipeline.douyin video publish --data '@.scratch/douyin/publish.json' --yes
python -m video.pipeline.douyin video list --count 10
```

投稿返回后记录真实作品 ID、审核和可见状态。只有提交得到确认时才记为“投稿已提交”，查询证明可见后再记“已发布”。超时或结果不明时先查作品列表及错误详情，不重复运行 `--yes`。发布记录按平台保存，不能覆盖现有 B 站状态；含账号信息的原始响应留在本地 `.scratch/`，不要写入课程覆盖清单。

## 本地验证

```powershell
python -m unittest discover -s tests -p 'test_video_douyin*.py' -v
```

回归检查覆盖中文及空格参数、JSON 文件参数、固定安装选择、错误退出码、不重复写入，以及盘点中的缺失文件、摘要冲突、损坏封面、文件读取失败和音频封面误识别。实际 CLI 验证使用一秒合成 MP4 和 `--dry-run`，不代表真实账号授权、平台受理或公开视频验证。
