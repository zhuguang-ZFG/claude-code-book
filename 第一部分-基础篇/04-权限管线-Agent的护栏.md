# 第4章：权限管线 -- Agent 的护栏

> **开门一句话：**一次工具调用能否执行，要结合输入校验、权限规则、工具上下文和审批结果判断。

> 学习目标：读完这章，你能：

<!-- block: ch04.b-c1787eb4 -->
> - 说清四个阶段各拦下什么、为什么按这个顺序排，凭记忆画出那条决策流程
> - 拿一条具体命令预判它走 allow、ask 还是 deny，并说出是哪个阶段、哪种权限模式拍的板
> - 给一个项目写出真能生效的 allow/deny 配置，并验证它挡住了什么

**难度定位：**主干章：4.1 是起步（四阶段总览）；4.2、4.3、4.5 是主干；4.4 拆 BashTool 的命令分类，最细也最深，标了进阶，初读可跳过，和实战练习一起留给第二遍。

用户要求“清理构建产物”，工具提出删除一个目录。运行时至少要确认三件事：目标路径是否明确且落在预期范围内，这次操作是否获得授权，执行时的目标是否仍与审批时一致。上周对另一个目录的允许，不能仅凭“都是清理”就推导为这次调用的权限。

<!-- block: ch04.b-df69ee59 -->
Agent 在一次会话中可能写文件、运行 Bash 命令或搜索代码。这些操作需要不同的检查：`rm -rf` 要核对删除目标，`npm publish` 涉及对外发布。Claude Code 的权限管线（Permission Pipeline）按阶段校验输入、匹配规则、评估工具上下文，并在需要时请求审批。

<!-- block: ch04.b-88da0e24 -->
权限管线把输入错误、规则拒绝和等待审批分开记录，便于定位一次调用为什么被拦下。但这些层不必互相独立：它们可能读取同一份配置，也可能共享路径解析逻辑。某层出错时，不能假设下一层一定能够补救。

## 4.1 权限管线的四个阶段

<!-- block: ch04.b-2e69875a -->
Claude Code 的权限检查是一条由四个阶段组成的管线（Pipeline），单一函数的布尔判断担不起这件事。每个阶段都有自己的职责和短路逻辑：只要前一阶段做出终局决定，后续阶段便不再执行。

下面按职责画出教学流程，用于检查自己的执行器；它不逐语句复刻某一版本的内部调用顺序。图中的“执行前复核”强调批准对象与执行对象一致，后面的架构分析再分别讨论各阶段的短路条件。

```mermaid
flowchart TD
    request["工具调用"] --> valid{"① 参数有效？"}
    valid -->|否| invalid["返回参数错误"]
    valid -->|是| policy["② 匹配规则<br/>未决 → ③ 评估"]
    policy --> verdict{"权限结果"}
    verdict -->|deny| denied["不执行"]
    verdict -->|ask| approval["④ 请求授权"]
    verdict -->|allow| execute["复核后执行"]
    approval -->|未授权| denied
    approval -->|允许| execute
    classDef check fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef reject fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    class request,policy,approval,execute check
    class invalid,denied reject
```

执行前复核没有通过时，应返回错误或重新请求授权，不能继续执行。图中“未授权”包括明确拒绝，以及当前运行模式下无人能够确认的请求。

四个职责分别对应输入验证、规则匹配、工具上下文评估和授权确认。并不是每次调用都经过全部阶段；尤其要区分“规则尚未决定”和“参数根本不可执行”。

### 4.1.1 阶段一：validateInput -- Zod Schema 验证

输入校验回答“这个调用是否有足够且有效的数据”。例如 Bash 缺少 `command`，或库存预留的 `quantity` 不是正整数，调用就不能进入执行。Schema 检查结构，工具自己的验证还可以检查业务约束；权限判断则回答“这个主体能否对这个对象做这件事”。

权限辅助函数在解析失败时返回 `passthrough` 或进入 `ask`，也不能据此推导“用户点允许即可执行无效参数”。要继续追踪执行入口是否完成校验。授权结果不会补齐缺失字段，也不会把半截 JSON 变成完整调用。

<!-- block: ch04.b-9d20b03d -->
随书实验采用明确的边界：无效输入返回 `invalid_input`，不调用权限策略；合法输入才进入 `allow / ask / deny` 判断。用户修改参数后，应把修改后的输入重新校验、重新判定权限，不能沿用旧对象的批准结果。

### 4.1.2 阶段二：hasPermissionsToUseTool -- 规则匹配

规则匹配是权限管线的核心。`hasPermissionsToUseToolInner` 函数按照严格的优先级顺序依次检查三类规则：deny 规则、ask 规则和 allow 规则。

**步骤 1a：工具级 deny 检查。** 这是最高的优先级。如果 deny 规则覆盖了整个工具，调用立即遭拒。

`getDenyRuleForTool` 函数遍历所有来源（userSettings、projectSettings、localSettings、flagSettings、policySettings、cliArg、command、session）的 deny 规则逐条匹配。匹配逻辑有两条路：精确工具名匹配，以及 MCP 服务器级通配符——例如规则 `mcp__server1__*` 可以匹配这台服务器下的所有工具。

来源标签用于解释规则从哪里来；它们不等于“最近设置的 allow 可以覆盖所有 deny”。配置值的合并优先级与权限规则的行为优先级是两个问题。下表列出规则来源，具体生效关系需结合合并逻辑与 deny、ask、allow 的匹配顺序检查。

| 来源分组 | 标识 | 核对内容 |
| --- | --- | --- |
| 配置文件 | `userSettings`、`projectSettings`、`localSettings` | 文件位置、加载范围与修改者 |
| 启动配置 | `policySettings`、`flagSettings`、`cliArg` | 策略约束、功能条件与启动参数 |
| 运行期间 | `command`、`session` | 当前会话新增的规则及有效期限 |

<!-- block: ch04.b-78981e55 -->
**步骤 1b：工具级 ask 检查。** “总是询问”规则把调用交给确认路径。部分沙箱配置可以为符合条件的命令提供自动放行策略，但要核对具体版本、沙箱范围和例外规则；不能从“在沙箱里”推导为“无法影响外部”。

**步骤 2b：工具级 allow 检查。** 如果没有 deny 和 ask 规则命中，系统检查是否存在 allow 规则直接放行。

规则匹配的核心抽象是 PermissionRule 类型，它将来源、行为和目标统一为一个结构化对象。

<!-- block: ch04.b-c18c03b5 -->
> **优先级铁律：** deny 始终优先于 allow，无论它们的来源如何。这是安全系统的基本原则："显式拒绝"的力量大于"显式允许"。即使用户在全局配置中 allow 了某个工具，只要项目级配置 deny 了它，该工具仍然不可用。

### 4.1.3 阶段三：checkPermissions -- 上下文评估

每个工具可以实现自己的 `checkPermissions` 方法，把上下文评估做得更细。例如 Bash 工具会解析命令中的子命令、检查路径安全性、匹配前缀规则等。它只在规则匹配没有命中任何规则时执行，返回的结果同样可以是 allow、ask、deny 或 passthrough。

`checkPermissions` 返回的 `PermissionResult` 有四种行为：

- `allow`：直接放行，可能携带 `updatedInput`
- `deny`：拒绝执行
- `ask`：需要用户确认
- `passthrough`：交由后续阶段决定（最终会变为 `ask`）

`passthrough` 是一个独特的设计。当一个工具没有特殊的权限逻辑时，它可以返回 `passthrough`，让管线继续流动。在后续步骤中，管线会把 `passthrough` 自动转成 `ask`，附带权限请求消息。

> **读返回值时：** `passthrough` 表示这一阶段未作决定，`ask` 表示需要授权。后续处理可以继续匹配未决请求，但必须尊重已有的明确拒绝，以及当前策略中不可覆盖的检查。

<!-- block: ch04.b-6dc2776f -->
### 4.1.4 阶段四：交互式提示 -- 用户确认

<!-- block: ch04.b-ba8cdccb -->
当管线流转到 `ask` 状态时，权限确认 Hook 接管控制。这个 React Hook 将权限请求转化为用户交互界面。`ask` 状态触发的流程包含多条分支路径：协调器权限处理、swarm worker 权限处理、投机性分类器检查，以及交互式权限提示。

最关键的是交互式处理分支，它将权限请求推入确认队列，在终端中渲染确认界面，等待用户做出"允许/拒绝/本次允许"等选择。

<!-- block: ch04.b-d43bed46 -->
在用户响应之前，系统可能还会运行异步的分类器检查（`pendingClassifierCheck`）。于是用户看着提示还在思考，分类器可能已经把这个操作自动批准了——这是一场"竞赛"，谁先做出决定，谁就生效。

```mermaid
sequenceDiagram
    participant 管线 as 权限管线
    participant hook as Hook 脚本
    participant classifier as AI 分类器
    participant user as 用户界面

    管线->>管线: 进入 ask 状态
    管线->>hook: 触发权限确认 Hook
    alt Hook 做出决策
        hook-->>管线: allow / deny
    else Hook 未处理
        管线->>classifier: 投机性分类器检查
        管线->>user: 渲染交互式提示
        par 竞赛机制
            classifier-->>管线: 分类器结果或超时
        and
            user-->>管线: 用户选择
        end
        Note over 管线: ResolveOnce: 先到先得
    end
```

企业环境里嫌权限提示太吵，有三种做法可以叠加：项目配置里预设 allow 规则覆盖常用操作；用 auto 模式让分类器处理常见请求；用 Hook 脚本写自己的自动审批逻辑。

四个阶段各有职责，已作出的终局决定会短路后续分支。读图时沿某一次调用走一遍，标出实际经过的检查。

```ill
ch04-gate-steps
```

## 4.2 PermissionContext 的设计

### 4.2.1 ToolPermissionContext 类型结构

<!-- block: ch04.b-abb1ae2d -->
`ToolPermissionContext` 是整个权限系统的核心数据结构，它携带了权限检查所需的所有上下文信息。它包含权限模式、额外工作目录、各级规则（allow/deny/ask）、bypass 模式可用性标志、是否应避免权限提示等字段。

字段使用 `readonly` 表达不可直接赋值的接口约束，权限更新则构造新对象。这有利于按请求保留上下文，但 TypeScript 的 `readonly` 不等于运行时深冻结；嵌套列表、别名引用和外部可变状态仍需检查。

例如 A、B 两个工具同时检查权限，A 的确认触发了规则更新。若 B 保留独立快照，它不会在一次检查中途混用新旧规则；但快照也可能已过时。执行前是否需要按当前策略重新检查，必须明确规定，尤其是权限被撤销时。

其中规则按来源索引，这种设计允许系统精确追踪每条规则的来源，在规则管理界面中展示"此规则来自项目级设置"等信息。在多层级配置的场景里，这个能力少不了——当几个来源都定义了同一条规则时，用户需要知道哪条规则在生效、它来自哪里、如何修改它。

### 4.2.2 PermissionDecision 的来源：hook、user、classifier

权限决策（PermissionDecision）记录决策来自哪里。来源能帮助审计，但来源名称本身不构成可信程度的全序：

**hook 来源**：脚本可以按配置处理权限请求。它是否可信，取决于脚本来自哪里、谁能修改、如何加载及运行；不能仅因它是 Hook 就认定它代表管理员。

**user 来源**：操作者在界面中作出选择，`permanent` 等字段记录是否打算持久化。审计还应保留批准范围与对应输入，区分本次允许和新增长期规则。

**classifier 来源**：分类器按当前策略给出判断。它可能出错，应明确哪些请求能交给它、哪些检查不能被它覆盖，以及超时或低置信度时如何处理。

<!-- block: ch04.b-5e8c1b4b -->
`PermissionDecision` 本身是一个联合类型，包含 allow、ask 和 deny 三种行为。

```ill
ch04-risk-road
```

> **审计时应记录：** 决策来源、适用规则、工具与目标、批准参数、有效范围和最终执行结果。仅有一个 `allow` 值，无法说明是谁允许了什么。

### 4.2.3 ResolveOnce 模式：原子化的竞争解决

在权限交互中，多个异步参与者可能同时尝试解决（resolve）同一个权限请求——用户点击"允许"的同时分类器也返回了"通过"。`ResolveOnce` 模式正是为解决这种竞争条件而设计的。它提供 resolve、isResolved 和 claim 三个方法。

在同一个 JavaScript 执行上下文中，如果 `claim()` 同步完成“检查标志并置位”，中间没有 `await`，两个回调就不能同时领取这一请求。这里保证的是最多一个回调获胜，获胜者取决于实际调度顺序；它不是跨线程、跨进程或跨机器的锁。

> **交叉引用：** 第 2 章讨论状态归属，`ResolveOnce` 则限制单个请求的决策提交次数。二者都需要明确作用域；闭包、`readonly` 或新对象赋值本身都不能证明所有并发访问安全。

测试时可让用户与分类器以两种顺序分别完成，确认只接受第一次有效决策，并忽略迟到结果。还要验证取消和超时后的回调不会再次执行工具。请求去重只解决重复决策；业务副作用的跨进程去重属于第 15 章的另一层问题。

## 4.3 权限模式谱系

<!-- block: ch04.b-d6fea818 -->
本章分析的五种内部权限模式承担不同职责：日常交互、规划、自动审批、跳过部分确认和子任务委托。它们不是单一的安全等级刻度；配置与适用路径同样影响结果。

```mermaid
flowchart LR
    subgraph spectrum["权限处理方式：具体结果还受规则约束"]
        direction LR
        A["default<br/>按规则处理<br/>未决请求<br/>进入确认"]
        B["plan<br/>只读为主<br/>写入工具被 deny<br/>只读放行"]
        C["auto<br/>AI分类器<br/>自动审批<br/>分类器替代人工审批"]
        D["bypassPermissions<br/>完全跳过<br/>除 deny 规则和<br/>safetyCheck 外全部自动放行"]
    end

    A ~~~ B ~~~ C ~~~ D

    E["bubble（内部模式）<br/>子智能体权限冒泡回主智能体"]

    classDef strict fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    classDef moderate fill:#fef9f0,stroke:#f59e0b,stroke-width:2px,color:#92400e
    classDef loose fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    classDef internal fill:#f5f3ff,stroke:#8b5cf6,stroke-width:2px,color:#5b21b6
    class A strict
    class B moderate
    class C moderate
    class D loose
    class E internal
```

### 4.3.1 default 模式：逐次确认

`default` 模式按规则与工具上下文处理请求，需要确认的调用再交给用户。已经被允许或拒绝的调用可能提前返回，不能概括为“每次调用都弹窗”，也不能用弹窗次数衡量全部安全性。

**适用场景：** 日常交互式使用。开发者希望在 Agent 执行任何有潜在风险的操作之前先确认，确保完全掌控 Agent 的行为。

**用户体验权衡：** 确认过多会打断工作，也可能使人忽略具体内容。应让提示清楚呈现目标、参数、影响范围和授权期限，再用有范围的规则覆盖重复操作。

### 4.3.2 plan 模式：只读为主

`plan` 模式将 Agent 限制在只读操作范围内。它的 UI 标识是一个暂停图标。

在 plan 模式下，写入类工具（Edit、Write）的权限检查会返回 `deny`，但读取类工具（Read、Grep、Glob）正常放行。当 plan 模式的 bypass 可用性标志为 true 时，意味着用户原本使用的是 bypass 模式然后切换到了 plan 模式，此时 bypass 的放行逻辑仍然生效。

**适用场景：** 代码审查和架构分析。开发者希望 Agent 先"看看"代码，不修改任何内容，先给出分析和建议，再决定是否执行修改。

**设计哲学：** plan 模式把"先理解后行动"排成两步：Agent 先以只读模式理解代码库，给出修改方案，获得用户认可后再切换到执行模式。这种两阶段工作流在处理大型代码库时尤其有效，Agent 不至于还没读懂代码就动手改。

### 4.3.3 auto 模式：自动审批（带分类器）

`auto` 模式把审批交给 AI 分类器（称为 "YOLO classifier"）。当权限管线到达 `ask` 状态且模式为 `auto` 时，系统会调用分类器来判断，将工具名称和输入格式化为分类器可理解的格式，并发送对话上下文和工具列表供分类器参考。

auto 模式的核心挑战是顾住"自动化效率"和"安全性"两头。纯粹的自动放行太危险，纯粹的逐次确认太慢。AI 分类器是两者的折中——它用另一个 AI 来判断当前 AI 的操作是否安全，搭出了"AI 监督 AI"的架构。

auto 模式叠了好几层优化，就为省下分类器的 API 调用开销：

1. **acceptEdits 快速路径**：在调用分类器之前，先用 acceptEdits 模式检查工具能否放行。如果在 acceptEdits 模式下通过，直接放行，无需调用分类器。这是一个"短路优化"——如果已知是安全的，就不需要浪费 API 调用。

2. **安全工具白名单**：不需要分类器检查的安全工具包括 Read、Grep、Glob、TodoWrite 等只读或低风险工具。白名单遵循“显式声明安全”：只有在白名单内的工具才跳过分类器检查，新工具默认必须接受检查。

<!-- block: ch04.b-654d2031 -->
3. **拒绝追踪**：重复拒绝可以触发回退到人工路径，避免循环持续消耗预算。这类计数器与熔断器相似，但连续拒绝不证明分类准确率下降；也可能是请求确实持续越界。

auto 模式的一个重要安全设计是：某些安全检查类型的决策（如涉及 `.git/`、`.claude/` 目录的操作）是"分类器免疫"的——即使分类器试图批准它们，这些安全检查也绕不过去。

auto 模式扛不住三类场景：生产环境部署、碰敏感数据（密钥、凭证）的操作、不可逆操作（如删库）。这三类即使你信得过分类器，也该退回 default 模式，或者配显式的 deny 规则。

### 4.3.4 bypassPermissions 模式：完全跳过

`bypassPermissions` 模式是权限系统的"关闭开关"。当激活时，除了被 deny 规则阻止和不可绕过的安全检查之外，所有工具调用都自动放行。判断是否应该绕过权限时会检查当前模式是否为 bypassPermissions，或者模式为 plan 但 bypass 标志可用。

但即使 bypass 模式也无法突破以下防线：
- 步骤 1a 的 deny 规则（在 bypass 检查之前执行）
- 步骤 1e 的 `requiresUserInteraction` 检查
- 步骤 1f 的内容级 ask 规则
- 步骤 1g 的 safetyCheck

这种分层防御设计确保了"完全信任"模式下仍有最低限度的安全保障。

**适用场景：** 已明确隔离范围与操作权限的自动化环境。CI/CD 这个名称本身不说明隔离有效；是否跳过交互确认，应根据实际权限、凭据和执行边界判断。

团队真要开 bypass 模式，四件事得同时做到：在容器或虚拟机里跑，文件系统隔离；配显式 deny 规则挡住危险操作（如 `Bash(rm -rf *)`、`Bash(npm publish)`）；用 `--allowedTools` 限定可用工具；开审计日志，记下每一次工具调用。

### 4.3.5 bubble 模式：子智能体权限冒泡

`bubble` 模式是内部模式（不对外暴露），用于子智能体（subagent）场景。当主 Agent 生成子智能体时，子智能体的权限检查会"冒泡"回主 Agent 的权限上下文，确保子智能体不会获得超出主 Agent 的权限。

> **交叉引用：** bubble 模式与第 3 章的 AgentTool 紧密相关。AgentTool 在创建子智能体时通过 `createSubagentContext` 设置 bubble 模式，确保子智能体的权限边界不超过主智能体。

内部权限模式类型包含了所有模式（包括 auto 和 bubble），而外部可见性检查函数确保内部模式不会泄露到外部接口。这就是"信息隐藏"：外部用户不需要知道 bubble 模式的存在，它是内部实现细节。

### 4.3.6 对照面：没人答话时，`ask` 去了哪里

当调用仍处于 `ask` 时，运行时需要一个能够回答授权请求的主体。在脚本环境里，不能假定终端前有人。下面比较本书记录的五套其他 Agent CLI：版本与旗标按各自来源日期固定，不作为所有后续版本的承诺。

```mermaid
flowchart LR
    ASK["管线判出 ask<br/>终端前没人"]

    D1["Claude Code -p<br/>就地拒<br/>hook 与 allow 规则可代答"]
    D2["Qoder -p<br/>Auto-deny<br/>官方文档直写"]
    D3["Cursor agent -p<br/>降成提议<br/>不落盘"]
    D4["Codex exec<br/>换成墙<br/>sandbox 三档"]
    D5["交给另一个 AI<br/>Claude auto<br/>Cursor --auto-review<br/>Codex --approve-for-me"]
    D6["挪进启动档位<br/>Qoder dont_ask<br/>Kimi -y / --auto<br/>omp --approval-mode"]

    ASK --> D1
    ASK --> D2
    ASK --> D3
    ASK --> D4
    ASK --> D5
    ASK --> D6

    classDef reject fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    classDef demote fill:#fef9f0,stroke:#f59e0b,stroke-width:2px,color:#92400e
    classDef wall fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    classDef delegate fill:#f5f3ff,stroke:#8b5cf6,stroke-width:2px,color:#5b21b6
    class D1 reject
    class D2 reject
    class D3 demote
    class D4 wall
    class D5 delegate
    class D6 delegate
```

<!-- block: ch04.release-notes -->
- **Claude Code 2.1.310（本书基线）**：`claude -p` 起来就是 Manual 模式（v2.1.302 起，前提是没别的东西设定档位），管线判出的 `ask` 没人应答即遭拒——除非 `--allowedTools`、`permissions.allow` 规则、`PermissionRequest` hook 或 `--permission-prompt-tool` 事先替它答了。`--permission-prompts none`（v2.1.259 起）连宿主也不问，并直接告诉模型没人能批、别重试；`--output-format stream-json` 下这些拒绝以 `permission_denied` 事件留在输出里。
- **Codex CLI 0.166.0**：`codex exec` 这一支干脆不带审批轴，`-a/--ask-for-approval`（取值 `on-request`、`never`）只出现在交互模式里。它把「谁点头」换成「跑在哪面墙里」：`-s/--sandbox` 取 `read-only`、`workspace-write`、`danger-full-access` 三档；`--approve-for-me` 把审批请求转给自动复审；`--dangerously-bypass-approvals-and-sandbox` 连提示带沙箱一起拆掉，自述 EXTREMELY DANGEROUS，只给已有外部沙箱包住的环境。
- **Cursor agent 2026.10.22**：`agent -p` 不加 `--force` 时，写文件这一步降了格——官方 headless 页原话是 "changes are only proposed, not applied"；同家的 permissions 页却写 "Print mode can use write and shell tools"，两页在这里没对齐，本节按前一句记，因为它说清了不加 `--force` 时实际会发生什么。`--force` 的自述是 "Force allow commands unless explicitly denied"，`--yolo` 是它的别名；`--auto-review` 交给服务端分类器，安全的自动跑，其余仍问人。规则语法也是另一血统：`Shell(git)`、`Read(.env*)`、`Write(**/*.key)`、`WebFetch(*)`、`Mcp(datadog:*)` 五类 token，且 "Deny rules take precedence over allow rules"。
- **Qoder CLI 1.1.81**：官方文档把落点钉在表里——headless（`-p`）下 `ask` 的 outcome 写着 "Auto-deny"，`dont_ask` 一档专为「绝不能弹提示」的流程而生："Never prompts. Any action that would normally ask is denied instead." 想放行得报出范围：`--permission-mode accept_edits`、`--yolo`，或精确到子命令的 `--allowed-tools 'Read,Bash(git status)'`。非默认档位只在受信任目录生效，否则回落 `default`。
- **Kimi Code 2.4.1**：档位本身就是审批轴。`-y/--yolo` 启动在 Ask When Needed（"routine edits and commands run automatically; risky actions, questions, and plans still ask"），`--auto` 启动在 Never Ask；`-p` 只是不开 TUI，没另设一条审批轴。
- **oh-my-pi 18.15.0**：`--approval-mode` 以四个值 `always-ask|always-ask-cached|write|yolo` 覆盖配置里的 `tools.approvalMode`，`--auto-approve` 一次放下全部提示。

这些 CLI 把交互确认、自动审批与执行隔离组合成不同接口。比较时分别记录“谁作决定”和“执行能触及什么”，再实际验证无人应答时的结果。某一版本显式拒绝规则的行为，不能直接外推为其他产品或所有模式的共同保证。

> **对照面的身份：** 这五套命令行在 `CREDITS.md` 里登记为**对照面**，与第 1、14、15 章用过的其他开源线束同一身份——不支撑本章任何技术论断，只用来看同一条边界在别人手里长成什么形状。

## 4.4 BashTool 的权限细节

Bash 工具是权限系统中最复杂的工具，因为 shell 命令的组合性和表达力远超其他工具。一个简单的 `git` 命令可以是安全的（`git status`），也可以是危险的（`git push --force origin main`）。权限系统需要理解命令的语义，而不仅仅是匹配命令名。

### 4.4.1 命令分类与通配符匹配

权限规则字符串的解析由专用函数处理，写法有两种：不含括号的工具名匹配，以及含括号的 ToolName(content) 格式（用于指定工具级别的精确命令匹配）。

对于 Bash 工具，`ruleContent` 可以是：
- 精确命令：`Bash(npm test)` -- 仅匹配 `npm test`
- 前缀规则：`Bash(npm:*)` -- 匹配所有以 `npm` 开头的命令
- 通配符规则：`Bash(git commit *)` -- 匹配 `git commit` 后跟任意参数

这三种格式形成了一个表达能力递增的谱系：

```mermaid
flowchart LR
    subgraph types["BashTool 规则匹配谱系"]
        direction LR
        exact["精确匹配<br/>Bash(npm test)<br/>精确匹配一条特定命令<br/>最安全/最窄<br/>仍须检查执行上下文<br/>适用：CI/CD 中的固定步骤"]
        prefix["前缀匹配<br/>Bash(npm:*)<br/>匹配所有以 npm 开头的命令<br/>中等/适中<br/>可能误放行<br/>适用：工具链前缀命令"]
        wildcard["通配符匹配<br/>Bash(git commit *)<br/>匹配 git commit 后跟任意参数<br/>最灵活/最宽<br/>需要仔细设计模式<br/>适用：版本控制等命令族"]
    end

    exact --> prefix --> wildcard

    arrow["表达能力递增 →"]

    classDef match fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    class exact,prefix,wildcard match
```

<!-- block: ch04.b-ba311e3a -->
通配符匹配引擎把模式匹配做全了：处理转义序列，将通配符 `*` 转换为正则表达式，`\*` 和 `\\` 则按字面处理。

一个细节：当模式以 ` *`（空格加通配符）结尾且这是唯一的通配符时，尾部的空格和参数变为可选的。所以规则 `git *` 既匹配 `git add .` 也匹配裸 `git` 命令——与 `git:*` 前缀语义保持一致。用户不必记住两种不同的语法规则——`git:*` 和 `git *` 做同样的事。

### 4.4.2 前缀提取规则

前缀提取处理了向后兼容的 `:*` 语法，通过正则匹配提取冒号前的部分作为前缀。

解析器先识别 `:*`、再识别通配符，最后按精确规则处理，描述的是语法识别顺序，不是从危险到安全或从宽到窄的授权顺序。

前缀与通配符表达不同的匹配范围，不能只换一种写法就认为更安全。比如允许整个 `npm` 前缀会覆盖远多于测试的操作；若只需要运行测试，应优先表达具体命令，并核对脚本本身会做什么。

### 4.4.3 分类器自动审批机制

Bash 工具有自己的分类器自动审批机制，与 auto 模式的 YOLO 分类器并行运行。当权限请求处于 `ask` 状态时，系统会尝试"投机性"运行分类器检查。

分类器检查可以与定时器竞争，超时后进入既定的人工或拒绝路径。应从所分析版本核对超时参数，并区分“等待分类器的上限”和“整个权限流程的耗时”；网络、界面调度和用户应答都可能增加总时间。

没有实测分布时，不应把某个超时值称作最佳值。评估时记录分类耗时、自动批准率、误判案例和转人工比例，并检查迟到结果是否还可能影响已结束的请求。

## 4.5 权限更新与持久化

### 4.5.1 PermissionUpdate 模式

权限更新通过 `PermissionUpdate` 联合类型表达，操作有六种：添加规则、替换规则、移除规则、设置模式、添加目录和移除目录。

每种操作都指定了更新要应用到的配置源：全局用户设置、项目级设置、本地（不提交到版本控制）设置、仅当前会话、命令行参数。

六种操作和五种配置源的组合形成了 30 种可能的更新操作。控制做得这么细，用户就能按范围分配权限——例如，在全局用户设置中 allow 所有 `git` 命令，但在特定项目的本地设置中 deny `git push --force`。

### 4.5.2 applyPermissionUpdates 与 persistPermissionUpdates

`applyPermissionUpdates` 将更新应用到内存中的权限上下文，是即时生效的。它遍历所有更新，逐个应用到上下文对象上，返回更新后的新上下文。

`applyPermissionUpdate` 处理每种更新类型。以 `addRules` 为例，它会将规则字符串添加到对应行为类型（allow/deny/ask）和对应来源的规则列表中，通过不可变更新产生新的上下文对象。

而 `persistPermissionUpdates` 将更新写入文件系统，确保在重启后仍然生效。只有本地设置、用户设置和项目设置三个目标能持久化。会话级和命令行参数级的更新仅在运行时生效。

这两个函数分开，是因为内存应用是同步且即时的，而文件持久化可能涉及 I/O 操作。在权限上下文的用户允许处理方法中，两者串起来依次调用。

高性能系统中，先确保内存状态正确（影响当前行为），然后异步写入持久存储（影响未来行为）。如果持久化失败，当前会话的行为不受影响，但重启后规则会丢失。

```mermaid
flowchart LR
    update["PermissionUpdate<br/>六种操作 × 五种配置源"]

    apply["applyPermissionUpdates<br/>内存应用（同步即时）"]
    persist["persistPermissionUpdates<br/>文件持久化（异步）"]

    memory["内存 PermissionContext<br/>立即生效"]
    fs["文件系统<br/>重启后生效"]

    session_src["session / cliArg<br/>仅运行时"]
    local_src["local / user / project<br/>支持持久化"]

    update --> apply --> memory
    update --> persist --> fs

    persist -.->|"仅这三个目标"| local_src
    apply -.->|"全部五个目标"| session_src

    classDef func fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef storage fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    classDef source fill:#fef9f0,stroke:#f59e0b,stroke-width:1px,color:#92400e
    class update,apply,persist func
    class memory,fs storage
    class session_src,local_src source
```

持久化函数返回一个布尔值，说明这次有没有真的落盘；日志就靠它标记决策是"永久"还是"临时"。

团队协作时，规则该落在哪一层是有讲究的：团队通用的 allow/deny 规则放项目级 `.claude/settings.json`，提交进版本控制，所有人共享同一条安全基线；个人偏好放 `.claude/settings.local.json`，不提交；临时需求用会话级规则，别污染持久化配置。

---

## 实战练习：配置项目级权限系统

### 练习 1：配置项目级 .claude/settings.json

看一个实际的权限配置场景。假设你正在开发一个 Node.js 项目，希望 Claude Code 能自动做完下面这些操作：

1. 运行 `npm test` 和 `npm run lint` 而不需要每次确认
2. 允许查看 `git status`，其他 Git 操作按实际规则处理
3. 拒绝匹配到的 `npm publish` 调用
4. 拒绝下方列出的 `rm -rf` 命令形式；目录隔离另行配置

创建项目根目录下的 `.claude/settings.json`：

```json
{
  "permissions": {
    "allow": [
      "Bash(npm test)",
      "Bash(npm run lint)",
      "Bash(git status)",
      "Read",
      "Glob",
      "Grep"
    ],
    "deny": [
      "Bash(npm publish *)",
      "Bash(rm -rf *)"
    ]
  }
}
```

**解析规则：**

- `Bash(npm test)` -- 精确匹配，仅允许 `npm test` 这一条命令
- `Bash(git status)` -- 只描述这一条命令的允许范围，不授权 `push` 或其他 Git 操作
- `Read` -- 无 `ruleContent`，表示允许所有 Read 工具调用
- `Bash(npm publish *)` -- 覆盖本节匹配语义下的裸命令及带参数形式；仍要检查复合命令与其他发布入口

这份配置演示命令规则，不能实现“只允许删除 node_modules”的路径策略。相同操作可以通过脚本、其他命令或不同写法完成，目录限制应由路径检查、沙箱或系统权限配合实现。规则要用允许样本和拒绝样本分别验证：

| 常见翻车 | 正确做法 |
|:--------:|------|
| 先挑宽松的模式，再一条条补 allow，越补越宽 | 先写 deny 清单，再按场景挑模式（4.3） |
| 用整个 `npm` 前缀授权测试 | 缩到所需命令，并检查项目脚本及复合命令（4.4.2） |
| 嫌确认烦，整天挂 `bypassPermissions` 模式 | 真要 bypass，也得留 deny 规则和审计日志（4.3.4） |
| 团队规则和个人偏好混写进同一份 `settings.json` | 团队的进 `.claude/settings.json`，个人的走 `.claude/settings.local.json`（4.5） |
| 配完不验，出事全靠回忆 | 拿一条具体命令按四阶段走一遍，看是哪个阶段拍的板（4.1） |

> **交叉引用：** 护栏在另一套 harness 上怎么落地，参见 omp 分册第 31 章《安全：信任、无扩展与秘密遮罩》。

如果你希望规则仅在本地生效（不提交到 Git），可以改用 `.claude/settings.local.json`，其配置格式相同，但 `.gitignore` 默认排除它。

### 练习 2：更精细的通配符控制

更精细的控制可以使用通配符：

```json
{
  "permissions": {
    "allow": [
      "Bash(npm run *)",
      "Bash(npx eslint *)"
    ],
    "deny": [
      "Bash(npm publish *)",
      "Bash(* > /etc/*)"
    ]
  }
}
```

`Bash(npm run *)` 扩大到多个项目脚本，脚本可以执行任意项目代码。`Bash(* > /etc/*)` 只能覆盖相应的文本形式，不能拦住经由 `tee`、脚本或其他接口完成的所有写入。不要把命令文本匹配当成文件系统隔离。

**思考题：** `Bash(npm run *)` 是否也会匹配 `npm run`（不带子命令）？为什么？提示：回顾 4.4.1 节中关于尾部通配符的讨论。

### 练习 3：企业级安全配置模板

为一个使用 Claude Code 的开发团队设计安全配置。要求：

1. 团队成员可以在项目目录下自由读写代码
2. 禁止修改 `.github/workflows/` 下的 CI 配置
3. 禁止执行 `npm publish`、`docker push` 等发布操作
4. 允许运行 `npm test`、`npm run build`、`npm run lint`
5. 禁止访问 `/etc`、`/var` 等系统目录

尝试分别设计 `.claude/settings.json`（团队共享，提交到版本控制）和 `.claude/settings.local.json`（个人偏好，不提交到版本控制）的内容。

**提示：** 先确定实际需要的操作，再逐项授权。为路径、命令和项目脚本分别设计测试；检查不同入口是否能完成同一受限操作。团队可修改的项目配置也不能单独承担管理员强制策略的职责。

### 练习 4：权限决策流的情景分析

分析以下场景中权限管线的决策路径：

**场景 A：** 用户在 default 模式下请求 `Bash(npm test)`，且 `.claude/settings.json` 中配置了 `"allow": ["Bash(npm test)"]`。

**场景 B：** 用户在 auto 模式下请求 `Bash(curl https://api.example.com/data)`，且没有相关规则。

**场景 C：** 用户在 bypass 模式下请求 `Bash(rm -rf /tmp/test)`，且 `.claude/settings.json` 中配置了 `"deny": ["Bash(rm -rf *)"]`。

**场景 D：** 子智能体（bubble 模式）请求 `FileWriteTool` 写入敏感配置文件。

对每个场景，画出权限管线四阶段的决策路径，说明最终结果和原因。

### 随书实验：拒绝与待确认都不执行

运行 `python examples/harness/tool_roundtrip.py`，检查 `deny`、`ask` 和 `invalid` 三行：执行次数和预留数都应为 0。`ask` 返回 `permission_required`，表示这个无交互实验尚未取得授权；它没有等待一段时间后自动放行的逻辑。

接着检查 [实验中的权限边界](../examples/harness/tool-roundtrip.md)：非法数量在策略函数之前被拒绝，策略收到的是校验参数的副本。若策略尝试偷偷把预留数量从 2 改成 5，实际执行仍应使用 2。这个限制方便观察“批准对象与执行对象一致”，但没有实现生产系统的身份鉴别、权限撤销或持久审批队列。

下面的短例只比较字符串，不会执行任何 Shell 命令。它会把 `git status; ...` 之类的复合字符串误当作允许，因此不能接在真实命令执行器前作为鉴权代码。

**最小可运行案例：** 用两条前缀规则演示 allow / deny / ask（Python 3.12 标准库，无第三方依赖；这是教学简化模型，不是 Claude Code 源码）。把代码存成 `case.py` 后运行 `python case.py`。

**版本锁：** Python 3.12 标准库，无第三方依赖。
**预期结果：** 三行，分别以 `allow`、`deny`、`ask` 收尾
**前置：** 第 3 章的工具调用；**回链：** 第 2 章的 `ask` 分支（无人应答即拒绝）

```python
# exercise: ch04
# expected:
# Bash(git status) -> allow
# Bash(rm -rf /) -> deny
# Bash(npm test) -> ask
RULES = {"git ": "allow", "rm ": "deny"}
def decide(call):
    inner = call[5:-1]
    for prefix, verdict in RULES.items():
        if inner.startswith(prefix):
            return verdict
    return "ask"
for call in ("Bash(git status)", "Bash(rm -rf /)", "Bash(npm test)"):
    print(f"{call} -> {decide(call)}")
```

---

## 关键要点总结

1. **分开数据校验与授权**：参数不合法就返回错误，授权不能修复参数。合法请求按规则与上下文判定，有终局决定就短路；未决请求进入确认路径。

2. **优先级铁律**：deny 规则的优先级最高，始终在 allow 规则之前检查。即使用户配置了 `bypassPermissions` 模式，deny 规则和 safetyCheck 仍然生效。

3. **权限快照有作用范围**：新对象和 `readonly` 有助于约束更新方式，但仍需检查嵌套引用、规则版本与执行前复核。

4. **ResolveOnce 保证一次领取**：在同一执行上下文中同步检查并置位，最多一个回调获胜；谁获胜取决于调度。它不承担跨进程去重。

5. **模式代表不同处理路径**：`default`、`plan`、`auto`、`bypassPermissions` 与内部 `bubble` 各有职责，不能只按一个从严到宽的刻度选择。核对当前版本、配置和实际决策记录。

6. **Bash 工具的精细控制**：支持精确匹配、前缀匹配（`:*` 语法）和通配符匹配三种规则格式，以及投机性分类器自动审批。BashTool 的权限系统是整个管线中最复杂的部分，因为 Shell 命令的组合性和表达力远超其他工具类型。

7. **区分生效与持久化**：内存更新影响当前会话，文件写入影响重启后的配置。需要分别报告两者是否成功，避免界面声称“永久允许”而规则没有落盘。

8. **企业级安全的关键**：在团队环境中，通过项目级 `settings.json`（共享）和本地 `settings.local.json`（个人）的组合配置，结合 deny 优先的规则体系，可以构建覆盖从个人开发到团队协作的安全策略。

> ①沿四阶段流程查清一次调用为什么得到 allow、ask 或 deny。②核对 deny 规则与 safetyCheck，不把 bypassPermissions 当作跳过全部检查。③分别维护团队共享设置与个人本地设置，并用具体命令验证生效结果。

第二部分逐个子系统拆开：上下文管理的压缩策略、缓存感知设计的实现细节、流式架构的错误恢复机制。这些子系统共同构成 Agent Harness 的工程基础设施。
