# 卷一·02D：不用真实模型，怎样测出该继续还是该停

前置：02A 的工具往返与请求快照、02B 的取消边界、02C 的次数与不完整参数。学习目标：写出可检查的约定；区分业务结果与循环状态；用确定性替身触发分支；让测试发现漏发消息；隔离各用例状态。

## 跟做

需要 Python 3.10+，只用标准库，无网络、密钥或第三方依赖。解压正式练习包后运行：

```bash
python exercise.py --test
python exercise.py --json
python exercise.py --answers
python exercise.py --demo-red
```

`--test` 运行七项测试，应退出 0。`--demo-red` 故意接入漏发工具结果的教学适配器，同样七项测试应有一项失败，退出 1；此命令用于演示缺陷，不能当作发布检查。直接运行 `python exercise.py` 检查弱测试、完整测试、故障适配器和原流程的对照是否符合约定，正常退出 0。

也可以运行 `python -m unittest test_exercise -v`。仓库内命令为 `python video/series/lessons/vol01-02d/exercise.py --test`。每项测试重新创建库存与预设模型。先填表，再核对 [答案](answers.md)。

## 实验与来源

正式包原样附带 `examples/harness/tool_roundtrip.py`。本课使用原书循环，通过参数注入预设模型、内存库存和权限函数；`drop_result_runner` 只在发送前过滤工具结果消息，不改循环内部历史。因此库存和结束状态都可通过，第二次请求的送达断言会失败。原书源码保持不变。脚本不检查输入是否符合真实服务完整协议，也没有模型推理。

七项测试分别检查允许、拒绝、直接结束、请求预算、不完整响应、送达内容与编号、用例状态隔离。共享库存反例为教学演示，不混入正常测试。实际临时文件、进程、网络、取消与生产持久化不在本实验范围。

依据书稿 `第一部分-基础篇/02-对话循环-Agent的心跳.md` 的 §2.3、§2.4 和实战练习。`QueryDeps` 的模型调用、轻量压缩、自动压缩、UUID 生成四类依赖仅作书稿接口说明；本 Python 课件没有实现或验证该产品接口。

## 制作文件

[讲稿](script.md)、[分镜](storyboard.json)、[程序](exercise.py)、[测试](test_exercise.py)。14 幕，含预测、跟做、答案揭晓，保留“小电讲电路”笔身署名、手写重点与小灯泡。输出目录为 `video/ch02/out/vol01-02d-v1/`，实际制作状态见 `video/series/production.md`。
