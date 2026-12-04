# Omp 第 21—24 章：工具、扩展、配置与代码库接手（2026-12-03）

本轮继续精修第 21—24 章，共调整 102 行正文和图注。重点是区分入口检查与运行证据，避免把本机生效值称作默认值，并把钩子、扩展和陌生项目的验证步骤写具体。

## 固定版本资料

Omp 写作钉 `v18.15.0` 对应完整 Git 提交 `3fedf8d53267e32a6d7521ce725fdcc4a36fdc67`。原有本机 `v18.16.0` 结果仍是历史记录，本轮没有重新运行这些 Omp 命令。

| 资料 | 用途 |
| --- | --- |
| [custom tools](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/custom-tools.md) 与 [hooks](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/hooks.md) | 核对工厂契约、参数校验、钩子事件和执行顺序。 |
| [extension loading](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/extension-loading.md) | 核对自动发现目录、插件入口、显式加载与扩展运行方式。 |
| [settings](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/settings.md) | 核对配置优先级、有效值、重置、profile 与角色保存位置。 |
| [CLI reference](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/cli-reference.md) | 区分活动 agent 配置目录与 shell 工作目录。 |
| [npm `test` 文档](https://github.com/npm/cli/blob/0469c5ebec7d4998f957d7c69702796af6797c57/docs/lib/content/commands/npm-test.md) 与 [lifecycle 文档](https://github.com/npm/cli/blob/0469c5ebec7d4998f957d7c69702796af6797c57/docs/lib/content/using-npm/scripts.md) | 确认 `npm test` 执行包中定义的脚本，并可能运行 `pretest`、`posttest`；是否只列用例取决于具体 runner。 |

固定版本文档快照保存在 `.scratch/prose-extensions-20261203/research/`。本轮没有把其他版本或社区讨论写成该版本的运行结果。

## 修改范围

- 第 21 章：区分工具已发现、已注册、当前可用和模型已调用；修正文件系统 custom tool 与扩展工厂的关系。分开说明钩子执行前拒绝和执行后处理；说明拒绝后不会继续走审批。帮助中存在相关旗标不等于 hook 已经加载。
- 第 22 章：说明项目扩展在宿主进程内执行；`--no-extensions` 仍允许显式 `-e` / `--hook` 路径。profile 只切换用户配置目录，不能代替项目代码检查。排查扩展时先看发现来源和加载日志。
- 第 23 章：说明 `omp config get` 返回当前生效值，不是内置默认值；`reset` 删除全局键后会采用其他层或默认值。项目配置示例改为嵌套 YAML；检查配置覆盖时先记录原值和来源。
- 第 24 章：分别记录命令运行、代码追踪和架构结论的证据。上下文自动发现需检查来源。`npm test -- --list` 仍会运行项目定义的测试脚本，不能一概说成只读。`omp config path` 查看活动配置目录，不是仓库目录。

## 结构与验证

结构脚本逐项比较修改前快照。四章标题、稳定块标记、代码块、图片引用、既有链接和总行数保持一致，各章行数仍为 167、148、169、247。行内代码变更和新增来源链接记录在 `.scratch/prose-extensions-20261203/structure-audit.json`。

```powershell
python -X utf8 .scratch/prose-extensions-20261203/verify_structure.py
python scripts/bookctl.py build --product omp --lang zh --out-dir .scratch/prose-extensions-20261203/omp
python -X utf8 .scratch/prose-extensions-20261203/verify_visual.py
mingw32-make check
python scripts/check_book.py
python -X utf8 scripts/check_omp_plain.py --strict
python -X utf8 video/pipeline/collection_curriculum.py --check
git -c core.whitespace=cr-at-eol diff --check
```

中文 Omp HTML 构建通过，包含 39 个单元、32 张插图与 31 个引用链接。第 21—24 章在 320、390、1280 像素和明暗配色下检查 24 组；打印样张 44 页，章首页为第 1、11、21、32 页。截图、报告、构建及回归日志保存在 `.scratch/prose-extensions-20261203/`。

仓库结构检查、Omp 明白话检查和 12 卷课程清单检查通过。`mingw32-make check` 最终结果以同目录日志为准。文中历史命令、本地扩展加载、审批交互和陌生仓库练习没有在本轮重新运行。未重建完整 PDF、合订本或 EPUB，也未发布站点。
