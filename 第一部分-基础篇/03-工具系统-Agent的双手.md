# 第3章：工具系统 -- Agent 的双手

> **开门一句话：**工具的名称、Schema、权限、执行与渲染构成共同契约，调度器据此安排调用。

> "If all you have is a hammer, everything looks like a nail."
> -- Abraham Maslow

**学习目标：** 读完这章，你能：

- 拿到 55 个已注册工具里的任何一个，认出五要素分别写在哪儿，说清少一条会在什么时候炸
- 用 `buildTool` 加一个自定义工具：schema、权限、执行、渲染各归各位，并跑通一次调用
- 给一串工具调用排出并发批次，说清哪些能同批、哪些必须排队，并讲出 StreamingToolExecutor 四个阶段各卡住什么

**难度定位：**主干章：3.1 是起步（五要素协议）；3.2、3.4 是主干；3.3 逐个拆核心工具，篇幅最长，标了进阶，初读可以只挑你常用的几个看，剩下的连同实战练习留给第二遍。

---

假设 Agent 要读三个文件，再改其中一个。独立读取可以并行；依赖修改结果的读取则必须等写入结束。用户中断时，调度器还要停止启动后续任务，并确认运行中的任务是否退出。本章围绕这些具体问题，追踪工具从定义到执行的过程。

只有一个 Bash 工具时，读文件用 `cat`，搜索用 `grep`，编辑用 `sed`。能跑，但每一步都要绕开类型检查。本书分析基线登记了 55 个专门化工具（清单见附录 B），每个把输入约束、权限和执行语义写在自己的定义里。这是注册清单的口径，不是每次模型请求都会收到的工具数。

## 3.1 工具定义协议

Claude Code 的每个工具都遵循一个统一的类型契约 -- `Tool<Input, Output, Progress>`。这个契约定义在工具类型核心模块中，每个工具都围绕名称、Schema、权限、执行和渲染五个维度定义自己。

类型接口能要求开发者提供必要字段，并检查输入、输出和进度数据的形状。但权限方法是否放得过宽、并发标记是否正确，编译器无法代为判断。这些语义需要代码审查和执行测试。

### 核心类型：Tool、Tools、ToolDef、buildTool

<!-- block: ch03.b-8c01f6c7 -->
`Tool` 类型是一个泛型接口，接受三个类型参数：

- `Input extends AnyObject`：使用 Zod schema 定义的工具输入类型，确保每个工具的输入都是一个结构化对象。
- `Output`：工具的输出类型，自由定义。
- `P extends ToolProgressData`：工具的进度数据类型，用于流式反馈。

<!-- block: ch03.tool-generics -->
三个泛型参数分别约束输入、输出和进度事件，便于独立检查。省略专门的进度类型并不会让进度报告变得不可能，但会失去这一层针对事件数据的静态约束。

<!-- block: ch03.b-4f610843 -->
每个工具必须实现的五要素如下：

```mermaid
flowchart TD
    subgraph protocol["Tool 五要素协议"]
        name["要素一：名称与别名<br/>唯一名称标识符 + 可选别名<br/>支持向后兼容"]
        schema["要素二：Zod Schema<br/>运行时验证 + API 通信<br/>类型安全屏障"]
        perm["要素三：权限模型<br/>validateInput → hasPermissions → checkPermissions<br/>三层分层检查"]
        exec["要素四：执行逻辑<br/>核心执行方法 + contextModifier<br/>上下文修改通道"]
        ui["要素五：UI 渲染<br/>六个渲染方法覆盖完整生命周期<br/>React 组件深度集成"]
    end

    name --> schema --> perm --> exec --> ui

    classDef element fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    class name,schema,perm,exec,ui element
```

**要素一：名称与别名**

每个工具拥有一个唯一的名称标识符，以及可选的别名用于向后兼容。当工具重命名时，旧名称可以通过别名继续匹配。工具查找函数同时检查主名称和别名。

工具改名时，可以保留旧名作为兼容别名，并测试既有配置和历史消息仍能解析。如果要移除旧名，应规定弃用窗口与迁移方式；别名不必永久累积，但删除不能默默发生。

**要素二：Zod Schema**

每个工具使用 Zod 定义其输入参数的 schema。Zod schema 承担了双重职责：

<!-- block: ch03.b-fcffa808 -->
1. **运行时验证**：在工具执行之前，LLM 生成的参数经过 Zod 解析，确保类型和约束的正确性。按"不要信任外部输入"的原则，LLM 的输出不可控，工具必须自我保护。
2. **API 通信**：Zod schema 通过转换层生成 JSON Schema 发送给 API，让模型知道每个参数的含义和约束。参数描述就写在 Zod schema 的 `describe()` 调用里。

> **交叉引用：** 第 4 章把输入校验与权限判断分开：Schema 检查结构，工具验证还可检查业务约束；两者通过后，仍需判断调用是否被授权。

**要素三：权限模型**

与执行边界有关的检查分为三个层次：

1. **第一层：输入验证（validateInput）**：在权限检查之前运行，用于拒绝无效输入。这是"数据合法性"检查，与权限无关。
2. **第二层：权限检查（hasPermissionsToUseTool + checkPermissions）**：包含工具特定的权限逻辑。不同工具的权限检查粒度不同：Read 工具可能只检查路径是否在允许列表内，而 Bash 工具需要解析命令、评估风险等级。
3. **第三层：运行时属性判断**：影响工具的并发调度策略。例如 `isConcurrencySafe()` 标记工具是否可以并行执行。

<!-- block: ch03.b-00afc370 -->
关注点分离在这里体现为三个不同的问题：参数是否可用、动作是否被允许、调用之间是否会冲突。通过其中一层不能推导其他层通过；校验后的对象、批准的对象和真正执行的对象也必须保持一致。

**要素四：执行逻辑**

这是工具的核心执行方法。它接收解析后的输入参数、工具使用上下文、权限检查函数、父消息引用和一个可选的进度回调。返回的结果携带输出数据和可选的上下文修改器。

上下文修改器（contextModifier）让工具跑完再改上下文（如更新文件缓存），这是工具影响后续行为的关键通道。例如，FileWriteTool 在写入文件后会通过 contextModifier 更新文件状态缓存，后面的 FileReadTool 就能读到最新内容。

**要素五：UI 渲染**

工具拥有丰富的渲染方法集合，覆盖了完整的 UI 生命周期：

- `renderToolUseMessage`：工具调用开始时展示（如 "Reading src/foo.ts"）
- `renderToolUseProgressMessage`：工具执行中的进度展示
- `renderToolResultMessage`：工具结果展示
- `renderToolUseRejectedMessage`：权限遭拒时的展示
- `renderToolUseErrorMessage`：执行出错时的展示
- `renderGroupedToolUse`：多个并行工具的分组展示

每个渲染方法都返回 `React.ReactNode`，工具系统就此接进 React 的渲染管线。工具的 UI 表现能像 React 组件一样灵活，进度条、颜色高亮、折叠面板、表格布局都能写成组件。

六个渲染方法合起来，覆盖工具调用的"生老病死"：开始（renderToolUseMessage）、进行中（renderToolUseProgressMessage）、成功（renderToolResultMessage）、驳回（renderToolUseRejectedMessage）、出错（renderToolUseErrorMessage），以及并行执行时的分组展示（renderGroupedToolUse）。

<!-- block: ch03.b-e8a9e023 -->
### buildTool 工厂函数

`buildTool` 是创建工具的标准工厂函数。它接收一个部分工具定义，自动填充安全默认值。这些默认值遵循"fail-closed"原则：安全性相关的方法（如并发安全判断、只读判断）默认为 false，工具必须显式声明自己安全才能享受并发等优化。

例如，新工具没有声明并发安全时，调度器先把它单独排队。这样会牺牲一些吞吐，却不会仅因开发者漏填字段就把它并入并发批次。这个默认值只约束调度，不代表工具已经通过权限审查。

类型系统通过类型计算，让开发者只需提供必要字段，而工厂函数的返回类型保证完整的工具接口。如果开发者在定义中提供了某个方法，类型系统会使用开发者提供的签名；如果省略了，则使用默认签名。工程实践中，简单工具只需几行代码，复杂工具可以完全自定义。

---

## 3.2 工具注册与动态发现

### getAllBaseTools()：登记、送达与执行

先沿着同一张“预留库存”工具卡看三幕：目录中有它，本次请求提供了它，执行入口却拒绝了它。

```ill
ch03-tool-bench
```

**从左到右读图：**左边目录里有查询库存（眼睛）与预留库存（盒子）两张卡；中间只把预留卡放进请求；右边同一张卡遇到关闭的锁，调用被拒绝，库存未变。图示只解释这条路径，执行成功与业务失败留到下面的实验比较。

`getAllBaseTools()` 汇集内建工具，是后续筛选的起点。注册清单、本次请求提供的定义，以及执行时获准的调用，回答的是三个不同的问题。按功能分类，核心工具清单如下：

<!-- block: ch03.b-86a622f2 -->
| 类别 | 工具 | 职责 | 并发安全 |
|------|------|------|---------|
| 执行 | BashTool | 运行 Shell 命令 | 否（副作用） |
| 文件 | FileReadTool, FileEditTool, FileWriteTool | 读取、编辑、写入文件 | Read 是，Edit/Write 否 |
| 搜索 | GlobTool, GrepTool | 文件名模式匹配、内容搜索 | 是 |
| 笔记本 | NotebookEditTool | Jupyter Notebook 编辑 | 否 |
| 网络 | WebFetchTool, WebSearchTool | 获取 URL 内容、网络搜索 | 是 |
| 智能 | AgentTool | 子智能体入口 | 否 |
| 任务 | TodoWriteTool, TaskCreateTool 等 | 任务管理 | 视具体工具而定 |
| 规划 | EnterPlanModeTool, ExitPlanModeV2Tool | 计划模式切换 | 否 |
| 交互 | AskUserQuestionTool | 向用户提问 | 否（需要用户响应） |
| 技能 | SkillTool | 调用 slash command 技能 | 否 |
| 配置 | ConfigTool | 修改配置 | 否 |
| MCP | ListMcpResourcesTool, ReadMcpResourceTool | MCP 资源访问 | 是 |
| 工作树 | EnterWorktreeTool, ExitWorktreeTool | Git worktree 管理 | 否 |
| 通知 | BriefTool | 消息发送 | 否 |
| 搜索发现 | ToolSearchTool | 延迟工具发现 | 是 |

> **读表方法：** 这里是按类别选出的工具表，不能据此估算所有调用中有多少可并行。并发标记是调度器消费的元数据；某次读取是否依赖前一次写入、是否争用缓存或配额，还需要结合具体任务判断。

### 登记、送达、执行：分别看什么证据

<!-- block: ch03.tool-visibility -->
| 要回答的问题 | 检查的证据 | 不能据此推断 |
| --- | --- | --- |
| 程序登记了哪些工具？ | 固定版本的工具定义、注册条件与 MCP 配置 | 每个工具都进入了这一次请求 |
| 这次请求提供了什么？ | 该次请求的工具定义，以及延迟发现的加载记录 | 会话初始化清单等于每轮完整 schema；模型一定会选中它 |
| 这次调用发生了什么？ | 调用参数、权限判定、工具结果与实际状态 | 获准就一定成功；结果缺失就一定没有副作用 |

官方 Python Agent SDK 的 [`ClaudeAgentOptions`](https://github.com/anthropics/claude-agent-sdk-python/blob/0e89b298e771259378a6cd3734e00d323dff5703/src/claude_agent_sdk/types.py) 把两个容易混淆的选项分开：`tools` 选择可用的**内建**工具，`tools=[]` 关闭内建工具；`allowed_tools` 列出无需询问即可获准的调用范围，不是完整的可用工具白名单。MCP 由另外的配置接入，不能用 `tools=[]` 推导“整个会话没有任何工具”。这里核对的是 SDK 选项契约，不是闭源 CLI 的全部过滤实现。

### 离线小实验：看得见，仍可能不能执行

在本书仓库根目录运行：

```bash
python examples/harness/tool_visibility.py
```

脚本用标准库模拟登记表、请求与执行入口，不调用模型。每组从 5 本库存开始，登记 `stock`、`reserve` 两个工具；本次只提供一个，脚本始终尝试预留。先比较下面两行：

```text
deny: registered=2 offered=1 executions=0 remaining=5 result=permission_denied
allow: registered=2 offered=1 executions=1 remaining=3 result=ok
```

同样是“登记两个、提供一个”，拒绝时未执行，批准后才扣掉 2 本。其余三组分别展示：本次未提供的工具被宿主拦下、等待确认时不执行、获准后因库存不足失败。`executions` 记录进入执行函数的次数，不是成功次数。完整步骤与局限见[随书实验](../examples/harness/tool-visibility.md)。

<!-- block: ch03.b-cd617d45 -->
### 死代码消除在工具注册中的应用

<!-- block: ch03.b-cfe9eded -->
死代码消除依赖编译期可判断的条件；工具注册还可能受运行期条件控制。构建器能够静态求值、且不存在其他可达引用时，未启用分支才可能被消除；运行时返回 `false` 只说明工具未注册，不能证明模块没有进入产物。

<!-- block: ch03.b-b5c7ce30 -->
功能开关不必然触发 tree-shaking。核对具体工具是否被排除，应查看固定版本的构建配置与输出文件。需要区分“未向模型暴露”“运行时禁用”和“构建中不存在”，三者的范围不同。

减少未使用模块可以缩小产物和暴露面，但不能替代运行时鉴权。即便客户端没有某个工具，服务端接口仍须独立检查权限。

在工具注册函数中，条件注册使用展开运算符，根据运行环境和功能开关决定是否加入特定工具。

### ToolSearchTool 延迟发现机制

<!-- block: ch03.b-70130a7e -->
延迟工具发现（deferred tool discovery）的核心是把“知道有这项能力”与“加载完整 schema”分开：请求先提供发现入口，需要某项工具时再加载定义。是否启用不能只看工具个数，还要核对当前版本、配置、模型与部署环境；也不能把所有版本的初始请求都概括为“只发送名称列表”。

可以把它想成先查目录、再翻到具体页面。目录解决发现问题，具体页面提供参数约束；发现入口、已加载工具与仍待发现的工具可以同时存在。

**配置边界（2026-11-30 文档核对）：**[官方 MCP 文档](https://code.claude.com/docs/en/mcp#configure-tool-search)区分按需加载、阈值模式与关闭搜索。`ENABLE_TOOL_SEARCH=false` 关闭延迟加载；`auto` / `auto:N` 根据可延迟工具定义占上下文窗口的比例决定是否启用，不是按工具数量计数。模型或部署环境不支持时可能回退到预先加载。因此，“MCP 工具总是延迟”不是通用规则。本段补充现行配置边界，不把它倒推为本书历史基线的默认行为；排查时应记录版本、环境变量与实际加载结果。

<!-- block: ch03.b-62e9add3 -->
延迟发现可以节省初始 prompt 的空间：MCP 服务器注册了数十个工具时，不必一开始就向 API 发送全部完整 schema，模型需要某个工具时再加载。实际节省多少，取决于工具定义的长度和本次任务用到的工具。

工具 schema 本身也占 token，但相同数量的工具可以有很不一样的描述长度与参数结构。比较成本时，应记录实际加载的定义、发现请求次数和用量；不能仅由工具数量推算节省金额。

### 工具过滤管线

从 `getAllBaseTools()` 到发送给 API 的工具定义，可以按下面几层检查。图用于区分职责，不承诺所有版本都采用相同的内部执行顺序；涉及延迟发现时，还要区分发现入口与本次已加载的完整定义。

```mermaid
flowchart TB
    all["getAllBaseTools()<br/>内建注册候选"] --> mode["模式与配置<br/>选择可用范围"]
    mode --> deny["拒绝规则<br/>核对是否移除定义"]
    deny --> enabled["启用状态检查<br/>过滤未启用工具"]
    enabled --> pool["工具池组装<br/>合并内建 + MCP<br/>处理名称与加载策略"]
    pool --> api["本次请求提供的定义<br/>含发现入口或已加载工具"]

    classDef filter fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef result fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    class all,mode,deny,enabled,pool filter
    class api result
```

<!-- block: ch03.b-547be657 -->
1. **模式与配置**：检查运行模式、显式工具配置及环境能力。不要仅凭“简单模式”或“受限环境”的名称推断固定工具集合；把配置与本次实际提供的定义对照。
2. **拒绝规则**：区分整工具拒绝（blanket deny）与针对特定参数的拒绝。是否移除请求中的定义还与版本和发现机制有关；拒绝某次调用不能直接证明模型没见过这个工具。
3. **启用状态检查**：过滤掉未启用的工具。
4. **工具池组装**：核对名称冲突、顺序与加载策略。稳定排序有助于保持请求一致，但本地列表顺序变化不必然改变最终请求。[官方缓存说明](https://code.claude.com/docs/en/prompt-caching)强调前缀匹配：实际缓存前缀中的定义或顺序变化会影响复用，变化位于断点之后或定义仍被延迟时，影响可能不同。判断缓存失效应结合实际请求与缓存读取用量，不能直接断言“顺序一变，整次请求就失去缓存”。

> **交叉引用：** 第 4 章继续讨论执行时鉴权。过滤工具列表能减少模型可见的能力，但来自旧消息、外部客户端或伪造输入的调用仍须在执行入口检查。

---

## 3.3 核心工具深度解析

### BashTool：命令执行的瑞士军刀

BashTool 是 Claude Code 里最复杂的工具。它不是简单的 Shell 执行器，身上叠了多层安全防护。如果工具系统是 Agent 的双手，BashTool 就是其中最有力的那只手，也是最要管住的那只。

BashTool 的特别之处有四处。先看这张图，再逐条说：

```mermaid
flowchart LR
    bt["BashTool"] --> err["错误传播<br/>核对失败类别<br/>按策略取消相关任务"]
    bt --> cut["中断行为<br/>请求取消后<br/>确认退出与副作用"]
    bt --> sem["语义分析<br/>先判断命令是搜索还是读取<br/>再决定界面怎么折叠"]
    bt --> box["沙盒集成<br/>bypass 权限模式下<br/>仍能限制文件系统访问"]

    classDef core fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    classDef leaf fill:#fff3cd,stroke:#f39c12,color:#664d03
    class bt core
    class err,cut,sem,box leaf
```

<!-- block: ch03.b-61c799a2 -->
- **错误传播**：执行器可以在一条命令失败后请求取消同组调用。这种快速失败策略不能证明所有 Bash 错误都意味着环境损坏。设计自己的执行器时，应区分输入错误、业务失败和共享基础设施故障，再决定取消哪些任务。

- **中断行为**：工具可以定义中断时的处理方式。需要检查取消信号是否传到子进程、是否等待退出，以及未完成的写入如何报告；不能从“这是测试”或“这是安装”直接推导立即停止还是继续运行。

- **语义分析**：BashTool 会解析命令的 AST、再做语义分析，判断命令是否为搜索/读取操作（`isSearchOrReadCommand`），用于 UI 折叠展示。工具在这里不止是把命令转手交给 shell 的管道：它先读懂命令在做什么，再决定界面怎么收放。

- **沙盒集成**：通过 `--dangerouslyDisableSandbox` 参数和沙盒配置，控制命令执行的安全边界。沙盒是 BashTool 的"安全网"：即使在 bypass 权限模式下，沙盒仍然可以限制命令的文件系统访问范围。

### 文件三件套：FileReadTool、FileEditTool、FileWriteTool

这三个工具分别处理读取、片段替换和整文件写入。删除通常借助 Bash 等其他入口完成；这里的接口划分本身不能证明删除一定经过更严格的权限检查，仍要检查实际规则与执行路径。

**FileReadTool** 负责读取文件内容，并维护读取记录等状态。缓存能帮助判断哪些内容曾进入上下文，但“读过”不等于“之后永远不用再读”。分析缓存时，应查清命中条件、文件变化检测和失效路径。

**FileEditTool** 按 `old_string -> new_string` 替换内容。按内容定位可以避免单纯依赖行号，但仍要处理目标不唯一、内容已改变和读取后再次被修改的情况。

<!-- block: ch03.b-b075e65d -->
- **为什么不用行号？** 行号是脆弱的：如果在读取和编辑之间，另一个工具（或用户）动了文件，行号可能已经偏移，编辑就落到错误的位置。
- **为什么用精确字符串匹配？** 当行号移动而目标片段仍唯一存在时，编辑仍能找到位置。它不天然幂等：第一次替换后旧片段可能已消失，再执行一次可能报错；若旧片段还出现在别处，也可能改到另一处。

<!-- block: ch03.b-e503443c -->
FileEditTool 的 `isDestructive` 方法会根据编辑内容判断是否为破坏性操作（如删除大量代码）。这种上下文感知的破坏性判断比简单的"写入即破坏性"标签更加精确。

**FileWriteTool** 负责创建或完全覆写文件。与片段替换相比，它影响的范围更大，因此审核时应展示完整差异并核对目标版本。实际允许与否取决于权限模式、路径规则和上下文，不能概括成 Write 永远比 Edit 检查更严。

三个工具都带 `contextModifier`，在执行后更新文件状态缓存，后续的工具调用和内存附件注入就能看到最新的文件状态。

```mermaid
flowchart LR
    t0["文件三件套<br/>Create / Read / Update<br/>独缺 Delete"] --> rd["FileReadTool<br/>记住哪些文件读过<br/>核对读取记录与失效条件"]
    t0 --> ed["FileEditTool<br/>old_string → new_string<br/>按内容定位，不怕行号偏移"]
    t0 --> wr["FileWriteTool<br/>整文件覆写<br/>核对路径、权限与版本"]
    t0 -.-> rm["删除不在三件套里<br/>改走 BashTool 的 rm"]

    classDef trio fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef light fill:#f0fdf4,stroke:#22c55e,color:#166534
    classDef heavy fill:#fef2f2,stroke:#ef4444,color:#991b1b
    class t0 trio
    class rd,ed light
    class wr,rm heavy
```

<!-- block: ch03.b-275ecc1e -->
按最小权限原则，选择任务所需范围内的工具：改一个片段时优先使用可检查的局部编辑；只读文件时使用专门的读取接口。这样更容易描述权限和审核差异，但不保证每次都比其他接口更快。

### 搜索双雄：GlobTool 与 GrepTool

**GlobTool** 使用文件名模式匹配查找文件，底层使用 `fast-glob` 库。它返回匹配的文件路径列表，支持 ignore 模式和最大结果数限制。

<!-- block: ch03.b-5893ad9f -->
**GrepTool** 使用正则表达式搜索文件内容，底层使用 `ripgrep`。它支持多种输出模式（文件名、内容行、计数），以及丰富的过滤选项（文件类型、glob 模式等）。

这两桩搜索没有交给 BashTool 代劳。BashTool 虽然也能用 `find` 和 `grep` 命令做出类似结果，但专门的搜索工具有几个优势：

1. **结构化输出**：搜索工具返回结构化的结果列表，而非 Shell 命令的文本输出。模型可以更准确地解析结构化数据。
2. **权限控制**：搜索工具默认是只读的，权限检查更宽松。如果每次搜索都需要通过 BashTool，用户将面临更多的权限确认提示。
3. **性能优化**：专门的搜索工具可以针对特定场景优化（如限制结果数量、并行搜索），而 Shell 命令的优化空间有限。

当 Ant 原生构建中嵌入了专用的快速搜索工具时，Claude Code 会关掉 GlobTool 和 GrepTool，因为 Shell 里的 `find` 和 `grep` 已经别名到这些快速工具，BashTool 可以直接使用它们。

### AgentTool：子智能体入口

<!-- block: ch03.b-609ffc7f -->
AgentTool 是 Claude Code 多智能体协作的核心工具。它允许主智能体生成子智能体来处理子任务。子智能体拥有独立的上下文窗口和工具集，执行完成后将结果返回给主智能体。

AgentTool 在工具系统中有几个特殊属性：
<!-- block: ch03.b-f7f89dc9 -->
- 它可能带有 `alwaysLoad` 标记，确保在 ToolSearch 启用时仍然在第一轮可见。这是因为子智能体是处理复杂任务的关键能力，不该让延迟发现机制把它藏起来。
- 子智能体通过 `createSubagentContext` 创建独立的 `ToolUseContext`，继承父上下文的部分状态（如权限规则）但拥有独立的消息列表。子智能体不会意外修改父智能体的状态。
- 子智能体的结果通过 `TaskOutputTool` 暴露给主智能体。

---

## 3.4 工具编排引擎

工具编排引擎是工具系统的"指挥中心"。它决定多个工具调用怎么排队、怎么跑、结果怎么收回来。编排引擎要同时顾住三个目标：**并行性**（尽可能并行执行以提高速度）、**安全性**（避免并发执行导致的数据竞争）和**顺序性**（保证结果的产出顺序与请求顺序一致）。

### runTools() 函数与并发分区

工具编排的核心逻辑在工具编排模块中。`runTools` 函数是一个异步生成器，负责调度一批工具调用的执行。

<!-- block: ch03.b-6ba1c508 -->
它按 **并发分区**（concurrency partitioning）来排工具：

1. 首先将所有工具调用按顺序划分为批次。
2. 每个批次要么是一组连续的并发安全工具，要么是一个单独的非安全工具。
3. 并发安全批次并行执行。
4. 非安全批次串行执行。

分区算法的核心逻辑：遍历所有工具调用，检查每个工具的并发安全属性。如果当前工具安全且前一个批次也安全，则合并到同一批次；否则开启新批次。

调度器按工具声明的并发属性分批，不会自动推导业务依赖。如果声明错误，或两个“只读”调用共享可变缓存，分批算法仍可能得到不合适的安排。多个并行读取也不构成同一时刻的快照。下面的图展示调用如何入队、分批、执行和交付。

```ill
ch03-tool-pipeline
```

举例来说，如果模型请求了四个工具调用：`[Read(a.ts), Read(b.ts), Bash(ls), Read(c.ts)]`，分区结果为：

```mermaid
flowchart LR
    subgraph input["输入序列"]
        direction LR
        t1["Read(a.ts)<br/>安全=是"] ~~~ t2["Read(b.ts)<br/>安全=是"] ~~~ t3["Bash(ls)<br/>安全=否"] ~~~ t4["Read(c.ts)<br/>安全=是"]
    end

    subgraph b1["Batch 1: 并发安全 = true — 并行执行"]
        direction LR
        b1a["Read(a.ts)"] ~~~ b1b["Read(b.ts)"]
    end

    subgraph b2["Batch 2: 并发安全 = false — 串行执行"]
        b2a["Bash(ls)"]
    end

    subgraph b3["Batch 3: 并发安全 = true — 并行执行"]
        b3a["Read(c.ts)"]
    end

    input --> b1 --> b2 --> b3

    classDef safe fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    classDef unsafe fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    class t1,t2,t4,b1,b1a,b1b,b3,b3a safe
    class t3,b2,b2a unsafe
```

```mermaid
flowchart LR
    subgraph timeline["执行时间线"]
        direction LR
        batch1["Batch 1: Read(a.ts) ‖ Read(b.ts)"]
        batch2["Batch 2: Bash(ls)"]
        batch3["Batch 3: Read(c.ts)"]
    end

    batch1 --> batch2 --> batch3

    note["注意：Batch 3 必须等 Batch 2 完成<br/>因为 Bash 可能有副作用"]

    classDef batch fill:#f0f7ff,stroke:#3b82f6,stroke-width:2px,color:#1e3a5f
    class batch1,batch2,batch3 batch
```

并发执行的并发度上限由环境变量控制，默认为 10。

> **读例子的前提：** 这里假设 Bash 被保守标记为非并发安全，所以即使具体命令是 `ls`，调度器仍单独安排它。这不表示 `ls` 必然修改文件。批次之间的等待只建立本调度器的先后关系，不能阻止其他进程同时修改 `c.ts`。

### StreamingToolExecutor 流式执行

<!-- block: ch03.b-0d31e19e -->
`StreamingToolExecutor` 可以在完整模型响应到齐前启动已就绪的工具。这里的“就绪”包括：调用块完整、参数可解析、校验与权限检查通过、并发条件满足。SDK 的 `input_json_delta.partial_json` 只是片段，不能直接作为可执行参数。参见 [SDK v0.75.0 的增量类型](https://github.com/anthropics/anthropic-sdk-python/blob/2eb941512885bdea844cb46e3f93b60ffa51973b/src/anthropic/types/input_json_delta.py)。

先把比较条件固定，再谈快了多少。下面是一个手算示例：五个工具互不依赖，并发上限为 5，每个执行 1 秒；完整参数依次在 0.4、0.8、1.2、1.6、2.0 秒到齐，模型响应在 2.0 秒结束。忽略调度与鉴权开销。

| 调用 | 参数完整时刻 | 流式启动后的完成时刻 | 等响应结束再并发执行 |
| --- | --- | --- | --- |
| A | 0.4 秒 | 1.4 秒 | 3.0 秒 |
| B | 0.8 秒 | 1.8 秒 | 3.0 秒 |
| C | 1.2 秒 | 2.2 秒 | 3.0 秒 |
| D | 1.6 秒 | 2.6 秒 | 3.0 秒 |
| E | 2.0 秒 | 3.0 秒 | 3.0 秒 |

在这些假设下，首个可交付结果从 3.0 秒提前到 1.4 秒，全部完成仍是 3.0 秒。总时长由最后一条路径决定；若耗时最长的工具较早就绪，流式启动才可能缩短这条路径。串行工具、并发限额、权限等待与结果排序还会改变时间线。因此，报告性能时至少分别记录首个结果时间和整批完成时间，不把串行批处理与并发流式执行混为同一项优化。

每个进入追踪的工具经历四个阶段。特别要分清“执行完成”和“结果已经交给上层”：前者只说明结果已收集，后者才说明接收方拿到了它。

| 阶段与状态名 | 当前状态与后续条件 |
| --- | --- |
| 排队<br/>`queued` | 调用已入队，尚未启动。参数与授权有效，且自身、在途调用满足并发条件并有剩余容量时，才进入执行。 |
| 执行<br/>`executing` | 工具已启动，可持续报告进度。执行完成或失败后，形成输出或错误。 |
| 完成<br/>`completed` | 已保存结果，等待调度器规定的交付位置。此时上层可能还未收到结果。 |
| 已交付<br/>`yielded` | 结果已交给上层消费者，本次调用的交付流程结束。 |

例如 B 先执行完，但执行器要求按 A、B 的顺序交付，那么 B 仍停在 `completed`，直到 A 的结果先交出。这个等待不会改变 B 已发生的副作用，也不等于 B 尚未执行。

StreamingToolExecutor 的关键设计决策：

<!-- block: ch03.b-4e9dde41 -->
1. **顺序保证**：执行完成顺序、进度显示顺序和最终结果交付顺序是三件事。执行器可按请求顺序交付结果，代价是后完成的前序任务可能挡住已完成的后序结果。客户端工具协议通过 `tool_use_id` 关联调用与结果，不能把这种调度选择误读为所有 API 都按完成顺序匹配。

2. **错误传播**：是否取消同组任务取决于执行器的策略和任务依赖。Bash 返回非零可能只是一次业务失败，文件读取失败也可能来自整个磁盘不可用。工具类别可以提供默认策略，不能代替错误分类。

3. **进度即时产出**：进度消息可以先于最终结果显示，也可能在不同工具之间交错。两类消息都需要携带调用身份；界面不要靠屏幕上出现的先后来猜测归属。

4. **丢弃机制**：回退时可以废弃旧响应的展示与待执行任务，并请求取消在途工具。但丢弃内存结果不会撤销已写入的文件或已提交的业务动作。重试前应核对执行记录；如何处理“已提交但回执丢失”，见第 15 章的故障恢复实验。

5. **信号传播**：子取消控制器可以表达任务归属，区分取消整轮与取消某个工具。仍须检查控制器的父子关系、取消处理器和清理路径，确认无关任务没有被意外连带取消。

<!-- block: ch03.b-36dc869c -->
别用一个 AbortController 管所有工具的取消：工具 A 失败要取消 B 时，无关的 C 也会被一起掐掉。取消信号要分层，一层管一层。

工具这一层出错的位置很固定，就这几处。下面把常见写法和对应的改法列在一起，括号里标了出处。

| 常见翻车 | 正确做法 |
|:--------:|------|
| 工具函数里自己 `JSON.parse` 模型给的参数 | 执行前交给 Zod schema 校验（3.1 要素二） |
| 一把 Bash 打天下：`cat`、`grep`、`sed` 全包 | 按操作类型分工，Read、Glob、Grep、Edit 各管一段（3.3） |
| 改文件永远用 Write 整份覆盖 | 优先 Edit 做精确改动，Write 留给真要换整份的时候（3.3） |
| 所有工具一律塞进请求，工具一多 token 就涨 | 只带当前用得上的，其余走 ToolSearchTool 延迟发现（3.2） |
| 一个 AbortController 管所有工具的取消 | 取消信号分层，A 失败不牵连无关的 C（3.4） |

> **交叉引用：** 同一双手在另一套 harness 里干活的现场，参见 omp 分册第 8 章《读与找》。

### 工具状态机在对话主循环中的集成

回到对话主循环，工具执行的状态与对话循环的状态紧密集成：

1. **流式执行路径**：启用后，完整且通过检查的调用进入执行队列；调度器在满足并发条件时启动它，并逐步交出结果。后续模型内容可以同时继续到达。

2. **批量执行路径**：在完整响应到达后再分批执行工具，便于先做响应级检查。它可以作为流式执行的后备路径；若此前已有工具产生副作用，切换时仍须核对记录，避免重复执行。

3. **上下文传播**：工具执行后可能修改上下文（如文件缓存更新），这些修改传播回对话循环，影响后续工具的执行环境。上下文传播是"一致性"的关键：如果工具 A 写了文件而缓存没更新，后面的工具 B 就可能拿着旧缓存做决定。

> **交叉引用：** 流式执行路径与第 2 章的对话主循环阶段三和阶段四紧密集成。对流式执行的理解需要结合对话主循环的整体流程图来把握。

---

## 实战练习

**练习 1：把工具契约落实到一个调用**

打开随书 [工具往返实验](../examples/harness/tool-roundtrip.md)。`Inventory` 提供查询 `stock` 和预留 `reserve` 两个工具，`dispatch()` 依次负责查找、校验、策略判断和执行。先比较 `invalid` 与 `deny` 的输出：两者执行次数都为 0，但错误原因应不同。

再把 `quantity` 设为 `true`、字符串 `"2"`、0，或增加未定义的 `admin` 字段，确认都在权限判断之前拒绝。Python 的 `bool` 是 `int` 的子类，这也是示例使用 `type(quantity) is int` 而非宽泛整数判断的原因。

**进阶：** 在同一响应里依次查询库存、预留两本、再次查询。当前实验按顺序执行，应得到 5、预留成功、3。若改成并发，这个结果还能保证吗？先写清数据依赖，再决定是否应加入 `isConcurrencySafe` 之类的标记。

**练习 2：分析并发分区策略**

给定以下工具调用序列：

```text
[GlobTool(*.ts), GrepTool(pattern), BashTool(npm test), FileReadTool(a.ts), FileEditTool(a.ts), GlobTool(*.json)]
```

手动执行 `partitionToolCalls` 的逻辑，画出批次划分结果。然后思考：为什么 FileEditTool 和 GlobTool 不能放在同一个并发批次？

**详细分析：** 画出每个工具的安全标记，然后逐步模拟分区算法的决策过程。在本节给定的并发标记下，批次为：

```text
Batch 1 (并发安全): [GlobTool(*.ts), GrepTool(pattern)]   -- 并行执行
Batch 2 (非安全):   [BashTool(npm test)]                    -- 串行执行
Batch 3 (并发安全): [FileReadTool(a.ts)]                    -- 串行执行（受 Batch 2 影响不能并入 Batch 1）
Batch 4 (非安全):   [FileEditTool(a.ts)]                    -- 串行执行
Batch 5 (并发安全): [GlobTool(*.json)]                      -- 可并行（但只有一个工具）
```

**练习 3：追踪 StreamingToolExecutor 的生命周期**

在 StreamingToolExecutor 的工具入队、工具执行和结果获取环节设置断点。发送一个触发多个并行工具调用的请求（如"搜索所有 TODO 注释并读取相关文件"），观察工具状态如何从 queued 到 executing 到 completed 再到 yielded，以及进度消息如何即时产出。

**扩展观察：** 在工具执行期间按 Ctrl+C，记录哪些任务已完成、哪些收到取消、哪些尚未启动。再核对实际副作用；收到取消请求并不代表该任务从未执行。

**练习 4：评估延迟发现的性能影响**

如果你的环境接入了 MCP 服务器，观察以下两种情况下的 API 调用 token 消耗差异：
- 禁用延迟发现（所有工具 schema 都在初始 prompt 中）
- 启用延迟发现（只有工具名称列表在初始 prompt 中）

记录两种情况下的 input token 数量差异，计算延迟发现为你节省了多少 token。

**最小可运行案例：** 用一张必需参数表复刻工具注册与分派（Python 3.12 标准库，无第三方依赖；这是教学简化模型，不是 Claude Code 源码）。把代码存成 `case.py` 后运行 `python case.py`。

**版本锁：** Python 3.12 标准库，无第三方依赖。
**预期结果：** 两行：`ok: Read` 与 `reject: Write missing content`
**前置：** 第 2 章的循环；**回链：** 第 2 章的 `tool_use` 事件

```python
# exercise: ch03
# expected:
# ok: Read
# reject: Write missing content
TOOLS = {"Read": ["path"], "Write": ["path", "content"]}
def dispatch(name, args):
    missing = [key for key in TOOLS[name] if key not in args]
    return f"reject: {name} missing {','.join(missing)}" if missing else f"ok: {name}"
print(dispatch("Read", {"path": "a.txt"}))
print(dispatch("Write", {"path": "a.txt"}))
```

---

## 关键要点

1. **五要素协议决定工具系统的主干**：名称、Schema、权限、执行、渲染。每个工具围绕这五个维度定义，而 `buildTool` 的默认值让简单工具只需写核心逻辑。协议遵循“显式声明，安全默认”：工具必须主动声明自身安全，否则按不安全处理。

2. **区分构建排除与运行时禁用**：静态条件和可达性决定模块能否被消除，输出产物需要验证。工具列表过滤与服务端授权另有职责。

<!-- block: ch03.b-86ccfc32 -->
3. **并发属性需要证据**：核对调用之间的读写依赖、共享状态和资源上限，再设置并发标记。只读不保证快照一致，也不保证没有资源争用。

<!-- block: ch03.b-8108b397 -->
4. **流式启动需要完整参数**：四阶段状态机区分排队、执行、完成与交付。提前启动可能改善首个结果时间；总时长是否减少，要在相同并发与依赖条件下测量。

5. **工具系统的可扩展性来自类型契约**：`Tool<Input, Output, Progress>` 的泛型设计让每个工具有独立的类型空间，而 `ToolUseContext` 提供了统一的执行环境。添加新工具不需要修改编排引擎的代码——第 1 章讲的"渐进式能力扩展"原则，就在这里兑现了。

> ①新增工具时，写清名称、Schema、权限、执行和渲染五项契约。②根据读写副作用设置并发属性，检查同批调用会不会互相影响。③测试失败与中断路径，确认后续排队工具的处理方式。

下一章讲 Agent 的安全护栏——权限管线。工具系统让 Agent 能动手，权限管线决定哪些动作被允许执行。
