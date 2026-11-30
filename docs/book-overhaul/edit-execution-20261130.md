# Omp 编辑与执行证据修订

## 范围与依据

本轮精修第 9–10 章，保留 H2 标题顺序和稳定文本块 ID。同步章首导读、章末提示、术语解释与跨卷对照；不改变共享版式或构建器。

- 普通 hashline `edit` 在一次调用中写入，不能把 TUI diff 卡片等同于等待 Accept。将旧横向图改为纵向编辑与验收流程。
- `ast_edit` 直接结果为待处理提案；通过 `write` 到虚拟设备应用或丢弃。移除含糊的 Accept 文字图，说明 `stalePreview` 不能证明没有写入。
- 编辑练习使用当前回执中的锚点；外部保存用于构造快照漂移，不再要求读者复制章节旧 TAG。快照锚不等于可恢复的备份。
- 分开 `omp ps` 的受监督服务和调用方会话的后台 job；补明 `wait` 可因消息或中断返回，退出 0 也不足以证明测试实际执行。
- 新增 `omp/examples/execution/` 标准库练习。三种场景均先输出相同 PASS 字样，然后运行真实 unittest；父子进程通过 stdin 握手，不靠睡眠猜测完成时机。

按 Context7 返回的以下固定版本上游文档核对相关语义；未将文档查询描述为通读全部实现或实跑 TUI：

- [edit](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/edit.md)：直接写入、锚点、编辑模式与排他并发声明。
- [ast_edit](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/ast-edit.md)及[提案处理](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/resolve-tool-runtime.md)：`applied: false`、虚拟设备和过期预览处理。
- [bash](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/bash.md)、[服务运行时](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/bash-tool-runtime.md)与 [wait](https://github.com/can1357/oh-my-pi/blob/v18.16.0/docs/tools/wait.md)：后台 job、受监督服务和完成消息。

## 练习验收

| 场景 | 子进程退出码 | 执行 / 失败 | accepted |
| --- | ---: | --- | --- |
| pass | 0 | 3 / 0 | true |
| fail | 1 | 3 / 2 | false |
| empty | 0 | 0 / 0 | false |

观察脚本完成采集时自身退出 0，子进程结果保存在 JSON。新增三项回归实际启动子进程，先断言早期输出时进程仍在运行，再核对最终状态；接入既有通用 unittest discovery。新增测试在实现前因缺少脚本失败，实现后通过。

本轮没有运行模型请求、TUI 编辑、提案应用或会话后台任务，不能用标准库实验替这些路径背书。

## 页面与检查

本地检查输出和样张保存在仓库外 `.scratch/edit-execution-20261130/`。Omp 中文 HTML 由正式构建器生成；抽取第 9–10 章，在 390 px 明暗主题和 1280 px 浅色主题下检查，均无整页横向溢出。A4 样张 20 页，无空白文本页；逐页接触表、编辑流程和练习结果页已查看，图文完整可读。

![第 9 章纵向编辑流程与第 10 章执行证据表](images/omp-edit-execution-proof.png)

`python scripts/bookctl.py check --fast` 最终 9 步通过：通用测试 544 项（1 项跳过）、构建器测试 671 项、277 张 Mermaid 零错误，7 份站点派生产物重复生成后字节一致。Ruff、diff 空白检查及 H2 / 稳定块 ID 对照通过。

首次构建暴露章末提示缺少登记术语，已修正；首轮检查因运行期间修改输入触发构建快照保护，之后停止修改重跑；修订记录补齐测试计数的固定格式后，最终检查通过。没有削弱这些门禁。

样张未经过全册目录页码、索引与书签后处理，不替代完整 PDF/EPUB；发布产物由合并后的 Book CI 构建。
