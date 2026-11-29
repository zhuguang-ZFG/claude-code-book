# 第15章：构建你自己的 Agent Harness

> **开门一句话：**从最小对话循环开始，逐步加入工具、权限、上下文、记忆和钩子，再检查取消、错误处理与部署条件。

**难度定位：**进阶。先读第 2—4 章，再按 15.2 的 Step 1–6 理解组件怎样接起来。代码片段是设计骨架，需补齐依赖和错误处理；15.4 的回执丢失实验可独立运行，适合检查自己是否理解恢复边界。15.5 的扩展方向可按需选读。

先看一次冷启动。你把前 14 章拆下来的零件往一起装：对话循环、工具注册、权限检查、上下文压缩。第一遍跑起来，模型问一句、系统答一句，看着能用；可你按一次 Ctrl+C，子进程还在跑；工具报错时直接把异常抛到界面上；换台机器，环境变量没读，起手就报错。

这些现象分别涉及取消传播、错误处理和配置加载。下面的 Step 1–6 从对话循环开始搭建最小 Harness，再讨论生产化时还需补齐哪些机制。

> **读完你能干什么：**
> - 照六步路线图搭出一套最小 Agent Harness：循环、工具、权限、上下文、记忆、钩子各就各位
> - 说清五大设计原则各自落在哪个工程决策上，碰到 Claude Code 没覆盖的场景知道怎么拿主意
> - 在「自己搭线束」和「直接调 LLM API」之间做对选择，并说清这一选择贵在哪里

---

## 15.1 设计原则回顾与选型指南

### 五大设计原则在实际项目中的应用

动手编码前，先回顾五条设计原则对应的工程决策。下面逐项说明它们解决什么问题，供你在自己的项目中判断是否采用。

**原则一：循环优于递归。** Claude Code 的核心查询函数是一个 `AsyncGenerator`，通过 `while(true)` 循环和 `continue` 语句管理状态流转。每次迭代从 `state` 对象中解构出消息列表、压缩追踪、恢复计数等状态，然后在各个 `continue` 站点写入新的 `State` 对象。这种 "解构-重赋值" 模式比递归调用更易调试，也避免了调用栈溢出。

为什么循环比递归更适合 Agent 场景？三个原因：

1. **状态恢复更自然。** 在循环中，状态恢复只需要重新赋值 `state` 变量。在递归中，状态恢复需要回退整个调用栈，复杂度急剧上升。Claude Code 的 auto-compact 要一边继续对话一边压缩上下文，这在循环中是一个简单的"替换消息列表 + continue"，在递归中则需要异常或特殊返回值来实现。

2. **中止更可控。** `AbortController` 的 signal 检查在循环的顶部是一个自然的"退出点"。在递归中，中止信号需要在每一层递归中传递和检查，容易遗漏。

3. **调试更直观。** 循环的状态变化发生在一个固定的代码位置，设一个断点就能捕获所有状态转换。递归的状态变化分散在多个调用栈帧中，需要在不同层级设断点。

**原则二：用 Schema 约束输入。** 工具的参数定义应同时服务于输入校验和模型可见的接口描述，减少字段变化时的重复维护。`buildTool` 可以补齐工具定义中的默认行为，但权限策略仍需要显式实现。

例如，Schema 可以确认 `path` 是字符串，却不能凭类型断定该路径允许写入。执行前还要解析实际目标、检查授权范围，并处理符号链接和目录变化等条件。参数合法、操作获准、实际执行成功，是三个分别需要证据的判断。

**原则三：分层检查权限。** 第 4 章区分输入校验、规则匹配、上下文评估与必要时的确认。下面是供自建系统参考的教学管线：拒绝立即停止，允许进入执行入口，尚不能判定时才交给下一层。具体工具还需处理自己的校验与执行条件；不能把每次调用都画成必经四次询问。

```mermaid
flowchart LR
    INPUT["工具调用请求"] --> S1["阶段 1: validateInput<br/>输入校验"]
    S1 -->|"通过"| S2["阶段 2: hasPermissionsToUseTool<br/>规则匹配"]
    S1 -->|"失败"| REJECT1["拒绝: 输入不合法"]

    S2 -->|"未决"| S3["阶段 3: checkPermissions<br/>上下文评估"]
    S2 -->|"允许"| EXEC["进入执行入口"]
    S2 -->|"失败"| REJECT2["拒绝: 规则拒绝"]

    S3 -->|"需确认"| S4["阶段 4: 交互式确认"]
    S3 -->|"允许"| EXEC
    S3 -->|"拒绝"| REJECT3["拒绝: 上下文评估不通过"]

    S4 -->|"允许"| EXEC
    S4 -->|"拒绝"| REJECT4["拒绝: 用户拒绝"]

    classDef stageNode fill:#e8f4f8,stroke:#2980b9,stroke-width:1px
    classDef passNode fill:#d4edda,stroke:#27ae60,stroke-width:1px
    classDef rejectNode fill:#f8d7da,stroke:#c0392b,stroke-width:1px

    class S1,S2,S3,S4 stageNode
    class EXEC passNode
    class REJECT1,REJECT2,REJECT3,REJECT4 rejectNode
```

这种管线式设计的好处是"早期拒绝"（Fail Fast）。如果输入参数不合法（阶段 1），就不需要浪费时间去检查权限规则（阶段 2）；如果权限规则明确拒绝（阶段 2），就不需要弹出用户确认对话框（阶段 4）。每个阶段都是一层"筛子"，将不需要后续处理的请求尽早拦截。

**原则四：流式优先。** 从模型响应到工具执行结果，所有数据都通过 `AsyncGenerator` 的 `yield` 传递。消费端可以逐条处理消息，不必等整个回合结束——UI 因此能实时刷新，SDK 消费者也能边收边处理。

**原则五：可插拔扩展。** 把会话启动、工具调用前后、压缩前后等时机定义为扩展点，并明确每个事件允许返回什么、超时后怎样处理。钩子类型和结果语义随宿主而异，第 8 章分别说明；不能把所有钩子都当成 Shell 命令，也不能假设事后钩子能够撤回已发生的副作用。

<!-- block: ch15.b-20a27c05 -->
### 何时使用 Agent Harness 模式 vs 简单 LLM API 调用

并非每个场景都需要完整的 Agent Harness。按三个维度判断：

```mermaid
flowchart TD
    START["评估任务需求"] --> Q1{"需要多轮自主循环?"}
    Q1 -->|"否"| SIMPLE["简单 API 调用<br/>输入 → 输出"]
    Q1 -->|"是"| Q2{"涉及副作用操作?<br/>文件/命令/网络"}
    Q2 -->|"否"| SIMPLE
    Q2 -->|"是"| Q3{"需要成本控制和安全?"}
    Q3 -->|"否"| FC["Function Calling<br/>单轮工具调用"]
    Q3 -->|"是"| HARNESS["Agent Harness<br/>完整架构"]

    SIMPLE -.->|"翻译/摘要/分类"| EX1["示例场景"]
    FC -.->|"简单查询+工具"| EX2["示例场景"]
    HARNESS -.->|"代码开发/运维自动化"| EX3["示例场景"]

    classDef decisionNode fill:#fff3cd,stroke:#f39c12,stroke-width:1px
    classDef simpleNode fill:#d4edda,stroke:#27ae60,stroke-width:1px
    classDef harnessNode fill:#e8f4f8,stroke:#2980b9,stroke-width:2px

    class Q1,Q2,Q3 decisionNode
    class SIMPLE,FC simpleNode
    class HARNESS harnessNode
```

| 维度 | 简单 API 调用 | Agent Harness |
|------|---------------|---------------|
| 交互轮次 | 单次请求-响应 | 多轮自主循环 |
| 工具需求 | 无或仅 Function Calling | 多种工具、权限控制 |
| 上下文管理 | 手动拼接 Prompt | 自动压缩、记忆提取 |
| 错误恢复 | 重试 | 按错误类型选择重试、压缩或停止 |
| 成本敏感度 | 低（单次调用） | 高（长会话累积） |
| 安全要求 | 低（无副作用） | 高（文件操作、命令执行） |

如果你的任务满足以下任一条件，就应该考虑 Agent Harness 模式：

1. 智能体需要根据中间结果决定下一步行动（自主循环）
2. 涉及文件系统、代码执行、网络请求等副作用操作
3. 对话可能跨越数十甚至数百轮交互
4. 需要在多个环境（CLI、IDE、SDK）中保持一致行为
5. 需要精细的成本控制和 token 预算管理
6. 需要可观测性 -- 追踪每一步的决策过程和资源消耗

> **决策经验法则：** 如果你的系统只需要 LLM 做"输入到输出"的转换（如翻译、摘要、分类），用简单的 API 调用就够了。如果你的系统需要 LLM 做"观察、思考、行动、再观察"的循环，就该上 Agent Harness。

### 运行时选择：Bun vs. Node.js vs. Python

先列部署条件，再比较运行时。已有的依赖、团队调试经验、目标操作系统和发布方式，通常比一张“快、中、慢”的评分表更有用。

<!-- block: ch15.b-3a821d52 -->
冷启动需要在相同机器、相同入口与依赖规模下测量，分别记录进程启动、配置加载和首次模型请求。没有这些条件，不能把某次启动快几倍当成运行时的固定属性。

| 选择 | 优先核对 | 最小验证 |
| --- | --- | --- |
| Bun | 使用到的运行时接口、依赖兼容性与打包方式 | 在目标系统运行启动、子进程取消和打包后的冒烟用例 |
| Node.js | 目标版本的 TypeScript 执行限制、模块解析与原生依赖 | 用实际发布入口执行同一组测试，明确是否需要编译 |
| Python | 解释器版本、异步库、类型检查与环境分发 | 在干净环境安装依赖，运行工具超时、恢复和类型检查 |

类型声明不能替代外部输入校验，异步语法也不能保证子进程收到取消信号。本章的 TypeScript 片段说明接口与控制流；涉及运行时专有接口时，需要适配。后面的恢复实验只使用 Python 3.12 标准库，可直接执行。

---

## 15.2 核心组件实现路线图

Agent Harness 的六大核心组件之间的调用关系和数据流如下所示：

```mermaid
flowchart TD
    USER["用户输入"] --> LOOP["对话循环<br/>(Step 1)"]
    LOOP -->|"工具调用请求"| PERM["权限管线<br/>(Step 3)"]
    PERM -->|"权限通过"| TOOLS["工具系统<br/>(Step 2)"]
    PERM -->|"权限拒绝"| LOOP

    TOOLS -->|"执行结果"| LOOP
    LOOP -->|"上下文过大"| CTX["上下文管理<br/>(Step 4)"]
    CTX -->|"压缩后消息"| LOOP

    LOOP <-->|"记忆存取"| MEM["记忆系统<br/>(Step 5)"]

    HOOKS["钩子系统<br/>(Step 6)"] -.->|"PreToolUse 拦截"| PERM
    HOOKS -.->|"PostToolUse 处理"| TOOLS
    HOOKS -.->|"SessionStart/Stop"| LOOP

    classDef coreNode fill:#e8f4f8,stroke:#2980b9,stroke-width:2px
    classDef stepNode fill:#fff3cd,stroke:#f39c12,stroke-width:1px
    classDef hookNode fill:#d4edda,stroke:#27ae60,stroke-width:1px

    class LOOP coreNode
    class PERM,TOOLS,CTX,MEM stepNode
    class HOOKS hookNode
```

<!-- block: ch15.b-185f0f79 -->
构建 Agent Harness 是一个渐进过程。本节给出六个步骤，每一步都建立在前一步的基础之上，最终产出一个可运行的最小 Harness。

```ill
ch15-six-mileposts
```

```mermaid
flowchart TD
    S1["Step 1: 对话循环<br/>AsyncGenerator + while(true)"] --> S2["Step 2: 工具系统<br/>buildTool 工厂函数"]
    S2 --> S3["Step 3: 权限管线<br/>四阶段短路检查"]
    S3 --> S4["Step 4: 上下文管理<br/>渐进式压缩策略"]
    S4 --> S5["Step 5: 记忆系统<br/>提取/存储/注入"]
    S5 --> S6["Step 6: 钩子系统<br/>Shell 命令扩展点"]

    S6 --> DONE["最小可运行 Harness"]

    classDef stepNode fill:#e8f4f8,stroke:#2980b9,stroke-width:1px
    classDef doneNode fill:#d4edda,stroke:#27ae60,stroke-width:2px

    class S1,S2,S3,S4,S5,S6 stepNode
    class DONE doneNode
```

<!-- block: ch15.b-3aaba62f -->
不要被"六步"这个数字唬住：这不是一个线性的瀑布过程。实践起来，往往需要在步骤之间来回迭代：实现权限管线时可能回头改工具系统的接口，实现上下文管理时可能调整对话循环的状态结构。六步的意义是给出一条有序的学习路径，而非僵化的开发顺序。

```ill
ch15-harness-wheel
```

### Step 1：对话循环

对话循环是 Agent Harness 的主控入口。Claude Code 的核心查询函数是一个 `AsyncGenerator`。照着这个结构，下面实现一个精简但完整的对话循环。

首先定义核心类型：

```typescript
// types.ts
export interface Message {
  role: 'system' | 'user' | 'assistant'
  content: string | ContentBlock[]
}

export interface ContentBlock {
  type: 'text' | 'tool_use' | 'tool_result'
  text?: string
  id?: string
  name?: string
  input?: Record<string, unknown>
  content?: string | ContentBlock[]
  is_error?: boolean
  tool_use_id?: string
}

export interface StreamEvent {
  type: 'assistant' | 'tool_results' | 'error' | 'complete'
  content?: unknown
}

export interface LoopState {
  messages: Message[]
  turnCount: number
  abortController: AbortController
}
```

然后实现主循环。注意这里采用了与 Claude Code 相同的模式：`while(true)` 循环配合 `continue` 语句管理状态流转：

```typescript
// agentLoop.ts
import type { Tool } from './toolSystem'

interface AgentDeps {
  callModel: (
    messages: Message[],
    tools: Tool[],
    signal: AbortSignal,
  ) => AsyncGenerator<ContentBlock[]>
  uuid: () => string
}

export async function* agentLoop(
  messages: Message[],
  tools: Tool[],
  deps: AgentDeps,
): AsyncGenerator<StreamEvent, { reason: string }> {
  let state: LoopState = {
    messages,
    turnCount: 0,
    abortController: new AbortController(),
  }

  while (true) {
    const { messages: currentMessages, abortController } = state

    // 收集本次迭代的 assistant 消息和工具调用
    const assistantBlocks: ContentBlock[] = []
    const toolUseBlocks: ContentBlock[] = []

    try {
      // 流式调用模型
      for await (const block of deps.callModel(
        currentMessages,
        tools,
        abortController.signal,
      )) {
        assistantBlocks.push(block)
        if (block.type === 'tool_use') {
          toolUseBlocks.push(block)
        }
        yield {
          type: 'assistant' as const,
          content: block,
        }
      }
    } catch (error) {
      yield { type: 'error', content: String(error) }
      return { reason: 'model_error' }
    }

    // 没有工具调用 -- 对话结束
    if (toolUseBlocks.length === 0) {
      yield { type: 'complete' }
      return { reason: 'completed' }
    }

    // 执行工具并收集结果
    const toolResults: ContentBlock[] = []
    for (const toolCall of toolUseBlocks) {
      const tool = tools.find(t => t.name === toolCall.name)
      if (!tool) {
        toolResults.push({
          type: 'tool_result',
          tool_use_id: toolCall.id,
          content: `Unknown tool: ${toolCall.name}`,
          is_error: true,
        })
        continue
      }

      try {
        const result = await tool.execute(toolCall.input ?? {})
        toolResults.push({
          type: 'tool_result',
          tool_use_id: toolCall.id,
          content: JSON.stringify(result),
        })
      } catch (error) {
        toolResults.push({
          type: 'tool_result',
          tool_use_id: toolCall.id,
          content: `Tool error: ${error}`,
          is_error: true,
        })
      }

      yield { type: 'tool_results', content: toolResults }
    }

    // 更新状态，进入下一轮循环
    state = {
      ...state,
      messages: [
        ...currentMessages,
        {
          role: 'assistant',
          content: assistantBlocks,
        },
        {
          role: 'user',
          content: toolResults,
        },
      ],
      turnCount: state.turnCount + 1,
    }
  }
}
```

这个实现体现了从 Claude Code 源码中提炼的关键设计决策：

1. **状态对象模式：** 循环状态封装在单一 `state` 变量中，每个 `continue` 站点写入新的 `State` 对象（对应源码中的 `const next: State = { ... }`）
2. **依赖注入：** `deps` 对象封装了所有 I/O 操作（模型调用、UUID 生成），测试就能注入模拟实现
3. **生成器输出：** 通过 `yield` 逐条传递事件，消费端可以实时响应

**Step 1 的扩展考虑：** 这个最小实现缺少几个生产环境必需的特性。在你将对话循环投入实际使用之前，需要考虑添加：

- **最大轮次限制**：防止无限循环消耗 token。Claude Code 使用 `maxTurns` 参数控制。
- **中止机制**：通过 `AbortController` 支持用户取消正在进行的对话。
- **错误重试**：模型调用失败时的重试逻辑，包括指数退避和备用模型策略；切换模型后需要重新核对能力与预算。
- **Usage 追踪**：记录每轮的 token 消耗，支持预算上限检查。

### Step 2：工具系统

Claude Code 的工具系统通过 `buildTool` 工厂函数把默认值填充收进了工厂。每个工具只需定义自己特有的部分，通用行为由工厂提供。下面动手写一个精简版本：

```typescript
// toolSystem.ts
import { z } from 'zod'

export interface Tool {
  name: string
  description: string
  inputSchema: z.ZodType<{ [key: string]: unknown }>
  execute: (input: Record<string, unknown>) => Promise<unknown>
  // 默认行为
  isEnabled: () => boolean
  isReadOnly: (input: unknown) => boolean
  isConcurrencySafe: (input: unknown) => boolean
  isDestructive: (input: unknown) => boolean
  checkPermissions: (
    input: Record<string, unknown>,
  ) => Promise<{ allowed: boolean; reason?: string }>
}

// 默认值集合 -- 对应 Claude Code 的 TOOL_DEFAULTS
const TOOL_DEFAULTS = {
  isEnabled: () => true,
  isReadOnly: () => false,
  isConcurrencySafe: () => false,
  isDestructive: () => false,
  checkPermissions: async () => ({ allowed: true }),
}

type ToolDef = Partial<typeof TOOL_DEFAULTS> &
  Omit<Tool, keyof typeof TOOL_DEFAULTS>

export function buildTool(def: ToolDef): Tool {
  return {
    ...TOOL_DEFAULTS,
    ...def,
  } as Tool
}
```

使用示例 -- 定义一个文件读取工具：

```typescript
const readFileTool = buildTool({
  name: 'read_file',
  description: 'Read the contents of a file',
  inputSchema: z.object({
    path: z.string().describe('Absolute path to the file'),
    offset: z.number().optional().describe('Line number to start reading'),
    limit: z.number().optional().describe('Maximum lines to read'),
  }),
  isReadOnly: () => true,
  isConcurrencySafe: () => true,
  async execute(input) {
    const { path, offset, limit } = input as {
      path: string
      offset?: number
      limit?: number
    }
    const fs = await import('fs/promises')
    const content = await fs.readFile(path, 'utf-8')
    const lines = content.split('\n')
    const start = offset ?? 0
    const end = limit ? start + limit : lines.length
    return lines.slice(start, end).join('\n')
  },
})
```

`buildTool` 的关键是 **fail-closed 默认值**：`isConcurrencySafe` 默认为 `false`，`isReadOnly` 默认为 `false`。新工具在显式声明安全性之前，系统按最危险的情况处理；Claude Code 源码注释强调的两句话是 -- "assume not safe" 和 "assume writes"。

**Fail-closed vs. Fail-open 的权衡：**

```
+------------------+--------------------------------+--------------------------------+
| 策略             | Fail-closed (Claude Code 选择) | Fail-open                      |
+------------------+--------------------------------+--------------------------------+
| 默认假设         | 工具不安全                     | 工具安全                       |
| 新工具行为       | 串行执行，需确认               | 并行执行，自动通过             |
| 遗漏标记的风险   | 性能略低（不必要的串行）       | 安全漏洞（危险操作并行执行）   |
| 适用场景         | 安全优先的生产环境             | 开发实验阶段                   |
+------------------+--------------------------------+--------------------------------+
```

新工具先用 fail-closed 默认值跑，确认行为对了，再逐个加安全标记（isReadOnly、isConcurrencySafe）。反过来先标安全、再发现不安全，只能回退。

### Step 3：权限管线

Claude Code 的权限检查是一个四阶段管线，每个阶段都可以短路返回：

> **实现说明：** 下面的代码把 `checkPermissions` 提到规则匹配之前，是教学上的简化。真实管线里它是规则匹配之后的独立阶段（第 4 章 §4.1.3）。

```typescript
// permissions.ts
export type PermissionDecision =
  | { allowed: true }
  | { allowed: false; reason: string }

export async function checkToolPermission(
  tool: Tool,
  input: Record<string, unknown>,
  context: PermissionContext,
): Promise<PermissionDecision> {
  // 阶段 1：工具自身验证（对应 validateInput）
  if (tool.validateInput) {
    const validation = await tool.validateInput(input, context)
    if (!validation.result) {
      return { allowed: false, reason: validation.message }
    }
  }

  // 阶段 2：工具自身权限检查（对应 checkPermissions）
  const toolPermission = await tool.checkPermissions(input)
  if (!toolPermission.allowed) {
    return { allowed: false, reason: toolPermission.reason ?? 'Denied by tool' }
  }

  // 阶段 3：用户配置规则匹配
  const ruleDecision = matchPermissionRules(tool.name, input, context.rules)
  if (ruleDecision !== 'unknown') {
    return ruleDecision === 'allow'
      ? { allowed: true }
      : { allowed: false, reason: `Blocked by ${ruleDecision} rule` }
  }

  // 阶段 4：用户交互确认（仅交互模式）
  if (context.mode === 'interactive') {
    const userChoice = await context.promptUser(
      `Allow ${tool.name} to execute?`,
    )
    return userChoice
      ? { allowed: true }
      : { allowed: false, reason: 'User denied' }
  }

  return { allowed: false, reason: 'Non-interactive: no matching rule' }
}
```

**权限管线的扩展考虑：** 生产环境的权限系统通常还需要以下增强：

1. **审计日志**：记录每次权限决策的工具名称、输入摘要、决策结果和决策原因。
2. **动态规则更新**：支持在运行时添加/删除权限规则，而不需要重启 Agent。
3. **权限缓存**：对频繁调用的只读工具（如 Read），缓存权限决策以减少延迟。
4. **角色-Based 访问控制**：在多用户场景中，不同角色的用户有不同的权限规则集。

> **交叉引用：** 权限管线的完整设计在第 4 章。这里实现的是最小版本，生产环境照第 4 章补齐。

### Step 4：上下文管理

长对话必然触及 Token 上限。Claude Code 采用了 **渐进式压缩策略**，由多个层级组成：

<!-- block: ch15.b-b41ef773 -->
> **示例范围：** 下方固定窗口策略用于演示纯文本消息裁剪，不是生产级 Snip 实现。包含工具调用时，裁剪边界还必须保留完整的工具调用／结果分组。

```typescript
// contextManager.ts
export interface CompressionStrategy {
  name: string
  shouldTrigger: (tokenCount: number, limit: number) => boolean
  compress: (messages: Message[]) => Promise<Message[]>
}

// 教学示例：保留系统消息与最近的文本消息窗口
const snipStrategy: CompressionStrategy = {
  name: 'snip',
  shouldTrigger: (count, limit) => count > limit * 0.7,
  async compress(messages) {
    // 保留系统消息和最近 N 条消息
    const systemMsgs = messages.filter(m => m.role === 'system')
    const recentMsgs = messages.filter(m => m.role !== 'system').slice(-20)
    return [...systemMsgs, ...recentMsgs]
  },
}

// 策略 2：摘要压缩（中等成本）
const summaryStrategy: CompressionStrategy = {
  name: 'summary',
  shouldTrigger: (count, limit) => count > limit * 0.9,
  async compress(messages) {
    // 使用 LLM 生成对话摘要
    const summary = await generateSummary(messages)
    return [
      messages[0], // 系统消息
      {
        role: 'user',
        content: `[Conversation summary]\n${summary}`,
      },
    ]
  },
}

export class ContextManager {
  private strategies: CompressionStrategy[] = [
    snipStrategy,
    summaryStrategy,
  ]

  async manageContext(
    messages: Message[],
    tokenCount: number,
    tokenLimit: number,
  ): Promise<{ messages: Message[]; wasCompressed: boolean }> {
    for (const strategy of this.strategies) {
      if (strategy.shouldTrigger(tokenCount, tokenLimit)) {
        const compressed = await strategy.compress(messages)
        return { messages: compressed, wasCompressed: true }
      }
    }
    return { messages, wasCompressed: false }
  }
}
```

**压缩策略的设计权衡：**

```
+----------+----------+-----------+---------------------------+
| 策略     | Token    | 信息损失   | 适用场景                  |
|          | 节省率   |           |                           |
+----------+----------+-----------+---------------------------+
| Snip     | 20-40%   | 高        | 快速释放空间，非关键对话   |
| 微压缩   | 30-50%   | 中        | 保留结构，压缩工具结果     |
| 摘要     | 70-90%   | 低(有损)  | 长对话必须，保留关键信息   |
+----------+----------+-----------+---------------------------+
```

消息级 Snip 会移除历史消息；MicroCompact 则替换工具结果正文并保留其消息结构。摘要压缩保留了语义信息，但丢失了原始措辞。选择哪种策略取决于对话中什么信息最重要 -- 如果用户在调试一个复杂 bug，工具结果（如日志输出）可能是最不能丢的；如果用户在重构代码，整体的设计决策比中间步骤更重要。

> **交叉引用：** Claude Code 的四级压缩策略在第 7 章"上下文管理 -- Agent 的工作记忆"中有完整分析。本章的两级策略是简化版本。

### Step 5：记忆系统

```typescript
// memory.ts
export interface MemoryEntry {
  content: string
  source: 'extracted' | 'explicit' | 'project_file'
  timestamp: number
  relevance: number
}

export class MemoryStore {
  private store: Map<string, MemoryEntry> = new Map()

  async extractAndStore(messages: Message[]): Promise<void> {
    // 从对话中提取关键信息并持久化
    const lastExchange = messages.slice(-4)
    const extraction = await extractKeyFacts(lastExchange)
    for (const fact of extraction.facts) {
      this.store.set(fact.key, {
        content: fact.value,
        source: 'extracted',
        timestamp: Date.now(),
        relevance: fact.relevance,
      })
    }
  }

  getRelevantMemories(query: string, limit = 5): MemoryEntry[] {
    return Array.from(this.store.values())
      .filter(m => m.relevance > 0.3)
      .sort((a, b) => b.relevance - a.relevance)
      .slice(0, limit)
  }
}
```

**记忆系统的设计挑战：** 记忆系统面临三个核心挑战，每个都对应一个设计决策：

1. **提取什么？** 不是所有对话内容都值得记住。用户的偏好（"我喜欢用 Jest 而不是 Vitest"）、项目约定（"这个项目使用 camelCase 命名"）、重要决策（"选择 Redis 而不是 Memcached 作为缓存"）是高价值记忆。临时的调试输出、中间步骤的文件内容则是低价值记忆。

2. **存储多久？** 记忆有衰减曲线。一周前的对话上下文可能已经不再相关（代码已经重写）。好的记忆系统需要根据记忆的"时效性"和"引用频率"来决定保留时间。

3. **何时注入？** 记忆不应该在每个请求中都全量注入 -- 那会浪费 token 且稀释关键信息。应该根据当前对话的相关性，选择性地注入最相关的记忆片段。

> **交叉引用：** 记忆系统的完整设计在第 6 章"记忆系统 -- Agent 的长期记忆"中有详细分析，包括 CLAUDE.md 的存储格式和 session memory 的提取策略。

### Step 6：钩子系统

钩子系统是 Agent Harness 的扩展层。Claude Code 的钩子事件有二十多种，每个钩子都是独立的 Shell 命令。以下是一个精简实现：

```typescript
// hooks.ts
export type HookEvent =
  | 'pre_tool_use'
  | 'post_tool_use'
  | 'session_start'
  | 'session_end'
  | 'stop'

export interface HookConfig {
  event: HookEvent
  command: string
  matcher?: string // 工具名称匹配模式
}

export interface HookResult {
  outcome: 'success' | 'blocking' | 'error'
  decision?: 'approve' | 'block'
  reason?: string
  updatedInput?: Record<string, unknown>
}

export class HookRunner {
  constructor(private config: HookConfig[]) {}

  async runHooks(
    event: HookEvent,
    input: Record<string, unknown>,
    toolName?: string,
  ): Promise<HookResult[]> {
    const matching = this.config.filter(h => {
      if (h.event !== event) return false
      if (h.matcher && toolName && !h.matcher.includes(toolName)) return false
      return true
    })

    const results: HookResult[] = []
    for (const hook of matching) {
      const result = await this.executeHook(hook, input)
      results.push(result)
      // 阻塞型结果短路
      if (result.outcome === 'blocking') break
    }
    return results
  }

  private async executeHook(
    hook: HookConfig,
    input: Record<string, unknown>,
  ): Promise<HookResult> {
    const { spawn } = await import('child_process')
    return new Promise(resolve => {
      const child = spawn(hook.command, [], {
        shell: true,
        env: { ...process.env, HOOK_INPUT: JSON.stringify(input) },
        timeout: 10_000,
      })
      let stdout = ''
      child.stdout?.on('data', d => (stdout += d))
      child.on('close', code => {
        if (code !== 0) {
          resolve({
            outcome: code === 2 ? 'blocking' : 'error',
            reason: stdout,
          })
        } else {
          resolve({ outcome: 'success' })
        }
      })
    })
  }
}
```

**钩子系统的扩展考虑：** 真要上生产，钩子系统还得把下面这几件事管住：

1. **超时管理**：Shell 命令的执行时间不可控。Claude Code 设置了 10 秒超时，并把超时的钩子视为错误而非阻塞，一个慢钩子因此不会卡住整个对话循环。

2. **错误容忍**：钩子失败不应该导致 Agent 停止工作。钩子是"建议者"而非"命令者" -- 它的输出影响决策，但不控制流程。

3. **安全隔离**：钩子命令在独立进程中执行，与 Agent 的主进程隔离。这防止了恶意钩子通过修改全局变量或劫持模块系统来影响 Agent 的行为。

4. **审计追踪**：记录每个钩子的执行时间、返回码和输出，用于调试和合规审计。

> **交叉引用：** 钩子系统的完整设计在第 8 章"钩子系统 -- Agent 的生命周期扩展点"中有详细分析。

---

## 15.3 从 Claude Code 学到的架构教训

### 循环依赖的打破策略

在拥有 55 个工具和数百个模块的代码库中，循环依赖是头号架构杀手。Claude Code 采用了多种策略来打破循环：

**Lazy Require 模式。** 条件模块通过 `require()` 在运行时加载，结合特性开关，未使用的模块从不加载。其模式为：使用特性开关判断是否加载，开启时通过 `require()` 获取模块，关闭时返回 null。

这种模式将导入从编译时延迟到运行时，同时结合特性开关，确保未使用的模块从不加载。这是 TypeScript 生态中处理可选重依赖的标准做法。

**类型集中导出。** 另一个关键策略是类型从集中位置导入，而非从实现模块导入，类型定义和实现就此解耦 -- 工具文件不需要导入整个权限系统来获取类型签名，只需从集中导出位置导入类型。

**循环依赖的诊断。** 如何判断你的项目有没有陷入循环依赖？以下是一些症状：

1. **启动时间随模块数量非线性增长** -- 模块加载变成了一张需要深度优先遍历的有向图
2. **`undefined` 惊喜** -- 导入的值在某些代码路径中是 `undefined`，因为模块还没有完成初始化
3. **修改一个文件导致大量文件重新编译** -- TypeScript 的增量编译在循环依赖面前退化

打破循环依赖的方法论：

```
1. 画出依赖图（使用 madge 或 dependency-cruiser）
2. 识别循环（找出所有环）
3. 分析每个环的成因：
   - 类型依赖 vs 运行时依赖？
   - 可以通过接口/类型集中导出打破吗？
   - 可以通过 lazy require 延迟加载吗？
   - 需要引入中介模块来解耦吗？
4. 逐个打破，每次只解决一个环
5. 添加 CI 检查防止新的循环依赖引入
```

### 大型代码库的模块化设计

Claude Code 的模块化策略遵循一个核心原则：**每个工具都是独立的公民**。工具通过 `buildTool` 工厂函数定义，享有统一的接口但保持内部自治。`Tool` 类型定义了二十多个方法，但只有少数是必须实现的（`call`、`description`、`inputSchema`、`name`），其余都有合理默认值。

`Tools` 类型写作 `readonly Tool[]` 而非普通数组，这是刻意的设计 -- 工具集合一旦创建就不该再动，要改就新建一个集合。

这种不可变集合设计带来了几个好处：

1. **安全性保证**：没有代码可以在运行时偷偷添加或删除工具，工具列表在创建时确定后保持不变。
2. **推理简化**：不需要考虑"工具列表中途还在变"，并发问题少了一层复杂度。
3. **缓存友好**：工具列表的哈希值是固定的，可以用作缓存键的一部分。

### 功能开关驱动的渐进式发布

Claude Code 使用 Bun 的 `bun:bundle` 特性实现编译时特性开关。通过 `feature('X')` 函数包裹代码块，未启用的特性在构建产物里完全不存在，没有分支预测惩罚。对于需要渐进式发布的生产系统，这是一个可复用的模式。

**功能开关的分层策略：**

```
+-------------------+----------------------------+---------------------------+
| 开关类型          | 生命周期                    | 适用场景                  |
+-------------------+----------------------------+---------------------------+
| 编译时开关        | 永久（构建时确定）          | 未完成的功能、A/B测试     |
| (feature())       |                            |                           |
+-------------------+----------------------------+---------------------------+
| 运行时配置开关    | 会话级（每次启动可变）      | 用户偏好、环境差异        |
| (settings.json)   |                            |                           |
+-------------------+----------------------------+---------------------------+
| 远程特性标志      | 实时（API 驱动）            | 灰度发布、紧急禁用        |
| (feature flag     |                            |                           |
|  服务)            |                            |                           |
+-------------------+----------------------------+---------------------------+
```

每种开关类型都有其适用场景。编译时开关适合"确定不需要"的功能；运行时配置适合"不同环境不同"的功能；远程特性标志适合"需要快速切换"的功能。选择错误的开关类型会带来不必要的复杂性 -- 例如，将用户偏好用编译时开关实现，意味着每次偏好变更都需要重新构建。

### 错误处理与断路器模式

重试前先判断两个问题：错误发生在哪里，刚才的操作是否可能已经生效。一个统一的 `catch` 后再调用一次，无法同时处理无效参数、模型限流和外部写入后的超时。

| 观察到的失败 | 优先动作 | 不应作出的推断 |
| --- | --- | --- |
| 参数校验失败、权限拒绝 | 返回原因，等待修改输入或授权 | 原样重试会自行恢复 |
| 模型限流或暂时不可用 | 按服务提示退避，限制次数、总耗时与费用 | 换模型后行为和预算保持不变 |
| 输入超过上下文预算 | 检查工具结果体积与压缩策略 | 对同一超长请求重发就会成功 |
| 外部写入后连接中断 | 查询业务状态，或按接收方幂等协议重试 | 没拿到回执说明没有执行 |
| 用户取消 | 停止发起新操作，并处理在途任务 | 界面停止输出说明副作用已撤销 |

重试预算决定一次任务最多再尝试几次；断路器决定某个持续失败的依赖是否暂时停止接收新调用。两者可以配合，但失败计数器本身不等于完整的断路器。采用半开探测时，还需规定等待多久、允许多少探测请求以及什么结果能够恢复服务。

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Closed
    Closed --> Open : 失败达到配置阈值
    Open --> HalfOpen : 冷却后探测
    HalfOpen --> Closed : 探测成功
    HalfOpen --> Open : 探测失败
```

这是通用的教学状态机。阈值、冷却期和统计窗口要结合依赖服务的错误率、任务时限与恢复成本决定；本书没有数据支持“连续三次必然是系统性故障”。压缩失败的计数也不能直接用作所有工具的重试策略。

记录错误时，至少关联任务、业务操作和本次尝试。对外部写入，还需保留 `unknown` 这类结果待核对的状态；15.4 用一个实际可运行的反例说明原因。

### 可观测性的深度讨论

生产级 Agent Harness 的可观测性是一套分层设计：

**第一层：结构化日志。** 每个关键操作都输出结构化的日志条目，包含操作类型、持续时间、输入摘要和输出摘要。Claude Code 的做法是在关键路径上埋点记录消息数量、工具结果数量、查询链 ID 和查询深度等指标。

```json
{
  "event": "tool_execution",
  "tool": "read_file",
  "duration_ms": 45,
  "input_size": 128,
  "output_size": 15234,
  "cache_hit": true,
  "query_chain_id": "abc123",
  "turn_number": 5
}
```

**第二层：聚合指标。** 从结构化日志中提取的聚合数据，用于仪表盘展示和告警。

<!-- block: ch15.b-f98760d7 -->
- **延迟分布：** 每轮循环的模型调用耗时、工具执行耗时
- **Token 预算：** 输入/输出 Token 消耗趋势，压缩频率
- **错误率：** 按错误类型分类的失败率（模型错误、工具错误、权限拒绝）
- **行为指标：** 平均每轮工具调用数、平均完成轮次、用户中断率

**第三层：分布式追踪。** 在多 Agent 场景中，一个用户请求可能触发多个子 Agent。分布式追踪通过唯一的 `query_chain_id` 将所有相关的操作串联起来，你从一个用户请求出发，就能追到所有子 Agent 的行为。

**第四层：异常检测。** 拿历史数据做比对，自动识别异常行为模式：
- 单轮工具调用数异常增加 -- 可能是 Agent 陷入了循环
- Token 消耗突然飙升 -- 可能是工具返回了意外的大量数据
- 错误率突然上升 -- 可能是外部 API 出现问题

---

## 15.4 生产化考量

### 回执丢失：检查点之外还有一次提交

假设工具要为订单 `order-42` 预留 3 件商品。服务端已经提交预留，但回执在途中丢失；Harness 的检查点里只剩“准备调用”。此时重新执行，可能多占 3 件库存；直接跳过，又可能漏掉一个实际上没有到达服务端的请求。两种情况在调用方都可能表现为超时。

先把三种标识分开：会话 ID 用来串起对话，调用尝试 ID 用来追踪每一次传输，**业务操作键**用来识别“这次订单预留”。重试会产生新的尝试，仍须沿用已经保存的业务操作键。只对参数取哈希也不够：两张不同订单都预留 3 件，并不代表同一项业务。

#### 先预测，再运行

随书提供了一个[标准库实验](../examples/harness/README.md)。调用方检查点和接收方预留记录各在一个 SQLite 文件里；故障发生在接收方提交之后、调用方保存回执之前。两份数据库没有共同的事务。

```bash
python examples/harness/recovery.py
```

运行前写下两种方案各会预留多少件：普通重试只看本地检查点；幂等重试要求接收方按业务键查重。然后核对实际结果：

| 方案 | 丢失回执后的本地状态 | 恢复后的调用尝试 | 最终预留记录 / 件数 |
| --- | --- | --- | --- |
| 普通重试 | `unknown` | 2 次 | 2 条 / 6 件 |
| 接收方按同一业务键去重 | `unknown` | 2 次 | 1 条 / 3 件 |

两组实验都写了检查点，差别在接收方是否识别重复业务。`unknown` 只描述调用方的知识状态，不能据此认定外部操作失败。实验的故障是可控异常；回归测试还会启动新 Python 进程恢复，检查关键状态确实保存在数据库里。

### 同键重试怎样找回原回执

```ill
ch15-lost-receipt
```

从上往下看：接收方先把业务键和预留记录一起提交，回执随后丢失。恢复时，同一个业务键查到旧记录，返回原回执；调用方这才补记成功。图中横跨两条线的空隙，就是本地检查点不能独自覆盖的故障窗口。

实验的 `reserve()` 用一个接收方事务完成查重和写入。相同键配相同数量，返回原回执；相同键配不同数量，拒绝执行。`execute()` 则在调用前持久化业务键与参数，成功后保存回执。先写业务数据、再另写去重标记，会在两次写入之间重新留下窗口。

这个设计只证明示例中的去重语义。接到真实服务时，还要核对键的租户与接口作用域、参数比较方式、记录保留期和并发行为。若去重记录已过期，旧请求仍可能再次生效。没有幂等接口的工具，应先按业务标识查询结果；查不清时进入人工核对或补偿流程。对任意 Shell 命令，不能承诺通用的“恰好执行一次”。

#### 在开源实现里核对什么

LangGraph [0.2.76 的 durable execution 文档](https://github.com/langchain-ai/langgraph/blob/2e36189c165c1100d65dce52d3c43e084fc27a9f/docs/docs/concepts/durable_execution.md)说明，恢复从相应节点或入口重新执行；已经记录结果的 task 可以复用结果，开始后未成功完成的 task 仍可能重跑。因此，划分 task、保存检查点和让副作用可幂等处理，需要一起考虑。

读其他 Harness 时也可以顺着这条线查：恢复入口在哪里，哪些结果已经持久化，重复调用由谁识别，参数变了怎样拒绝。本节实验是原创的故障模型，没有调用 LangGraph，也不代表 Claude Code 的内部实现。

#### 从反例走到验收

把实验中的重试业务键换成新键，再运行一次。接收方会把它当成新预留。这说明幂等性依赖完整协议，不能只靠在函数名上加 `safe` 或 `retry`。

为自己的工具至少留下下面几种用例。表中的副作用指业务写入，允许保留必要的拒绝与错误审计记录。

| 故障或输入 | 必须保持的性质 | 检查什么 |
| --- | --- | --- |
| 非法参数、权限拒绝 | 不执行业务写入 | 接收方调用计数与业务记录 |
| 已提交、回执丢失 | 恢复不重复同一业务 | 业务键、调用尝试数、实际记录数 |
| 相同键、不同参数 | 拒绝键被误用 | 错误类型与原记录仍未改变 |
| 已保存成功回执 | 再次恢复复用结果 | 接收方没有新增调用 |
| 取消时工具仍在运行 | 区分取消请求与动作终态 | 子进程退出、外部记录或人工核对结果 |

前四类中的输入与恢复行为由随书测试覆盖；权限和取消需在真实宿主另测。这个实验没有模拟并发调用方、网络和断电。

更换模型或提示词后，用相同任务集再次验收。确定性故障实验检查协议是否守约，真实模型评测检查任务质量与波动，不能相互替代。每条记录保留任务版本、模型与配置、允许的操作、成功判据、实际副作用、耗时与费用；样本少时写明成功次数和总次数，不把一次跑通写成稳定能力。

Chip Huyen 的 [AI Engineering 作者仓库](https://github.com/chiphuyen/aie-book/blob/f375e0065ef19e4f411b809a2f9a2d65582db287/README.md)把评测、延迟、成本和反馈列为应用工程问题。本书将这些问题落实为上述检查；评测设计可继续读[提示词工程第 15 章](../prompt/ch15.md)与[大模型第 14 章](../llm/ch14.md)。

### 遥测与可观测性

上一节那四层是目标形态，落到生产还要回答一个问题：从零开始按什么顺序搭。下面这份路线图按投入产出排出先后——前两层便宜、见效快，后两层投入大，等前两层稳了再上。

**可观测性的实施路线图：**

```mermaid
flowchart TD
    subgraph L1["第一层: 结构化日志 (投入: 低, 收益: 高)"]
        L1A["每个工具调用记录:<br/>{tool, duration, input_summary, output_size, status}"]
        L1B["每轮循环记录:<br/>{turn_number, total_tokens, tool_count, duration}"]
        L1C["输出到 stderr 或文件<br/>JSON Lines 格式"]
        L1A --> L1B --> L1C
    end

    subgraph L2["第二层: 指标聚合 (投入: 中, 收益: 中)"]
        L2A["搭建 Prometheus/Grafana 监控栈"]
        L2B["定义关键指标:<br/>P50/P95/P99 延迟, 错误率, token 消耗率"]
        L2C["设置告警阈值"]
        L2A --> L2B --> L2C
    end

    subgraph L3["第三层: 分布式追踪 (投入: 高, 收益: 高)"]
        L3A["引入 OpenTelemetry"]
        L3B["分配 trace_id, span_id"]
        L3C["实现请求链路可视化"]
        L3A --> L3B --> L3C
    end

    subgraph L4["第四层: 异常检测 (投入: 高, 收益: 渐进)"]
        L4A["建立正常行为基线"]
        L4B["自动异常检测和告警"]
        L4C["支持事后分析和根因定位"]
        L4A --> L4B --> L4C
    end

    L1 --> L2 --> L3 --> L4

    classDef l1Node fill:#d4edda,stroke:#27ae60,stroke-width:1px
    classDef l2Node fill:#e8f4f8,stroke:#2980b9,stroke-width:1px
    classDef l3Node fill:#fff3cd,stroke:#f39c12,stroke-width:1px
    classDef l4Node fill:#f8d7da,stroke:#c0392b,stroke-width:1px

    class L1A,L1B,L1C l1Node
    class L2A,L2B,L2C l2Node
    class L3A,L3B,L3C l3Node
    class L4A,L4B,L4C l4Node
```

### 多环境适配：CLI / IDE / SDK / Server

Claude Code 的依赖注入模式给出了一个多环境适配方案。通过将 I/O 操作抽象为依赖注入接口（如模型调用、消息压缩、UUID 生成等），核心循环无需关心自己运行在何种环境中。

在 CLI 环境中，生产环境依赖提供真实的文件系统和模型调用。在测试中，可以注入模拟实现。在 SDK 模式中，可以替换为不同的 UI 反馈机制。这种 "核心 + 适配器" 的架构让同一套 Harness 逻辑能无缝运行在不同平台上。

关键的环境差异点包括：

| 环境 | 权限交互 | UI 渲染 | 钩子执行 | 会话存储 |
|------|----------|---------|----------|----------|
| CLI | 终端提示符 | Ink/React | Shell 命令 | 本地文件 |
| IDE (VS Code) | 弹窗 | WebView | 同上 | 同上 |
| SDK | 回调函数 | 无 | 同上 | 内存 |
| Server | 自动拒绝/允许 | 无 | HTTP 端点 | 数据库 |

**多环境适配的架构模式：**

```mermaid
flowchart TD
    CORE["Core Agent Loop<br/>环境无关"]

    CORE --> DEPS["AgentDeps<br/>依赖注入接口"]

    DEPS --> CLI["CLI Adapter<br/>终端渲染<br/>用户确认<br/>本地存储"]
    DEPS --> SDK["SDK Adapter<br/>回调通知<br/>程序化控制<br/>内存存储"]
    DEPS --> SERVER["Server Adapter<br/>HTTP API<br/>自动审批<br/>数据库存储"]

    classDef coreNode fill:#e8f4f8,stroke:#2980b9,stroke-width:2px
    classDef depsNode fill:#fff3cd,stroke:#f39c12,stroke-width:2px
    classDef adapterNode fill:#d4edda,stroke:#27ae60,stroke-width:1px

    class CORE coreNode
    class DEPS depsNode
    class CLI,SDK,SERVER adapterNode
```

这种架构的核心原则是"核心不知道自己运行在哪里"。如果核心代码中出现任何 `if (isCLI) ... else if (isSDK) ...` 的分支判断，就说明依赖注入做得不够彻底 -- 环境差异交给适配器封装，而不是在核心逻辑中做条件判断。

### 安全审计

Agent Harness 的安全边界比传统应用更复杂，因为 LLM 的输出是不可预测的。Claude Code 的应对是把防御叠了好几层：

1. **工具权限分级：** 每个工具声明 `isReadOnly`、`isDestructive`、`isConcurrencySafe`，系统根据这些标记决定审批流程
2. **工作区信任检查：** `shouldSkipHookDueToTrust()` 确保钩子不会在不受信任的工作区执行
3. **输入净化：** `backfillObservableInput` 方法把工具输入先清理干净再交给观察者，但不修改 API 绑定的原始输入（避免破坏 Prompt 缓存）
4. **预算上限：** `maxBudgetUsd` 参数限制单次查询的 Token 开销

**Agent 系统的安全威胁模型：**

Agent 系统面临的威胁与传统应用有本质不同。传统应用的威胁来自外部攻击者（注入恶意输入），而 Agent 系统的威胁来自 LLM 本身 -- 模型可能因为 prompt injection 而执行非预期的操作。

```mermaid
flowchart TD
    subgraph 威胁模型
        T1["Prompt Injection<br/>恶意内容通过文件/网页注入"]
        T2["工具滥用<br/>模型调用不该调用的工具"]
        T3["资源耗尽<br/>无限循环消耗 token/API 配额"]
        T4["数据泄露<br/>工具结果包含敏感信息"]
        T5["供应链攻击<br/>恶意钩子/MCP 服务器"]
    end

    subgraph 防御措施
        D1["工具结果隔离 + 权限检查"]
        D2["权限管线 + 用户确认"]
        D3["预算上限 + 最大轮次限制"]
        D4["输入净化 + 工作区信任检查"]
        D5["钩子白名单 + 沙箱执行"]
    end

    T1 -->|"防御"| D1
    T2 -->|"防御"| D2
    T3 -->|"防御"| D3
    T4 -->|"防御"| D4
    T5 -->|"防御"| D5

    classDef threatNode fill:#f8d7da,stroke:#c0392b,stroke-width:1px
    classDef defenseNode fill:#d4edda,stroke:#27ae60,stroke-width:1px

    class T1,T2,T3,T4,T5 threatNode
    class D1,D2,D3,D4,D5 defenseNode
```

**安全审计 Checklist：**

- [ ] 每个工具都有正确的 `isReadOnly`/`isDestructive`/`isConcurrencySafe` 标记
- [ ] 权限管线在工具执行前完成所有检查（无绕过路径）
- [ ] 预算上限在每轮循环中检查，而非仅在整个会话结束时检查
- [ ] 工具结果的敏感信息在交给模型前已清理干净
- [ ] 钩子命令在受信任的工作区中执行，不受信任的工作区自动跳过
- [ ] 子 Agent 的权限不超过父 Agent 的权限范围
- [ ] 所有权限决策都有审计日志

### 团队落地：把规矩写进配置，别留在群聊里

团队接手 Harness 时，配置、操作步骤和验收方式需要随仓库保存，方便成员核对。下面四项可以作为交接清单。

1. **规矩写在配置里。** 企业策略设置（`policySettings`）站在优先级链顶端，能把危险命令直接锁死；项目共享设置（`projectSettings`）随仓库分发，约定模型与工具范围；个人设置留给各自的习惯（第 5 章）。三层各管什么，一开始就得说清楚，否则“我这边能跑”迟早变成扯皮。
2. **能力放进项目。** 项目技能放在 `.claude/skills/`，随仓库走；插件在设置里用 `plugin@marketplace` 写明来源，临时试的才用 `--plugin-dir` 挂上来（第 11 章）。README 中被抄来抄去的提示词，说明缺的是一个有版本号的技能。MCP 服务器同样随项目配置分发，但外部服务器返回的内容按不可信输入对待，连接前的审批别省（第 12 章）。
3. **决策留下证据。** 关键工具调用与权限决策交给钩子写进审计日志（第 8 章），出了问题能倒查，新人也不必翻群聊考古。没有日志，复盘只能靠当事人回忆。
4. **成本与止损前置。** 预算上限（`maxBudgetUsd`）限制单次查询的开销；子智能体的模型选择本身是缓存键的一维，换模型就换键，省钱要在定义里做，别在会话中途临时改（第 9 章、15.4 安全审计）。

---

## 15.5 Agent Harness 的未来

### 多模态交互

当前的工具系统以文本为核心，但多模态交互正在改变这一格局。Claude Code 已经在处理图片输入（`ImageSizeError`、`ImageResizeError`）和 Computer Use 工具。未来的 Agent Harness 将需要：

- **原生多模态工具：** 工具的输入和输出不再局限于文本，而是包含图片、音频、视频
- **视觉理解工具：** 截图分析、UI 元素定位、图表解读
- **语音交互：** 语音输入触发工具调用，语音输出播报工具结果

多模态交互一进来，Agent Harness 的架构就得动。当前的 `ContentBlock` 类型体系要扩到二进制数据，工具的 `inputSchema` 要能引用文件而不只是文本参数，流式传输要把二进制数据分块传出。这些改动落在核心数据模型上。

**多模态场景下的新挑战：**

| 挑战 | 描述 | 可能的解决方案 |
|------|------|--------------|
| 大型载荷 | 图片/视频可能有数十 MB | 分块传输 + 流式处理 + 压缩 |
| 成本控制 | 多模态 token 价格远高于文本 | 分辨率自适应 + 预处理过滤 |
| 缓存效率 | 图片内容难以做前缀匹配 | 语义级缓存而非字节级缓存 |
| 权限模型 | 截图可能包含敏感信息 | 内容审查 + 脱敏处理 |

### 长期运行智能体（Daemon 模式）

Claude Code 的 `taskSummaryModule` 和后台会话机制预示着一种新模式：智能体不再是一次性的命令行工具，而是长期运行的守护进程。这种 Daemon 模式的智能体具备：

- **持久化状态：** 跨会话保持上下文和记忆
- **事件驱动唤醒：** 文件变更、定时任务、外部通知触发行动
- **多智能体协作：** 主智能体协调多个子智能体（Claude Code 的 `AgentTool` 已实现此模式）
- **资源感知调度：** 根据 Token 预算、API 配额、系统负载智能调度任务

Daemon 模式的实现挑战远比一次性 Agent 复杂。首先是**状态持久化**：对话历史、记忆数据、权限配置都需要跨进程生命周期持久化。其次是**错误恢复**：Daemon 进程需要能从崩溃中恢复，恢复后的状态必须一致。再次是**资源管理**：长期运行意味着内存泄漏会随时间累积，需要精细的内存管理和定期清理。

```mermaid
flowchart TD
    subgraph Supervisor["Daemon Supervisor"]
        PM["进程管理<br/>启动/停止/重启"]
        HC["健康检查<br/>心跳/超时"]
        RL["资源限制<br/>内存/CPU/Token预算"]
    end

    Supervisor --> ER["Event Router<br/>文件变更监听<br/>定时任务调度<br/>Webhook 接收"]
    Supervisor --> SM["State Manager<br/>对话历史持久化<br/>记忆提取与存储<br/>权限配置管理"]

    ER --> AP["Agent Pool<br/>主 Agent<br/>子 Agent 池<br/>Agent 复用"]
    SM --> AP

    classDef supervisorNode fill:#e8f4f8,stroke:#2980b9,stroke-width:2px
    classDef componentNode fill:#fff3cd,stroke:#f39c12,stroke-width:1px
    classDef poolNode fill:#d4edda,stroke:#27ae60,stroke-width:1px

    class PM,HC,RL supervisorNode
    class ER,SM componentNode
    class AP poolNode
```

### 标准化协议（MCP 演进方向）

Model Context Protocol (MCP) 正在成为工具调用的事实标准。Claude Code 已经深度集成了 MCP：工具可以来自 MCP 服务器，`mcp_info` 字段追踪工具来源，`handleElicitation` 接得住 MCP 服务器发来的交互式请求。

未来的 MCP 演进方向包括：

- **标准化工具发现：** 智能体在运行时动态发现可用工具
- **跨智能体通信协议：** 不同厂商的智能体通过 MCP 交换消息和工具调用
- **沙箱化执行：** MCP 服务器在隔离环境中执行工具，提供更强的安全保证
- **流式结果传输：** 工具执行结果通过 MCP 协议流式返回，支持长时间运行的工具

**MCP 对 Agent Harness 设计的影响：** MCP 的标准化意味着未来 Agent Harness 的工具系统将不再是封闭的。工具可以来自任何 MCP 兼容的服务器，Agent 不需要预先知道所有可用工具。这对权限系统提出了新的挑战 -- 如何为一个运行时才发现的工具设置权限规则？可能的解决方案包括：基于工具能力描述的自动权限推断、MCP 服务器级别的信任分级、以及更细粒度的沙箱隔离。

> **交叉引用：** MCP 集成的详细架构在第 12 章"MCP 集成与外部协议"中有完整分析。

### 未来架构的前瞻性分析

后续扩展可以从现有瓶颈出发，而不是把所有系统都推向同一种架构。

| 遇到的问题 | 可以尝试的改动 | 新增的代价 |
| --- | --- | --- |
| 一个工具崩溃拖住整个会话 | 把该工具移到独立进程或服务 | 进程管理、鉴权、网络失败与跨边界恢复 |
| 任务需要持续响应外部事件 | 加入调度器与持久任务记录 | 去重、重入、补跑和无人值守时的授权范围 |
| 不同子任务需要不同工具和上下文 | 明确分工并编排多个执行单元 | 交接内容、共享状态、等待与失败汇总 |
| 文本记忆难以限定项目与时效 | 为记忆加入来源、范围和过期条件 | 写入规则、冲突处理与检索评测 |

MCP 能提供通信接口，但不会自动解决工具隔离和事务问题。结构化记忆也不必立即变成知识图谱。每次扩展先确定要改善哪一种失败，再用同一组任务比较改动前后的结果。

---

## 实战练习

选择以下场景之一，设计一个完整的 Agent Harness 架构：

**场景 A：代码审查智能体**
- 工具集：Git 操作、文件读取、静态分析、评论发布
- 权限模型：只读模式 + 评论写入需确认
- 上下文策略：按 PR 维度压缩，保留变更摘要
- 钩子：自动运行 lint、类型检查，结果注入上下文

**场景 B：运维监控智能体**
- 工具集：日志查询、指标获取、部署操作、告警管理
- 权限模型：查询自动通过，操作需双人确认
- 上下文策略：滑动窗口 + 异常事件优先保留
- 钩子：Webhook 通知、审计日志记录

**场景 C：文档生成智能体**
- 工具集：代码分析、文档模板、版本对比、文件写入
- 权限模型：自动模式（信任写入目标目录）
- 上下文策略：项目级记忆，跨会话保持风格偏好
- 钩子：格式检查、链接验证

对于你选择的场景，请完成以下设计：

1. 绘制组件关系图（对话循环、工具系统、权限管线、上下文管理、记忆系统、钩子系统之间的调用关系）
2. 定义至少三个工具的完整 `buildTool` 定义
3. 设计权限管线的四个阶段检查逻辑
4. 选择压缩策略并说明触发条件
5. 定义至少两个钩子及其预期行为

### 延伸练习：实现一个最小 Agent Harness

照本章的六步路线图，动手实现一个能运行的最小 Agent Harness。建议按以下顺序实现：

**Week 1: 对话循环 + 工具系统**
- 实现核心的 `agentLoop` 函数
- 实现 `buildTool` 工厂函数
- 定义 2-3 个基础工具（文件读取、文件列表、命令执行）
- 验证：能完成简单的"读取文件并回答问题"任务

**Week 2: 权限管线 + 上下文管理**
- 实现四阶段权限检查
- 实现简单的 snip 压缩策略
- 添加 token 计数和预算检查
- 验证：能安全地执行需要确认的操作，长对话不会溢出

**Week 3: 记忆系统 + 钩子系统**
- 实现简单的记忆提取和注入
- 实现 Shell 命令钩子执行器
- 添加 session_start 和 post_tool_use 钩子
- 验证：记忆跨会话保持，钩子能正确拦截和修改行为

**Week 4: 测试与生产化**
- 为核心组件编写单元测试
- 添加结构化日志
- 实现错误恢复和断路器
- 在真实项目中使用并收集反馈

**最小可运行案例：** 用固定输入观察请求、工具执行和结果三步（Python 3.12 标准库，无第三方依赖）。这里的调用是写死的，没有连接模型，也没有实现通用调度。把代码存成 `case.py` 后运行 `python case.py`；掌握三步关系后，再完成 15.4 的恢复实验。

**版本锁：** Python 3.12 标准库，无第三方依赖。
**预期结果：** 三行：`user: add 2 + 3`、`tool: add(2, 3)`、`assistant: 5`
**前置：** 第 14 章的 Plan 门；**回链：** 第 2 章的主循环

```python
# exercise: ch15
# expected:
# user: add 2 + 3
# tool: add(2, 3)
# assistant: 5
def add(a, b):
    return a + b
def harness(prompt):
    print(f"user: {prompt}")
    print("tool: add(2, 3)")
    print(f"assistant: {add(2, 3)}")
harness("add 2 + 3")
```

---

## 关键要点

1. **循环状态模式：** 使用 `while(true)` + `State` 对象 + `continue` 管理循环状态，比递归调用更易调试和维护。Claude Code 的核心查询函数约 1700 行，写的就是这个模式，处理了十余种状态转换路径。循环优于递归的三个理由：状态恢复更自然、中止更可控、调试更直观。

2. **工具契约与默认拒绝：** 工厂函数统一工具定义，输入 Schema 检查参数，权限策略决定是否执行。默认拒绝能减少漏配时的暴露，但仍需测试路径解析、授权范围和执行入口。

3. **依赖注入隔离 I/O：** `QueryDeps` 模式将所有外部依赖抽象为可注入接口，核心逻辑因此能在不同环境（CLI、SDK、测试）里复用。核心原则是"核心不知道自己运行在哪里" -- 环境差异封装在适配器中，而非在核心逻辑中做条件判断。

4. **渐进式压缩：** 多层压缩策略（裁剪、微压缩、摘要）根据 Token 使用率逐级触发，避免一刀切的信息丢失。选择压缩策略时需要考虑"什么信息最重要" -- 信息损失是相对的，关键在于保留对当前任务最有价值的部分。

5. **恢复先分类：** 区分输入错误、暂时不可用与结果未知。限制重试预算；需要断路器时明确冷却与探测规则。外部副作用的去重由接收方协议保证，本地检查点不能单独完成这件事。

6. **特性开关驱动的渐进式发布：** 编译时特性开关让新功能可以安全地渐进发布，未启用的代码在产物中完全不存在。三层开关策略（编译时、运行时配置、远程特性标志）分别适用于不同的发布场景。

7. **安全纵深防御：** 从工具级别（`isDestructive`）到系统级别（工作区信任、预算上限），每一层都提供独立的安全保证。Agent 系统的安全威胁模型与传统应用有本质不同 -- LLM 的输出本身就是攻击向量，需要在每一层都建立防御。

8. **可观测性支撑生产化：** 从结构化日志到聚合指标到分布式追踪，可观测性的四个层次撑起 Agent 系统的调试、优化和合规。没有可观测性的 Agent 系统是一个黑箱，出了问题只能靠猜测。

> ①按六步路线搭建最小 Harness，逐步验证各模块的交接。②把失败默认拒绝、依赖注入、断路器和状态管理落实到具体路径。③上线前补测取消、错误处理与部署配置，教学示例本身不构成生产验收。

---

## 15.6 搭建 Agent Harness：常见翻车 / 正确做法

自己搭 Harness 出错，多是把顺序搞反了：先让车跑起来，再回头补安全。下面按常见翻车列出对应的改法。

| 常见翻车 | 正确做法 |
|---------|---------|
| 用手写递归实现对话循环，状态一多就没法调 | 循环优于递归：`while(true)` + `continue`，状态在固定位置重赋值（15.1 原则一） |
| 工具字段变化后，输入校验与接口描述不一致 | 共用参数定义，权限策略另行实现并测试（15.1 原则二） |
| 权限做成一道总开关，要么全放要么全拦 | 渐进式四阶段：前一段拒了，后一段不必跑（15.1 原则三） |
| 先跑通再补权限，结果第一次真跑就删了不该删的东西 | 安全线先立：Step 3 权限管线排在工具系统之后、上下文管理之前（15.2） |
| 全量加载所有工具、所有记忆，启动慢、上下文也大 | 渐进披露：用到才加载（15.2 Step 2/5） |
| 假设事后钩子能撤销已经发生的操作 | 写明事件时机、返回语义与失败处理；补偿需要额外设计（15.1 原则五） |
| 循环依赖缠在一起，改一处崩一片 | 打破循环依赖：把共享状态抽成独立模块（15.3） |
| 直接照搬 Claude Code 的每个设计，不管自己场景 | 学原则不学形状：先问这个决策在自己的约束下还成立吗（15.1） |

> **交叉引用：** 自己搭线束这条路在另一套 harness 上怎么走，参见 omp 分册第 33 章《总复习：从启动到工具注册》与第 28 章《SDK 与 RPC 入门》。

---

**全书结语**

回到章首的冷启动问题：取消后子进程是否退出，工具报错能否归类，换环境后配置是否可追溯。这些都需要运行记录和测试来回答。增加一个模块，还要确认它怎样影响已有的权限、状态与恢复路径。

下一步可以选一个真实但范围有限的任务，留下输入、预期副作用和失败用例。先验证正常执行，再制造一次拒绝、一次中断和一次回执丢失。能说明每次操作发生了什么、哪些结果仍不确定，以及下一步该如何核对，这套 Harness 才有了继续扩展的依据。
