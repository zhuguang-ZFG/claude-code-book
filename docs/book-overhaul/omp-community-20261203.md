# Omp 第 17—20 章：社区线索与固定版本校对（2026-12-03）

本轮继续修改模型角色、魔法关键词、Skills 与 MCP 四章。正文与图注共调整 94 行，减少反复比喻、训诫式提醒和绝对化判断；同时核对了读者照着操作时可能遇到的歧义。四章导读、章末按语和视频备课清单中的内容哈希同步更新。

## 资料如何使用

先用社区报告寻找容易误解的地方，再到书稿固定版本的文档与源码核对。社区提出的功能请求不当作已实现功能，报告中的现象不推广到所有环境。没有升级本书的版本基线，也没有重新执行历史 Omp 命令、发出模型请求或启动 MCP 服务器。

GitHub 的 `v18.15.0` 标签解析到完整提交 `3fedf8d53267e32a6d7521ce725fdcc4a36fdc67`。原来源登记把二进制版本表示 `omp/18.15.0` 当作 Git 标签；此次改为实际标签与完整提交，历史本机验证仍标作 18.16.0。以下行为说明均以该固定提交为依据。

| 资料 | 核对内容与采用范围 |
| --- | --- |
| [模型文档](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/models.md#role-aliases-and-settings) | 模型定义与角色映射分别写入什么配置。模型比较入口另与仓库保存的 18.16.0 CLI 帮助对照。 |
| [关键词文档](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/magic-keywords.md#configuration) | 全局和单词开关与静态高亮的区别；不能凭高亮或回答长短证明 notice 已注入。 |
| [Skills 文档](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/skills.md) | 元数据、严格字段校验和隐藏技能的边界；隐藏与禁用分开说明。 |
| [MCP 加载源码](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/packages/coding-agent/src/mcp/config.ts#L103-L144)与[配置文档](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/mcp-config.md) | 项目来源过滤、强制启用与禁用优先级、profile 范围和设置写入位置。源码优先于设置项的简短说明。 |
| [Filesystem server 文档](https://github.com/modelcontextprotocol/servers/blob/cd1ff881a2fa301ee26c4e8f4bd6db44e1798bfb/src/filesystem/README.md) | 目录访问范围不等于只读权限。正文没有引入该服务新版本的参数或协议行为。 |
| [Humanizer v3.0.0](https://github.com/blader/humanizer/blob/9862685f575c65a8247f90369951df1b3416e3d6/SKILL.md) | 参考其对空泛对比、模板化节奏和事实保留的编辑约束；实际编辑按本地 humanizer-zh 的中文规则执行。不以检测分数评价文本。 |

## 社区报告带来的检查重点

| 讨论 | 采纳的检查重点 |
| --- | --- |
| [#19573：MCP 发现缺少排他允许列表](https://github.com/can1357/oh-my-pi/issues/19573)，2026-11-17，报告环境为 18.16.0/macOS | 核对 `enabledServers` 是否排除其他服务器。固定源码表明它只强制启用同名条目。报告对 profile 的观察与固定文档存在差异，因此正文明确文档依据和未实测状态，不保证换 profile 就能隔离全部来源。 |
| [#19708：希望添加仅当前会话的 MCP 开关](https://github.com/can1357/oh-my-pi/issues/19708)，2026-11-18 | 测试和回滚需记录写入的文件与作用域；不把临时操作默认当作不落盘，也不把提议的参数写成可用命令。 |
| [#17568：混合插件的技能字段兼容](https://github.com/can1357/oh-my-pi/issues/17568)，2026-10-31 | 分清宽松扫描器与严格 Agent Plugins 校验；字段被保存不表示相应行为得到支持。 |
| [#21279：希望隐藏技能但保留手动调用](https://github.com/can1357/oh-my-pi/issues/21279)，2026-12-01，报告环境为 19.4.0 | 促使回查旧版本的隐藏语义；只采用固定版本已有的隐藏与手动调用区别，不加入报告提议的新扩展 API。 |
| [#21040：19.3.0 的外部用户技能发现变化](https://github.com/can1357/oh-my-pi/issues/21040)，2026-11-29 | 记作版本漂移线索，未将其报告的发现规则套入 18.15.0 书稿。 |

联网读取时，GitHub 连接器返回凭据错误，改用公开 GitHub 接口与原始文件完成核对。社区原始响应与上游文件快照保存在 `.scratch/prose-community-20261203/research/`。

## 实际修改

- 第 17 章：将“插座表”“升舱”等比喻换成角色、模型与配置层的具体关系；删除用 smol 角色覆盖来比较主对话模型的错误示例，改为说明主对话模型选择入口。候选搜索有结果不再等同于整张角色表都有效。
- 第 18 章：导读不再把未验证的 vibe 当成可用入口，也不再把关键词触发写成权限放行。区分静态高亮、指令注入和审批；交互练习改用无破坏性的输出命令，并要求记录和恢复设置。
- 第 19 章：删除“描述写好就一定被调用”的暗示；明确 globs、alwaysApply 是元数据，隐藏技能仍可读取，手动调用另受技能命令开关控制。保留项目技能在历史 shell 验证中读取失败、原因未确认的记录。
- 第 20 章：纠正项目加载开关只管根目录 fallback 文件的说法，并同步 Mermaid 标签；明确 enabledServers 不是排他列表。连通验收增加最小调用，测试后恢复设置；不再把 filesystem 示例或目录白名单称作只读保证。

## 结构与验证

与修改前快照逐项比较，四章标题、稳定块标记、非 Mermaid 代码块、图片引用、既有链接目标及总行数保持一致。章节行数分别为 161、162、185、171。新增五个固定提交链接；第 20 章 Mermaid 仅修正两处说明标签。两处行内示例修正及配置名格式调整在 `structure-audit.json` 中逐项登记。

```powershell
python -X utf8 .scratch/prose-community-20261203/verify_structure.py
mingw32-make check
python scripts/bookctl.py build --product omp --lang zh --out-dir .scratch/prose-community-20261203/omp
python -X utf8 .scratch/prose-community-20261203/verify_visual.py
python -X utf8 video/pipeline/collection_curriculum.py --check
git -c core.whitespace=cr-at-eol diff --check
```

完整检查九个步骤通过：通用测试运行 698 项，跳过 1 项；构建器测试 683 项通过；277 张 Mermaid 图零错误，明白话检查零问题，视频配置 15/15 通过，七项生成产物重复构建后字节一致。视频检查只验证配置，不验证成片。初次分册构建发现两条按语未提及登记术语，以及一条按语超过长度限制，已改正文案，未放宽校验规则。

Omp 中文 HTML 构建通过，包含 39 个单元、32 张插图与 25 个引用链接。第 17—20 章在 320、390、1280 像素和明暗配色下共检查 24 组，未发现整页横向溢出或所检查正文元素越界。四章打印样张为 44 页，章首页为第 1、12、22、33 页；抽查了手机章首、表格和打印页。

最终产物、截图、结构报告和日志保存在 `.scratch/prose-community-20261203/`。本轮未重建完整 Omp PDF、合订本或 EPUB，也未发布站点。Omp 目前只有中文稿；保留原有版本边界与未验证标记，不把文档核对写成运行验证。
