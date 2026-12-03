# 第 2 讲画面丰富度改进

核对日期：2026-12-01。GitHub 连接器返回凭据错误，改用公开 REST API 核对仓库星数、提交和许可标识，并读取固定提交的 README。星数仅记录关注度；效果是否适合本集，依据讲解内容判断。

| 仓库 | 查询时星数 | 固定提交 |
| --- | ---: | --- |
| `motion-canvas/motion-canvas` | 20,617 | `7b91435c301d530351dcf5ebb91dd139c002e405` |
| `ManimCommunity/manim` | 43,174 | `637c86fd63af247eee6adde55fb9280a8e2ac422` |
| `remotion-dev/remotion` | 76,885 | `5dc79e68e4d0e7d900b20fab35bc8c5497ccf475` |
| `heygen-com/hyperframes` | 93,537 | `571d5c164bc85cdd5fe360cfcc74f2de0e509af1` |

来源：`https://api.github.com/repos/<owner>/<repo>`、`https://api.github.com/repos/<owner>/<repo>/commits/<default_branch>`。README 固定为 `https://github.com/<owner>/<repo>/blob/<上述完整 SHA>/README.md`。本地研究副本保存在忽略目录 `video/ch02/out/visual-research-20261201/`。

## 采用方式

Motion Canvas 的说明强调解说与矢量动画同步，本集把动作起点绑定到现有录音的词边界。Manim 的入门示例展示对象创建、变形和退出，本集据此让文件、信号和可替换模块在镜头中连续变化。这里借鉴组织方式，图形和动画由本仓库自行实现；没有下载或执行上游代码，也没有引入新的运行时依赖。

现有 `srt-whiteboard-animation` 流程接入的署名笔、字形骨架落笔和小灯泡继续使用。此次沿用已有画笔素材与署名，不重新标注外部图片。字幕与片头署名不跟随局部对象移动。

## 四幕落实

| 幕 | 新的画面动作 | 需要保留的解释边界 |
| --- | --- | --- |
| 1 | 界面停止后，文件读取示意仍在运行；电话与信号传递说明为什么要检查工具 | 发出请求不能当作工具已退出 |
| 2 | 文件内容、进度消息和取下一条的请求沿不同路径移动；生成器在交出消息后等待 | yield 交付事件不自动保存历史 |
| 3 | 通知抵达、工具响应、文件收尾分步出现；后半幕切到等待链与独立日志缓冲 | 背压只限制当前链；独立缓冲另设容量控制 |
| 13 | 四个测试模块依次进入接口；把外部文件、日志留在替换范围之外 | 替换入口不等于隔离所有副作用 |

四幕沿用 v5 旁白与词边界，单独生成同声新旧对照样片，供十二卷合集重新分课时复用。第 13 幕单独标为进阶测试；本轮不把包含多个难度层次的旧整集直接当成入门课程。所有动作由幕内时间确定，支持乱序抽帧；验证覆盖状态边界、画笔时序、字幕安全区、全帧解码、音轨和浏览器播放。自动检查不替代整片的主观试听。

实现：`video/pipeline/visual_episode.py`；制作与验证：`video/pipeline/visual_showcase.py`；同声对照页面：`video/ch02/out/collection-visual-v6/index.html`。科普创作者的讲解方法及证据范围见 `video/series/creator-methods.md`。完整课程状态以分集交付记录为准。
