# 第2章：对话循环 -- Agent 的心跳

让 Agent 跑测试，它跑偏了，你按 Ctrl+C。界面停了。模型还在生成 token，子进程还在写文件，重试定时器已经排进队列。停掉的只是打印。

判断“一轮结束了”，还要看模型有没有收到工具结果、工具有没有真正停止。先用一个更小的离线实验观察前一种区别：请求预算用完时，库存可能已经被预留。

在书籍仓库根目录运行下面的命令，只需 Python 标准库。运行前先猜：`limit` 限制为一次模型请求，工具还能预留库存吗？

```bash
python examples/harness/tool_roundtrip.py
```

先只看输出中的 `allow` 和 `limit`：两行的 `reservations` 都是 `1`。前者请求模型两次，工具结果回到了第二次请求；后者只请求一次，状态是 `request_limit`，工具却已经做完预留。**循环停了，并不代表什么都没发生。**

脚本用预设响应代替真实模型，不调用外部服务；它演示请求、执行和结果回填，没有模拟 Ctrl+C。读完本章，你可以沿着这份记录找到调用 ID、工具结果和终止原因，再判断取消信号还应传到哪里。[实验说明](../examples/harness/tool-roundtrip.md)列出了完整输入与五组输出。

> **开门一句话：**对话循环逐步交出事件，调用方据此显示进度；取消和资源清理还需要底层操作配合。

第一次先读 2.1、2.2 和 2.4，跟完一次事件交付与状态转换；需要替换依赖、验证不同分支时，再读 2.3 与章末练习。

## 2.1 异步生成器：对话循环的骨骼

异步生成器把事件交付组织成一条可逐步消费的链：界面取一个事件，处理完再取下一个。但把主循环写成 `async function*`，不会让模型请求、子进程和定时器自动响应取消。阅读本章时，要分别追踪事件往外走的路径和取消信号往内走的路径。

<!-- block: ch02.b-4fcb835b -->
Claude Code 的对话主循环是以 `async function*` 定义的异步生成器，用于逐步交付流式事件。它可以在 `yield` 处暂停，并在消费者再次取值时恢复；一次调用因此能逐步交出文本、工具进度和结果。

一个只返回最终结果的函数，难以表达这些中间过程：模型逐步生成回复，工具可能长时间运行，用户还可能中断任务。回调、事件流和异步生成器都能组织这类交互；本章分析的是生成器方案。

<!-- block: ch02.b-495b008f -->
这些需求超出了同步函数调用的能力，异步生成器作为可暂停、可恢复的协程，在生产者（对话循环）和消费者（UI 渲染层）之间建立实时事件管道。

具体看消费者怎样取值：UI 调用一次 `next()`，循环运行到一个 `yield`，交出事件后暂停；UI 处理完，再调用 `next()`，循环才继续。这就是这里的背压：让上游等下游，而不是另开一个无限增长的待显示队列。它只约束这条拉取链；如果子进程仍在往独立缓冲区写日志，那个缓冲区仍需自己的容量和取消控制。按 Ctrl+C 也一样：停止取事件只会停住显示，真正停止工作还得把取消信号传到正在等待的操作，再走清理路径。

```ill
ch02-cancel-chain
```

```mermaid
flowchart TD
    subgraph layer1["第一层：流式输出"]
        direction LR
        e1["事件1"] -->|"yield"| e2["事件2"] -->|"yield"| e3["事件3"]
    end

    note1["UI 即时渲染每个事件，用户无需等待全部完成"]

    subgraph layer2["第二层：可取消性"]
        cancel["AbortSignal 通知底层操作；return() 请求关闭生成器"]
        clean["操作响应取消后，沿 finally 清理资源"]
        scene2["对应场景：用户按 Ctrl+C 中断操作"]
        cancel --> clean --> scene2
    end

    subgraph layer3["第三层：背压控制"]
        bp["消费者再次 next() 前，生成器停在 yield"]
        mem["限制这条拉取链；独立缓冲区仍须限容"]
        scene3["对应场景：工具执行产生大量输出时"]
        bp --> mem --> scene3
    end

    layer1 --- note1
    layer1 ~~~ layer2
    layer2 ~~~ layer3

    classDef layer fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef note fill:#f0fdf4,stroke:#22c55e,stroke-width:1px,color:#166534
    class layer1,layer2,layer3 layer
    class note1 note
```

### 函数签名与 AsyncGenerator 模式

<!-- block: ch02.b-950e8cc9 -->
整个对话循环的入口是一个导出的异步生成器函数，它接受一个参数对象，可向外产出五种类型的事件（流式事件、请求开始事件、消息、墓碑消息、工具调用摘要），最终返回一个表示对话终结状态的对象。

这个函数签名蕴含了三层设计决策：

<!-- block: ch02.b-d91bdfd7 -->
1. **Yield 类型联合体（Union of yielded types）**：接口把流式事件、请求开始、消息、墓碑消息和工具摘要放进同一事件序列，调用方按类型分别处理。单条生成器链保留其交付顺序；多个并发工具的完成顺序仍由调度器协调，联合类型本身不负责排序。

<!-- block: ch02.b-300c5d5d -->
2. **返回类型 Terminal**：生成器可以返回终结状态，但 `for await...of` 只消费 `yield` 值，不会把最终的 `return` 值交给循环体。需要终结状态时，应显式调用 `await iterator.next()`，在 `done === true` 时读取该结果的 `value`，或在另一个生成器内通过 `yield*` 捕获委托返回值。不能将循环变量当作最终状态。

<!-- block: ch02.b-b8c32f1b -->
3. **参数对象**：将所有入参封装在一个结构化对象中，而非散列参数，调用方按需给字段即可。关键字段包括消息历史、系统提示词、权限检查函数、工具执行上下文、最大循环次数等。

调用方通过 `next()` 拉取事件，生成器通过 `yield` 交付事件。这样可以沿调用链逐层追踪一次交付发生在哪里；外部操作的生命周期仍要另行管理。

<!-- block: ch02.b-350df6e6 -->
> **方案对比：** 回调模式需要额外组织事件顺序和消费速度；单个 Promise 只表示一次完成，不能单独承载连续事件。RxJS Observable 能表达事件流，但需要额外依赖与相应的订阅管理。这里用 AsyncGenerator，是为了以原生语法逐个交出事件；取消仍要由调用方、底层操作和清理逻辑共同实现，不是 `async function*` 自动提供的能力。

### 流式事件类型

对话循环中流转的事件可分为以下几类，它们共同构成了对话过程的"心跳信号"：

- **stream_request_start**：每次 API 请求开始前发出，告知 UI 层一个新请求即将发起。在循环的每次迭代开头都会发出此事件。这个事件的实用价值在于 UI 可以展示"正在思考..."的状态指示器。

- **StreamEvent**：来自 Anthropic API 的原始流式事件，包括文本块增量（`content_block_delta`）、thinking 块、tool_use 块等。这些事件直接从 API 响应流透传给 UI。想象你在看一场直播：StreamEvent 就是视频流中的每一帧画面，UI 层负责将这些画面拼接成流畅的视频。

- **Message**：结构化的消息对象，包括 `AssistantMessage`（助手回复，可能包含 tool_use 块）、`UserMessage`（用户输入或 tool_result）、`SystemMessage`（系统通知）等。与 StreamEvent 不同，Message 是经过解析和结构化的，相当于直播结束后的回放，画面经过了编辑和组织。

- **TombstoneMessage**：当流式回退（streaming fallback）发生时，已经产出的那部分消息要打上废弃标记。墓碑消息告诉 UI 移除对应的历史消息。这个名字来自程序员熟知的"墓碑标记"模式：就像墓碑标记了一个生命的终结，TombstoneMessage 标记了一条消息的"失效"。

<!-- block: ch02.b-9b219a6d -->
- **ToolUseSummaryMessage**：在一批工具执行完成后，异步生成的简要摘要，用于在 UI 中折叠展示工具调用结果。这对于长时间的 Agent 会话尤为重要：如果没有摘要，几十次工具调用的完整输出会淹没整个屏幕。

### 消息类型体系

Claude Code 的消息系统定义了清晰的角色分工。核心消息类型包括：

```mermaid
classDiagram
    class UserMessage {
        +用户输入
        +承载工具执行结果(tool_result)
    }
    class AssistantMessage {
        +文本块
        +工具调用块(tool_use)
    }
    class SystemMessage {
        +系统级通知
        +权限变更
        +模型回退提示
    }
    class AttachmentMessage {
        +文件变更通知
        +内存文件内容
        +任务通知
    }
    class ProgressMessage {
        +工具执行进度
        +Bash 输出流
        +文件读取进度
    }
    class TombstoneMessage {
        +标记消息废弃
        +流式回退触发
    }
    class ToolUseSummaryMessage {
        +工具调用摘要
        +UI 折叠展示
    }

    UserMessage : API 角色为 user
    AssistantMessage : 可同时包含文本和工具调用
    SystemMessage : 不参与 API 通信
    TombstoneMessage : 标记消息"失效"
```

<!-- block: ch02.b-52497bfc -->
- **UserMessage**：承载用户输入，也承载客户端工具的执行结果。在 Anthropic Messages API 中，`messages` 的角色是 `user` 或 `assistant`；系统提示通过顶层 `system` 参数传入。工具结果放在 `user` 消息的 `tool_result` 块中，并用 `tool_use_id` 对应助手发出的调用 ID。这是该协议的约定，不是所有模型 API 的通用角色规则。
- **AssistantMessage**：模型返回的消息，可能包含文本块和 tool_use 块。当模型检测到需要调用工具时，响应中会包含 `type: 'tool_use'` 的内容块。AssistantMessage 的关键特性是它可能同时包含文本和工具调用：模型可能先输出一段解释（"我需要查看你的文件"），然后附加一个工具调用，Agent 的行为因此更加透明。
- **SystemMessage**：本书分析的内部事件类型，用于权限变更、模型回退等界面通知。它与 Messages API 的顶层 `system` 参数分属两个接口，不能因名称相近就当作同一种消息。
- **AttachmentMessage**：附件消息，承载文件变更通知、内存文件（CLAUDE.md）内容、任务通知等附加信息。
- **ProgressMessage**：工具执行的进度消息，用于实时反馈工具运行状态（如 Bash 命令的输出流、文件读取进度等）。

> **交叉引用：** 消息类型与第 3 章的工具渲染方法紧密相关。每个工具定义的 `renderToolUseMessage`、`renderToolResultMessage` 等方法决定了不同消息类型在终端中的视觉呈现方式。

---

## 2.2 一个完整 Turn 的生命周期

<!-- block: ch02.b-e588ade6 -->
现在跟着一个完整的 Turn 走一遍——从用户按下回车键，到模型答完或者决定调用工具——`queryLoop` 函数内部就是这么转的。

先追踪一个小任务：“读取 `package.json`，解释测试命令”。第一次 API 请求发出历史消息和工具定义，模型返回 Read 的 `tool_use`；运行时检查并执行它，得到文件内容，再把对应的 `tool_result` 加入消息列表。下一次 API 请求才带着这份结果让模型解释脚本。因此，一个用户任务可以经历多次模型请求；收到工具请求不等于工具已成功，工具成功也不等于模型已经看见结果。五个阶段就是在接这几次交接。

```mermaid
flowchart TD
    input["用户任务"] --> phase1["① 读取状态"]
    phase1 --> phase2["② 准备上下文"]
    phase2 --> phase3["③ 请求模型"]
    phase3 --> decision{"请求工具？"}
    decision -->|是| phase4["④ 校验与授权<br/>执行工具"]
    phase4 --> phase5["⑤ 回填结果"]
    phase5 --> phase1
    decision -->|否| terminal["检查停止原因"]
    classDef phase fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    class input,phase1,phase2,phase3,phase4,phase5 phase
```

### 先核对两次请求之间的消息

下面沿用随书库存实验：用户要求预留两本书，初始库存为 5。模型只提出调用，运行时完成校验、授权与执行，然后把结果送回模型。

| 时点 | 消息或动作 | 应核对的字段 |
| --- | --- | --- |
| 请求 1 | 发送用户需求 | `role: user` |
| 响应 1 | 助手请求 `reserve`，数量为 2 | `type: tool_use`，`id: call-1` |
| 执行 | 校验参数、检查权限、预留库存 | 库存从 5 变为 3 |
| 请求 2 | 保留助手调用，紧接用户工具结果 | `tool_use_id: call-1`，`is_error: false` |
| 响应 2 | 模型结束这一轮 | `stop_reason: end_turn` |

请求 2 中新增的两条消息如下。省略的是此前的用户需求和请求级配置，不是调用与结果的对应关系：

```json
[
  {
    "role": "assistant",
    "content": [{"type": "tool_use", "id": "call-1", "name": "reserve",
                 "input": {"sku": "book", "quantity": 2}}]
  },
  {
    "role": "user",
    "content": [{"type": "tool_result", "tool_use_id": "call-1",
                 "is_error": false, "content": "{\"reserved\": 2, \"remaining\": 3}"}]
  }
]
```

如果权限拒绝，仍需为 `call-1` 返回对应的错误结果；不要把“没有执行”写成“库存不足”。如果模型随后返回 `end_turn`，也只能说明这一轮结束，业务是否成功要查工具结果和库存记录。

这里的角色与字段依据 [Anthropic Python SDK v0.75.0 的消息类型](https://github.com/anthropics/anthropic-sdk-python/blob/2eb941512885bdea844cb46e3f93b60ffa51973b/src/anthropic/types/message_param.py)及同提交的 `tool_result_block_param.py`、`message_create_params.py`。随书实验只模拟其中一个小子集，不是 SDK 的替代实现。

### 阶段一：状态初始化

<!-- block: ch02.b-b2489b31 -->
`queryLoop` 是一个 `while(true)` 无限循环。每次迭代代表一次"模型调用 + 工具执行"的完整回合。在循环顶部，函数从状态对象中解构出当前迭代所需的变量，包括工具使用上下文、消息列表、自动压缩追踪、恢复计数器等。

状态对象是一个可变状态容器，包含跨迭代传递的全部状态：消息列表、工具上下文、自动压缩追踪、恢复计数器、turn 计数等。每次 `continue` 回到循环顶部时，都会写入一个新的状态对象。

<!-- block: ch02.b-3084d4d5 -->
构造新状态对象，使本轮读取与下轮交接的位置更容易检查。讨论原子更新时，必须限定它覆盖的操作与观察者。但对象赋值不等于事务：解构不会深拷贝嵌套的数组和对象，已执行的文件写入也不会随状态替换而回滚。若要获得稳定快照，需要明确哪些数据按轮次复制、哪些资源仍然共享。

### 阶段二：上下文预处理

在调用模型之前，循环执行一系列预处理步骤。这些步骤合起来是上下文预处理管线，目的是在有限的上下文窗口中保留最有价值的信息：

1. **工具结果预算**：工具结果太大就先截断，或者干脆持久化到磁盘，确保不超过上下文窗口限制。这类似于计算机科学中的"分页"机制：当数据太大无法全部放入内存（上下文窗口）时，将部分数据存储到磁盘，只保留摘要或引用。

2. **Snip 压缩**：启用历史裁剪后，系统裁的是消息序列本身，整条整条地丢，然后把返回的消息及释放的令牌数传入后续处理。它不同于截断某个超长工具输出，也不同于 MicroCompact 对工具结果正文的替换。

3. **Microcompact**：赶在自动压缩之前先轻量压一遍，用缓存编辑技术减少 token 消耗。Microcompact 的设计是"缓存友好"的：它尽量复用 API 侧已缓存的 token，避免因压缩导致缓存全面失效。

4. **Context Collapse**：选择性重构消息组，而不是立即把整段对话换成一份摘要。它与 AutoCompact 的区别在于处理范围和触发路径，不是“只折叠寒暄且绝不丢信息”。第 7 章还会说明，启用 Collapse 后会抑制普通自动压缩；这里列出预处理位置，不代表四种机制每轮都会执行。

<!-- block: ch02.b-7b170c19 -->
5. **系统提示组装**：将基础系统提示与动态上下文（如当前工作目录、用户配置等）合并为完整的系统提示。这一步的设计直接影响了缓存命中率：如果组装顺序不稳定，每次调用生成的 Prompt 字节内容可能不同，导致缓存失效。

<!-- block: ch02.b-4c37bb20 -->
6. **Autocompact**：如果上下文超过阈值，自动压缩机制会触发，将历史对话摘要为压缩后的消息，然后替换待发送的消息列表。Autocompact 是压缩管线的"最后一道防线"：当其他轻量级压缩手段都无法将上下文缩减到限制以内时，它会执行一次全量摘要。

<!-- block: ch02.b-fc1585d9 -->
7. **Token 阻断检查**：如果 token 数超过硬性限制，直接返回错误消息，不再发起 API 调用。这是一个"快速失败"机制：与其发送一个注定会失败的 API 请求，不如在本地就阻止它。

这七步包含裁剪、摘要、提示组装与预算检查，不能都叫压缩，也不能按一条固定的轻重顺序理解。具体机制受开关、阈值和恢复状态控制，有些路径会相互抑制。压缩仍无法满足预算时，循环必须停止或报告错误；它不保证无限对话始终可用。

### 阶段三：API 调用

所有预处理完成后，进入核心的 API 调用阶段。这里使用注入的模型调用依赖发起流式请求，将组装好的消息列表、系统提示和工具定义传递给模型 API。模型调用函数返回一个异步生成器，逐个产出流式事件。每次收到事件，循环执行以下逻辑：

- 如果事件包含 assistant 消息，将其加入助手消息数组。
- 如果事件包含工具调用块，将其收集起来，并标记需要后续工具执行。
- 如果启用了流式工具执行，可在某个调用块完整、参数解析与校验通过且获得授权后启动工具，不必等待后续所有响应内容。收到 `partial_json` 片段还不满足执行条件。

这个阶段的一个微妙之处在于：模型可能在一个响应中同时包含文本内容和工具调用。例如，模型可能先输出"我来看看你的 package.json 文件"，然后附加一个 Read 工具调用。循环需要正确处理这种混合输出：既要 yield 文本事件让 UI 渲染，又要收集工具调用块为后续执行做准备。

### 阶段四：工具调用检测与执行

当流式响应结束后，循环检查是否需要执行工具。如果模型没有请求调用工具，进入终止路径，检查各种退出条件（stop hooks、token budget 等）后返回。

如果模型请求了工具调用，循环执行工具：根据是否启用了流式执行，选择从流式执行器获取剩余结果，或使用传统的批量执行函数。

> **交叉引用：** 工具执行的详细机制（并发分区、流式执行器、状态机）在第 3 章的工具编排引擎部分有深入分析。

工具执行同样是一个异步生成器。每产出一个结果消息，循环就将其 yield 给上层消费者（UI），同时收集到工具结果数组中。

结果入历史与结果交给 UI 是两步操作。`yield` 只交出一个值，不会替你把它保存到下一轮消息中。应检查写入历史与交付事件的先后关系，并处理消费者中途停止的情况，否则界面看见的结果可能没有进入后续请求。

### 阶段五：工具结果回填与下一轮

工具执行完毕后，循环执行附件注入（内存文件、文件变更通知、排队命令等），然后将所有消息（原始消息 + 助手消息 + 工具结果）打包为新的状态对象，通过 `continue` 回到 `while(true)` 的顶部。

下一轮迭代将使用这个扩展后的消息列表重新调用模型，模型将看到之前的工具结果，然后决定是继续调用工具还是给出最终回复。

<!-- block: ch02.b-1f451e2b -->
附件注入让下一轮有机会看到新增信息，例如工具运行期间用户修改了 CLAUDE.md。这里得到的是采集时的观察；采集结束后文件仍可能变化。需要依据文件版本做写入判断时，还应在实际执行前复核，不能把附件视作整个环境的事务快照。

### 终止条件判断

对话循环的终止发生在多个位置，每个终止原因对应不同的系统状态和清理逻辑：

<!-- block: ch02.b-f796e356 -->
| 终止原因 | 触发条件 | 用户体验 | 设计意图 |
|----------|----------|---------|---------|
| `completed` | 模型正常回复且无工具调用 | Agent 给出最终回复 | 表示循环正常结束，任务成效另行验收 |
| `aborted_streaming` | 用户在响应期间中断 | 界面报告取消 | 取消请求还须由模型连接与底层操作响应 |
| `aborted_tools` | 工具执行期间中断 | 工具进入取消与清理路径 | 核对实际退出与已发生的副作用 |
| `max_turns` | 达到最大循环次数 | Agent 停止并说明原因 | 防止无限循环消耗 token |
| `blocking_limit` | Token 数超过硬性限制 | Agent 报错退出 | 硬性安全边界，防止 API 错误 |
| `prompt_too_long` | 上下文过长且恢复失败 | Agent 报错退出 | 所有压缩手段已用尽 |
| `model_error` | API 调用异常 | Agent 报错并展示错误信息 | 网络或服务端问题的优雅降级 |
| `stop_hook_prevented` | Stop hook 阻止继续 | Agent 停止并说明原因 | 用户配置的自动停止条件 |
| `hook_stopped` | 工具 hook 阻止继续 | Agent 停止并说明原因 | 外部 Hook 脚本的决定 |
| `image_error` | 图片尺寸/格式错误 | Agent 报错退出 | 输入数据格式问题 |

<!-- block: ch02.b-e44b1398 -->
> **设计洞察：** 十种终止原因的精细划分并非过度设计。在调试 Agent 行为时，准确的终止原因是定位问题的第一线索。如果所有错误都返回一个笼统的"error"，开发者将无从判断是 API 超时、上下文溢出还是用户中断导致了问题。细粒度的终止原因是"可观测性"（Observability）的基础。

这些终止原因还可以分为三类：

```mermaid
flowchart TD
    subgraph normal["正常终止"]
        completed["completed<br/>循环正常结束"]
    end

    subgraph user_stop["用户主动终止"]
        aborted_s["aborted_streaming<br/>用户 Ctrl+C 中断"]
        aborted_t["aborted_tools<br/>工具执行期间中断"]
    end

    subgraph error["异常终止"]
        max_turns["max_turns<br/>达到最大循环次数"]
        blocking["blocking_limit<br/>Token 超过硬性限制"]
        too_long["prompt_too_long<br/>上下文过长且恢复失败"]
        model_err["model_error<br/>API 调用异常"]
        stop_hook["stop_hook_prevented<br/>Stop hook 阻止"]
        hook_stop["hook_stopped<br/>工具 Hook 阻止"]
        img_err["image_error<br/>图片尺寸/格式错误"]
    end

    classDef ok fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    classDef user fill:#fef9f0,stroke:#f59e0b,stroke-width:2px,color:#92400e
    classDef err fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    class completed ok
    class aborted_s,aborted_t user
    class max_turns,blocking,too_long,model_err,stop_hook,hook_stop,img_err err
```

- **正常终止**：`completed`——循环完成，不代替任务验收
- **用户主动终止**：`aborted_streaming`、`aborted_tools`——用户决定停止
- **异常终止**：其余七种——系统遇到了无法继续的情况

异常终止需要请求取消、释放资源并记录原因。清理也可能失败，外部副作用可能已经发生；日志应区分“发出取消”“确认退出”和“结果未知”。第 15 章的回执丢失实验会继续讨论最后一种情况。

一个 Turn 走四拍：提问、模型点工具、工具跑完、结果回填再问。

```ill
ch02-turn-loop
```

> **交叉引用：** 想看这一圈在真实终端里第一次跑起来的样子，参见 omp 分册[第 6 章《第一次对话》](../omp/ch06.md)。

---

<!-- block: ch02.b-eafe3df9 -->
## 2.3 依赖注入与可测试性

### QueryDeps 接口

对话主循环最关键的工程决策是依赖注入模式。系统定义了一个精简的依赖接口，包含四个核心依赖：模型调用函数、轻量压缩函数、自动压缩函数和 UUID 生成器。

生产环境的依赖实现返回真实的 API 调用、压缩逻辑和随机 UUID 生成器。

在主循环中，通过参数获取依赖，如果未提供则使用生产环境默认值。测试时，调用方可以传入自定义的依赖对象，替换掉真实的 API 调用、压缩逻辑和 UUID 生成器。正如设计注释所说：

> "Passing a deps override into QueryParams lets tests inject fakes directly instead of spyOn-per-module -- the most common mocks (callModel, autocompact) are each spied in 6-8 test files today with module-import-and-spy boilerplate."

<!-- block: ch02.b-f57c46ac -->
这段注释揭示了一个重要的工程洞察：没有依赖注入，测试代码只能靠模块级的 spy/mock 去替换外部依赖。这种 spy-per-module 的模式有几个问题：它耦合了测试代码与模块内部结构，当模块重命名或移动时测试需要同步修改；它在多个测试文件中重复相同的 mock 样板代码；它可能因为模块缓存导致测试之间的状态泄漏。

依赖注入把这三个问题一起解决了：测试只需传入一个自定义的依赖对象，不关心模块内部结构；每个测试用例创建独立的依赖实例，避免了状态泄漏；依赖接口是明确的，当接口变化时编译器会指出需要更新的测试。

### 为什么对话循环采用函数式设计

Claude Code 的对话循环选择 `async function*` 而非 class，这个选择有其深层考量：

<!-- block: ch02.b-017ed0a3 -->
1. **状态按会话归属**：每次调用都可以创建自己的局部变量，便于隔离消息和计数器。但闭包捕获的外部对象仍可能共享。每个会话独占一个 class 实例同样可以隔离状态；关键是对象由谁拥有、哪些引用跨会话复用。

<!-- block: ch02.b-8967fb7d -->
2. **生成器的背压语义**：消费者请求下一个值之前，生成器停在 `yield`。这个约束作用于当前拉取链，不能限制后台子进程、网络库或日志队列的独立缓冲区。大量输出还需要容量上限、截断或落盘策略。

<!-- block: ch02.b-13c277f8 -->
3. **取消传播**：`.return()` 请求关闭生成器，并执行适用的 `finally` 清理块，但不能自行打断正在等待的 Promise，也不会自动取消外部 I/O。及时取消需要 `AbortController` 以及主动响应信号的 API、工具和子进程；资源释放仍需由明确的清理路径负责。

4. **可组合性**：`yield*` 委托语法允许将子生成器的输出直接转发。主循环的结果经委托语法传到外层生成器，工具执行也串在同一条链上。生成器链把不同层次的代码无缝拼在一起：对话循环产出事件，工具执行也产出事件，上层 UI 只需要一个统一的 `for await...of` 循环就能消费所有层次的事件。

检查状态隔离时，用两个会话同时运行，再让其中一个取消或更新规则，观察另一个是否受影响。无论采用函数还是 class，都要标出共享连接、缓存和权限对象的归属，不能靠语法形式证明隔离成立。

---

## 2.4 状态转换模型

### State 类型与 Continue/Terminal

<!-- block: ch02.b-b6bd4f82 -->
对话循环的核心状态机由两个概念驱动：可变循环状态（State）和终止信号（Terminal）。

State 类型定义了循环的完整可变状态，包含消息列表、工具使用上下文、自动压缩追踪状态、输出 token 恢复计数器、是否已尝试响应式压缩、输出 token 覆盖限制、待处理的工具摘要、stop hook 是否激活、turn 计数，以及上一次继续循环的原因。每次 `continue` 回到循环顶部时，都会构造一个全新的状态对象。`transition` 字段记录了上一次 continue 的原因，用于在恢复逻辑中避免重复执行相同的恢复路径。

Terminal 和 Continue 类型定义在独立的模块中。Terminal 标记对话的终结（携带 reason 字段），而 Continue 标记继续循环的决策（携带 reason 和可选的附加信息）。

这个三元模型（State + Continue + Terminal）让编译器检查字段和分支形状；转换是否符合业务语义，仍需测试：

- State 是"可变但可控"的数据容器，每次 continue 都创建新实例
- Continue 是"继续"的信号，携带原因和附加信息，指导下一轮迭代的行为
- Terminal 是"终止"的信号，携带原因，结束循环并返回给调用方

### 状态转换的决策逻辑

<!-- block: ch02.b-c375317a -->
整个循环的状态转换可以归纳为以下状态机：

```mermaid
flowchart TD
    init["初始化"] --> preprocess["预处理"]
    preprocess --> api["API调用"]
    api --> has_tool{"工具调用?"}

    has_tool -->|无工具| no_tool["终止检查"]
    has_tool -->|有工具| yes_tool["工具执行"]

    no_tool --> done{"终止结果"}
    done -->|完成| terminal1["Terminal: completed"]
    done -->|stop hook| terminal2["Terminal: stop_hook_prevented"]
    done -->|recovery| recovery_path["continue → recovery"]

    yes_tool --> result["结果回填"]
    result --> next_turn["continue → next_turn"]
    next_turn -.->|下一轮| init

    recovery_path -.->|重试| init

    classDef state fill:#e8f4f8,stroke:#2196F3,stroke-width:2px,color:#1565C0
    classDef decision fill:#fef9f0,stroke:#f59e0b,stroke-width:2px,color:#92400e
    classDef terminal fill:#fef2f2,stroke:#ef4444,stroke-width:2px,color:#991b1b
    classDef cont fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534
    class init,preprocess,api,no_tool,yes_tool,result state
    class has_tool,done decision
    class terminal1,terminal2 terminal
    class next_turn,recovery_path cont
```

关键的转换路径包括：

1. **next_turn**：正常的工具调用后继续。消息列表扩展为原始消息加上助手消息和工具结果，turn 计数递增。这是最常见也是最简单的转换路径。

2. **max_output_tokens_recovery**：模型输出截断时，注入恢复消息后继续循环。恢复消息指导模型从截断处继续。最多重试 3 次。这个路径的存在是因为 LLM 的输出有时过长，API 会截断它。这不算错误，只是模型"说得太多"了。恢复消息相当于告诉模型"你刚才的话说到一半中断了，请从中断处继续"。

3. **max_output_tokens_escalate**：首次截断时尝试提升输出 token 限制，而非注入恢复消息。这是一种更直接的恢复策略：与其让模型从中断处继续，不如给它更大的输出空间，让它一次性完成。只有当提升限制后仍然截断时，才回退到 recovery 路径。

4. **reactive_compact_retry**：上下文过长时，通过响应式压缩恢复。压缩失败则终止循环。这个路径是对话循环的"紧急刹车"：当所有预防性压缩手段都没能阻止上下文溢出时，reactive compact 作为最后的恢复手段尝试挽救对话。

5. **collapse_drain_retry**：上下文折叠的溢出恢复路径。优先于响应式压缩执行，因为折叠保留粒度更细的上下文。恢复手段按"最小信息损失"排序：哪个丢得最少，先用哪个。

6. **stop_hook_blocking**：Stop hook 返回阻塞错误时，将错误注入消息列表后继续，让模型有机会修正。这个路径展示了 Agent 系统的一个关键设计理念：**错误不一定是终止条件，也可以是反馈信号。** 模型收到 hook 的错误信息后，可能会调整策略并尝试不同的方案。

<!-- block: ch02.b-a9aa0f71 -->
7. **token_budget_continuation**：Token 预算管理触发的继续，注入一个提示消息提醒模型注意预算。这类似于手机流量套餐的"余额不足提醒"：提醒用户注意剩余流量，不立即断网。

<!-- block: ch02.b-f232a379 -->
`transition` 字段记录本轮为何继续，后续判断可以据此限制重复恢复。但记录原因不会自动排除冲突，仍需测试恢复次数、压缩状态和预算边界的组合。

每条 Continue 路径都记下原因（transition reason）。Agent 行为异常时，顺着 transition 链往回走，就能找到是哪一跳引入的问题。

自己写循环最容易踩的坑，是只留一个出口、只记一种原因。岔路列全：

| 常见翻车 | 正确做法 |
|:--------:|------|
| 循环只判断"有没有工具调用"，没有就退出 | 十种终止原因分开记，`completed` 与 `model_error` 走的不是同一条出口 |
| 模型输出截断在半路，就原样重发同一份消息 | 先考虑抬高输出上限，仍截断再注入恢复消息，最多重试 3 次 |
| Ctrl+C 只关掉界面，工具和定时器照跑 | 取消信号一路传到工具，`finally` 里做完清理再退 |
| 上下文满了直接丢掉最早的几条消息 | 按机制的触发条件和信息代价处理，仍超预算则停止 |
| 多个会话意外共用可变状态 | 明确状态归属，检查嵌套引用，并测试会话隔离 |

---

## 实战练习

**练习 1：看见第二次模型请求**

在仓库根目录运行 `python examples/harness/tool_roundtrip.py`。这是标准库实现的离线实验，不需要 API 密钥。先预测 `allow` 行会发起几次请求，再阅读 [实验说明](../examples/harness/tool-roundtrip.md)，检查 `model.requests[1]`：助手的调用和用户的结果是否都保留了，两个 ID 是否对应。

**练习 2：预算耗尽时发生了什么**

比较 `allow` 与 `limit`：两者都只执行一次工具、都预留了库存，但后者只发起一次模型请求。解释为什么 `request_limit` 不能解读为“什么都没做”，并指出结果停在哪一层、模型是否看见了它。

**练习 3：给循环一个不能执行的响应**

把脚本响应的停止原因设为 `max_tokens`，再把完整 `input` 对象改成半截 JSON 字符串。两种情况都应抛出 `ProtocolError`，本轮工具不执行。这个小循环没有截断恢复逻辑；若要扩展它，应先设计恢复次数、参数完整性检查与副作用记录。

<!-- block: ch02.b-0f67253c -->
**练习 4：替换依赖，而不改循环**

`ScriptedModel` 按预先编排的顺序返回响应，并保存每次请求的副本。把第一条响应改为直接 `end_turn`，库存应保持 5。再比较“循环结束”和“预留成功”两个断言：哪个断言检查协议，哪个断言检查业务？这个区别也是集成真实模型后设计评测的起点。

**最小可运行案例：** 下面用生成器演示事件顺序（Python 3.12 标准库，无第三方依赖）。它没有模型请求、调用 ID、校验或权限检查；完整消息往返见上面的随书实验。把代码存成 `case.py` 后运行 `python case.py`。

**版本锁：** Python 3.12 标准库，无第三方依赖。
**预期结果：** `[('tool_use', 'read'), ('tool_result', 'READ'), ('done',)]`
**前置：** 第 1 章的四步状态链；**回链：** 第 1 章 1.2 节的异步生成器对话主循环

```python
# exercise: ch02
# expected: [('tool_use', 'read'), ('tool_result', 'READ'), ('done',)]
def loop(request):
    yield ("tool_use", request)
    yield ("tool_result", request.upper())
    yield ("done",)
print(list(loop("read")))
```

---

## 关键要点

1. **AsyncGenerator 适合做 Agent 循环的载体**：`yield` 逐步交出事件，`yield*` 委托子生成器，`.return()` 请求关闭生成器。真正的及时取消还需要底层 I/O 响应取消信号，并由清理路径释放资源。把这几件事分开，才不会把“界面停了”误认为“工具停了”。

2. **上下文管理有失败出口**：裁剪、缓存编辑、折叠与摘要的作用范围不同，触发条件也不同。压缩后仍超过预算，就停止请求并保留原因。

3. **状态交接需要明确边界**：每轮构造新 `State` 并记录 `transition`，有助于定位转换；还要核对嵌套引用和外部副作用，不能把对象替换当成事务。

<!-- block: ch02.b-cf88cfe0 -->
4. **依赖注入便于验证分支**：用可控的模型、压缩函数和 UUID 生成器替换真实依赖，能稳定复现终止与恢复路径。工具执行、日志和持久化仍可能产生其他副作用，需按实际调用链检查。

5. **终止不是失败，是设计**：十种终止原因各有其触发条件和清理逻辑。理解这些终止路径是理解整个循环健壮性的关键。在生产级 Agent 系统中，错误的终止处理比错误的正常流程更危险，因为它可能导致资源泄漏、状态不一致或用户数据丢失。

> ①用 yield 和 yield* 追踪事件怎样交给调用方。②检查取消信号是否传到实际等待的 I/O，并确认资源清理。③通过 QueryDeps 替换外部依赖，验证继续与终止分支。

第 3 章转到工具系统：一次工具调用从 schema 校验到执行、渲染，走完整条路要过哪几道关。
