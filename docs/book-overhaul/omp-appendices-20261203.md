# Omp 附录 A—E：CLI、配置与版本核对（2026-12-03）

本轮根据固定版本文档审校附录 A—E，删去重复的排查步骤和比喻式提醒，并保留已有版本记录、稳定 block 标记与插图引用。

## 固定版与社区资料

书稿基线仍为 Omp `v18.15.0`，完整提交 `3fedf8d53267e32a6d7521ce725fdcc4a36fdc67`。对照材料包括：

- [CLI reference](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/cli-reference.md)：默认 launch 路由与 profile 参数先于子命令路由。
- [Settings](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/settings.md)：命名 profile 隔离用户级数据；项目设置仍按 cwd 加载。
- [Extension loading](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/extension-loading.md)：`--no-extensions` 关闭扩展发现，但显式 `-e`、`--hook` 仍可加载；可信模块清单只限定所加载文件，不是沙箱。
- [Approval mode](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/approval-mode.md)：yolo 仍受工具和用户拒绝策略、工具显式询问策略约束。
- [Context files](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/context-files.md)：上下文发现按来源与路径规则进行，不应把 AGENTS.md 描述成无条件加载。
- [Issue #20941](https://github.com/can1357/oh-my-pi/issues/20941)：作者报告 Omp 19.2、Linux 上扩展 API 无法再提交斜杠命令。issue 创建于 2026-11-28，2026-12-03 读取时仍开放。它涉及扩展 API，不说明手动 TUI 输入行为，也不是 v18.15.0 依据。

issue 原文及访问时间存于 `.scratch/prose-appendices-20261203/research/issue-20941.json`。GitHub 专用连接器本轮鉴权失败；资料通过公开 GitHub 搜索读取。固定版扩展和 CLI 文档使用本地快照；设置和上下文文件资料复用 `.scratch/prose-extensions-20261203/research/` 的已有快照。Omp 二进制命令本轮未重新运行。

## 修改内容

- A：给 Windows PowerShell 补 `Select-Object` / `Select-String` 命令；说明帮助摘要、缺值探针和退出码分别能证明什么；注明 profile 的隔离范围。
- B：将六类斜杠命令与数量表述对应；限定未知子命令探针的实际覆盖范围；明确扩展命令在 `--no-extensions` 对照中消失可能只是未加载。
- C：加入生效值与配置来源检查，提醒新 profile 不隔离项目 `.omp/` 和环境变量；将 `config get` 输出与默认值区分；修正只读盘点中模型回答不构成实际读取证据的表述。
- D：具体说明上下文文件的发现条件、yolo 的策略边界、扩展发现关闭范围和可信扩展清单；删除重复的 agent loop 术语和套话。
- E：区分写作基线、历史验证、当前复验与社区报告；新增 issue #20941 作为“线索需按版本、入口和日期限定”的例子。

## 验证

```powershell
python -X utf8 scripts/check_omp_plain.py --strict
python -X utf8 video/pipeline/collection_curriculum.py --check
python -X utf8 scripts/bookctl.py build --product omp --lang zh --check --mermaid source
mingw32-make check
git -c core.whitespace=cr-at-eol diff --check
```

`check_omp_plain.py --strict`、课程清单核对、分册 HTML 组装检查、全仓快速检查和 manifest 测试通过。快速检查包括 698 项通用测试（跳过 1 项）、683 项构建器测试、277 张 Mermaid 图、15/15 视频章节配置和 7 项生成产物幂等性检查。未重跑 Omp 命令；未重建浏览器截图或 PDF。
