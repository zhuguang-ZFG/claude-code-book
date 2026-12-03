# 卷一·03C：先找工具，再翻开说明书

前置：03A 的工具契约、03B 的本轮工具范围。对应第 3 章 §3.2 的延迟发现概念。

本课沿着摘要、完整定义、请求快照和执行记录，解释“搜到了”“加载了”“这轮提供了”的区别。保留书店库存示例、署名笔绘、手写重点、卡片移动和轻电子配乐。

## 运行练习

需要 Python 3.12+，只用标准库，无密钥、无网络。解压后在当前目录运行：

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --answers
python exercise.py --test
python exercise.py --json
```

先写下每组搜索命中、加载名称、本轮提供、权限、执行次数和剩余库存，再对照 [答案](answers.md)。十项测试应通过；每组独立从五本库存开始。

## 实验范围

`tool_visibility.py` 和 `tool_roundtrip.py` 原样复制自随书示例。新增 `exercise.py` 用字面关键词查摘要，把内存中的定义复制到加载区，并生成新的请求快照。`discover` 是本地教学入口，搜索由脚本直接驱动；没有发送真实模型请求、远程 MCP 请求、安装插件或模拟产品的完整发现协议。

加载只改变本地定义状态，执行仍检查本轮提供范围与权限。字节表统计规范化 UTF-8 JSON，不是 token、价格或耗时测量。搜索与加载分步展示是教学设计，不要求真实平台必须采用相同调用顺序。

## 资料与制作

讲稿见 [script.md](script.md)，分镜见 [storyboard.json](storyboard.json)，资料边界见 [source-notes.md](source-notes.md)。配音继续使用现有 Yunxi；不采用语音克隆。下一单元 03D 讲工具筛选与配置。
