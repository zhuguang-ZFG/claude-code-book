# 第 25—28 章：排障、重构、提交与集成边界

本轮只改动可验证的绝对表述和示例适用范围。第 25 章把“没有复现，就没有修复”收窄为：可稳定复现时固定输入，偶发问题先记录时间、环境和日志；文件数只作为复核提示，不能单独证明范围或测试有错。第 27 章把密钥处置限定为真密钥进入不该接收它的对话时按可能泄露处理；提交到远端后改写历史不等于凭据恢复安全。

固定版本的协议核对依据包括 [v18.15.0 docs/rpc.md](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/rpc.md)。社区 PR 只作为对后续版本做运行时校验的提醒。

第 28 章补充 POSIX shell 示例在 PowerShell 与 cmd.exe 下不适用的说明。另依据 2026-12-02 更新的开放社区 PR [#17249](https://github.com/can1357/oh-my-pi/pull/17249)，提示读者在目标版本上核对 RPC schema 与实际帧。该 PR 报告较新主干存在字段漂移，但不是本书钉定版本的行为证据；本轮未对 v18.15.0 / v18.16.0 重新做运行时验证。

改写遵循固定版本证据优先、社区报告只作为风险提示的原则。未更改稳定 block 标记、代码示例的技术行为、章节结构或此前记录的实测状态。

验证：`python scripts/check_book.py` 通过（526 个 Markdown 文件、277 个 Mermaid 图表，0 错误）；`python scripts/check_omp_plain.py` 通过（budget 0）；`python scripts/bookctl.py build --product omp --lang zh` 通过；课程清单生成后的 `--check` 通过，JSON 与针对文件的 whitespace 检查通过。

`python scripts/bookctl.py check --fast` 未通过：689 项通用测试中 4 项 EPUB/Playwright 测试失败，因 Playwright 初始化时报 `AttributeError: PlaywrightContextManager`；同次 Node 子进程遇到 Scoop 路径 `EPERM`。这是测试机环境的失败记录，不以本轮通过的书稿构建取代。
