# 附录 C 配置键索引

<!-- block: omp-apxc.b-8a38d617 -->
配置分散在 `config.yml`、项目 `.omp`、环境变量、`secrets.yml`、LSP 配置等处。本页提供查找入口与核对步骤，完整键名见对应版本的配置文档和帮助。

> **开门一句话：**配置键按段归类；找不到就按段名去搜，别背路径。

排障前先核对命令入口：`ps`、`usage`、`plugin` 是 CLI 子命令，`--redact` 等参数和 `doctor` 这类下级命令要查各自帮助。`/mcp …` / `/memory …` 则输入在 TUI 中。历史未知子命令探针的结果及适用范围见附录 B.1。

## C.1 先问哪一层生效

排查前先定位配置来源：

1. 确认 `--profile` / `OMP_PROFILE`，用 `omp config path` 查看活动配置目录；
2. 再看项目目录与 `--cwd`；
3. 检查 `--config`、启动参数和该设置支持的环境变量；
4. 改完用最小会话验证，一次只改一个键。

命名 profile 隔离用户级数据，当前目录的 `.omp/` 项目设置仍会加载。`omp config get <键名>` 返回生效值，不能直接当作内置默认值；优先级与写回位置见第 23 章。

![图C-1 先定位生效层](images/figC-1-config-stack.jpg)

*图C-1：顺序搞错，改的是没人读的那份配置。*

## C.2 高频主题入口（带着文档走）

查问题时先到这里拿入口，再进官方文档翻细节。

| 主题 | 先读 | 本书相关 |
|------|------|----------|
| 模型与提供方 | `docs/models.md`、`docs/providers.md` | 第5章、第32章 |
| 秘密遮罩 | `docs/secrets.md` | 第31章 |
| LSP | `docs/lsp-config.md` | 第11章、第30章 |
| 上下文发现 | `docs/context-files.md` | 第14章、第24章 |
| 环境变量 | `docs/environment-variables.md` | 附录 A 对照 |
| 扩展 | `docs/extensions.md` | 第五篇、第29章 |
| 排障与证据 | 第30章；命令形状见 `omp --help` | 第30章 |

## C.3 secrets 相关键（摘要）

在 `config.yml`：

```yaml
secrets:
  enabled: true
```

细项与 `secrets.yml` schema 见第31章与 `docs/secrets.md`。全局与项目路径不同；项目按 `content` 覆盖全局。不要把明文密钥提交进仓库。

两条路径（与第31章一致）：

| 级别 | 路径 | 用途 |
|------|------|------|
| 全局 | 活动 agent 目录下 `secrets.yml`（常为 `~/.omp/agent/secrets.yml`） | 跨项目 |
| 项目 | `<cwd>/.omp/secrets.yml` | 仅本项目 |

全局路径跟随活动 agent 目录，**命名 profile 与 SDK 显式 agentDir 覆盖都会改它**（文档所述）。

![图C-2 secrets 的两条路径](images/figC-2-secrets-paths.jpg)

*图C-2：全局路径随活动 agent 目录变化；项目级按 content 覆盖全局。*

## C.4 跟做：只读盘点

口令：

> 只读：列出当前生效配置里与模型、secrets、LSP 相关的键名与非秘密值。秘密值打码。不要改文件。

要求 agent 同时标出每项的来源文件或查询命令；没有来源的值标为“未确认”。再对照上表文档核实，不把模型的回答直接当作配置读取结果。

## C.5 坏习惯清单

先检查下面几种容易引入问题的做法。

- 把密钥写进可提交配置；
- 在错误 profile 里改了一下午；
- 整份复制他人配置覆盖而不看版本；
- 改完不验证就开长会话。

## C.6 与 SDK 嵌入的关系

SDK `createAgentSession` 也可传入或发现 agentDir、settings 等（第28章）。对比 CLI 与嵌入程序时，记录各自的工作目录、agentDir 和显式覆盖项，再检查差异。

![图C-3 嵌入差异](images/figC-3-embed-diff.jpg)

*图C-3：对照 CLI 与嵌入程序实际读取的配置来源。*

## C.7 可勾选

保留查询和验证记录，再核对以下项目。

- [ ] 能说出查配置的文档入口
- [ ] 改配置有最小验证
- [ ] 密钥不进仓库
- [ ] profile 不混用

## C.8 配置变更的最小验证剧本

每改一个键：先记录原值与来源 → 开临时会话（或 `--no-session` 若适用）→ 用最小提示触发相关行为 → 检查卡片或日志 → 保存验证命令与结果。通过后再改下一个键。

验证失败时，先把该键恢复到改动前的状态。若用新的命名 profile 对照，仍需检查项目配置和环境变量；它们不会随用户级配置一起隔离。

![图C-4 最小验证剧本](images/figC-4-verify-script.jpg)

*图C-4：每改一个键走五步；失败先回滚该键，别堆叠。*

![图C-5 只读四条](images/figC-5-readonly-probes.jpg)

*图C-5：四条可跑、三条禁止真跑，会话内的斜杠命令 shell 侧只数 COMMANDS。*

## C.9 排障卡：shell 侧能跑的只读命令

第30章的证据包四条都在这。它们**不需要模型**，不产生 API 消耗，跑完把输出存页边：

```sh
omp --version                  # 版本字符串
omp ps --json                  # 当前项目与 daemon 目录
omp config get secrets.enabled # 遮罩开关（本机 18.16.0 回 false）
omp plugin doctor              # 插件自检，末尾给 Summary
```

四条命令的 v18.16.0 历史结果见 `facts/live-18.16.0/` 下的 `version.txt`、`ps-json.txt`、`config-get-secrets-enabled.txt` 和 `plugin-doctor.txt`。本次编辑没有重跑这些命令；其中的 `false` 只是当时环境的生效值。

**跑不了的**：`omp token` / `omp auth` / `omp usage` 会打印凭据或账号信息，**禁止真跑**——只读它们的 `--help`（`help-token.txt` 等）。`omp usage --redact` 的 `--redact` 旗标在 `help-usage.txt` 里有，但**这条命令本身本机未真跑**。

**不在 shell 的**：`/mcp …`、`/memory …`、`/settings`、`/model`、`/login` 都是会话内斜杠命令。想在 shell 侧确认子命令存不存在，跑 `omp --help` 数 COMMANDS。

---
**版本核对清单**：写作钉 omp v18.15.0；用户本机验证 v18.16.0（见 VERIFY.md）。配置层级与生效值按[固定版本设置文档](https://github.com/can1357/oh-my-pi/blob/3fedf8d53267e32a6d7521ce725fdcc4a36fdc67/docs/settings.md)核对；历史验证状态保持不变。

## 补充跟做：把附录用起来

按 C.1 先确认 profile、cwd 和额外覆盖层，再用 C.4 的只读提示列出模型、secrets、LSP 相关键名与非秘密值，秘密值保持打码，不改文件。运行 C.9 的四条只读命令，保存版本、当前项目与 daemon 目录、`secrets.enabled` 和插件 Summary；把本机版本、日期与输出位置写进页边。`omp token`、`omp auth`、`omp usage` 只看 `--help`，禁止真跑；`omp usage --redact` 只记录文档旗标，不写成已实跑。若要改配置，按 C.8 一次只改一个键，失败先回滚该键。
