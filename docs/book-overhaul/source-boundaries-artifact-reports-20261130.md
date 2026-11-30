# 工具发现边界与 CI 产物报告

## 内容核对

2026-11-30 通过 Context7 读取官方 [MCP 配置](https://code.claude.com/docs/en/mcp#configure-tool-search)、[SDK 工具搜索](https://code.claude.com/docs/en/agent-sdk/tool-search)与[缓存说明](https://code.claude.com/docs/en/prompt-caching)的相关段落。

- 工具搜索有关闭、按需加载与阈值模式，阈值按定义占上下文的比例计算；模型与部署兼容性会影响是否回退。
- 缓存匹配依据实际请求前缀，工具定义处于何处、是否延迟加载都影响缓存复用，不能由本地列表变化直接判断。
- 第 3 章保留原有 H2、稳定块 ID 与发现机制，去掉“总是延迟”“固定三工具”“顺序一变必然全部失效”的概括；过滤图改为职责检查图，不宣称完整的闭源执行顺序。

以上为现行文档补充，正文明确核对日期，不追溯声称历史版本的默认值，也不新增真实模型或 MCP 实跑结论。既有来源登记保留旧访问基线，在 scope 中说明本次补核。

## 产物校验与恢复

上一轮 Full 已生成 PDF，却因 README 页数过期而失败，后续上传被跳过。现有校验继续失败退出，同时可生成 `artifact-claims.json` 和 `artifact-claims.md`：列出实际文件字节、MB、SHA-256、PDF 页数、失败原因及建议替换文字。完整模式同时检查 PDF 体积；`--sizes-only` 不读取 PDF，也不宣称验证了 PDF。

```bash
python scripts/check_artifact_claims.py <CI-artifact-dir> --report-dir .scratch/artifact-claims
python scripts/check_artifact_claims.py <CI-artifact-dir> --update-readme
git diff -- README.md
```

第二条仅在显式调用时更新 README。缺少文件、PDF 损坏、HTML 为空、声明缺失或重复时不更新；保留正文和换行格式，不重新渲染，也不改变输入产物。使用目标 CI 提交对应的产物目录，先核对 Actions 与随附 manifest 的来源；本命令测量文件，不保证该目录就是最新提交，也不等同于发布批准。

Full 工作流把报告追加到 `GITHUB_STEP_SUMMARY`。失败后继续测量，存在 HTML 时继续视觉检查；存在相应输出时仍上传测量报告、视觉报告和书籍产物。上传仍使用 `if-no-files-found: error`，以 `!cancelled()` 和 `hashFiles(...) != ''` 区分“前序失败但有产物”与“尚未生成文件”；没有 `continue-on-error`，原失败不会被后续成功掩盖。工作流语义按 [GitHub 状态表达式](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions)与[步骤摘要](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands)核对。

## 验证

- `python scripts/bookctl.py check --fast`：9 道检查通过；通用测试 541 项（1 项跳过），构建器测试 669 项通过。
- 产物报告测试 12 项、CI 契约测试 15 项通过；Ruff 与换行兼容的 `git diff --check` 通过。
- 正式构建主册 HTML：6.3 MB、20 个单元、188 张插图；站点索引与第 3 章视频内容包同步。
- 抽查 390 px 明暗主题及 1280 px 浅色主题，页面无横向溢出。过滤图改为纵向后，第 3 章本机独立打印样本由 23 页减为 22 页；图和解释同处竖版页，无空白页。此数字不是整书 CI 页数。
- 新脚本读取上一轮已成功的 CI 产物，复核 548 页、PDF 27.8 MB、HTML 6.3 MB；该项仅验证测量兼容性，不代表本轮产物。

远端候选提交 `4995b43a165674cc977e653e11bef9da38390d09` 的 [Full 运行](https://github.com/zhuguang-ZFG/claude-code-book/actions/runs/46348030804)实际生成主册 PDF 547 页、27,778,384 字节，HTML 6,330,074 字节。README 旧页数使校验失败，但测量报告、视觉报告及书籍附件均继续上传成功。下载后核对 manifest 提交和两份文件 SHA-256，再使用 `--update-readme` 将 548 页改为 547 页；没有重新渲染，也未隐藏该次失败。

[PR #67](https://github.com/zhuguang-ZFG/claude-code-book/pull/67) 的完整合集与最终合并状态以对应目标提交的 Actions 为准。
