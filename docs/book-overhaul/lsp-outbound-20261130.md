# Omp 代码智能与联网入口修订

## 范围与依据

本轮精修第 11–12 章，保留稳定文本块 ID；改了三个 H2 标题的措辞，编号和顺序不变。同步章首导读、章末提示和跨卷对照，没有改共享版式或构建器。

第 11 章：

- 补全 `lsp` 的 `type_definition` / `implementation`。纠正「`code_actions` 传 `apply: true` 就会改文件」：不带 `query` 时仍只返回列表。
- 删去「绕过工具改文件导致没诊断」的说法。查询前会把磁盘内容同步给服务器，没诊断更常见的原因是 `edit` 后默认不查、没有匹配的服务器，或者服务器出错。
- 说明单文件、glob 和工作区三种诊断的返回文本，以及工作区模式会改跑命令行检查器。
- `debug` 表按文档补上 `continue` 的三种结果、`pause`、`output`、审批级别、超时和适配器选择规则。
- 新增 `omp/examples/debug-state/` 标准库练习：类型全是 `int`，测试仍失败；用 `bdb` 停在标记行，读出 `subtotal = 1800`、`discount = 1000`。另一个断点放在不会执行的分支，命中 0 次，程序照常结束。两种情况都不修改源码。

第 12 章：

- 分开 Eval 里的 `browser` / `computer` 与独立工具 `web_search` / `github`。Eval 里的调用不触发 `tool_call` / `tool_result` hook，查证时要看 Eval 调用和审批记录。
- `allowed_domains` 改为 `browser.open` 的选项（原文写成 `app.allowed_domains`），并补上它拦截的请求类型。
- 补充 `computer.run` 超时不能设为 0、worker 重置后要重新获取引用，以及 `/computer` 只在当前会话生效。

按 Context7 返回的以下固定版本文档核对；没有实跑 omp 的 `lsp`、`debug`、浏览器、桌面、搜索或 GitHub 操作：

- [lsp](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/lsp.md)、[settings](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/settings.md)
- [debug](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/debug.md)
- [browser](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/browser.md)、[computer](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/computer.md)、[computer-use](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/computer-use.md)、[hooks](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/hooks.md)
- [web_search](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/web_search.md)、[github](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/github.md)

## 文字修订

两章逐段改写成短句：拆开长句，减少「手」「撞墙」「四件套」这类比喻，删掉破折号，表头改成「做什么 / 要注意」这样的直白说法。技术事实、命令、数值和验收条件不变。翻车表标题不再写死条数。

## 本机实测

| 项目 | 结果 |
| --- | --- |
| `python -m unittest check_pricing` | `FAILED (failures=1)`，期望 1300，实际 800 |
| `trace.py hit` | 命中 1 次，`subtotal = 1800`，`discount = 1000`，源码哈希不变 |
| `trace.py miss` | 命中 0 次，程序结束，源码哈希不变 |
| `pyright pricing.py`（1.1.411） | `0 errors`，verbose 显示 `Found 1 source file` |
| 同一错误文件放在 `.scratch/` 下 | `No source files found.`，结尾仍为 `0 errors` |

新增 3 项回归 `tests/test_omp_debug_state_example.py`，接入现有通用 unittest discovery。

## 检查

`python scripts/bookctl.py check --fast` 9 步通过：通用测试 554 项（1 项跳过），构建器测试 671 项，277 张 Mermaid 零错误，Omp 通俗化预算 0 项，7 份站点派生产物重复生成后字节一致。Omp 中文 HTML 由正式构建器生成并通过审计。

首次检查时，本地未提交的视频合成文件让视频配置检查失败；在干净的 HEAD 工作树上同一检查 15/15 通过，与本轮改动无关。第 12 章章末提示首次没有用到登记术语，被构建器拦下，已修正。没有削弱这些检查。

本轮没有截取渲染页面或 PDF 样张，没有人工检查 390 px 和 1280 px 下的表格溢出；发布产物由合并后的 Book CI 构建。
