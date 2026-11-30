# 执行结果练习：日志、退出与验收

对应 Omp 第 10 章。只需 Python 3.12+，使用标准库；无需模型、联网或安装第三方包。

从书籍仓库根目录分别运行：

```sh
python omp/examples/execution/run.py pass
python omp/examples/execution/run.py fail
python omp/examples/execution/run.py empty
```

## 先预测结果

三个子进程都会先打印 `PASS: preliminary check`，然后等待观察脚本通过 stdin 发出继续信号。此时 `initial_returncode` 为 `null`，表示仍在运行。随后子进程真正执行 `unittest`，观察脚本回收结果；没有用睡眠时长猜测是否已完成。

| 场景 | 子进程退出码 | 实际测试数 | 失败数 | `accepted` |
| --- | ---: | ---: | ---: | --- |
| `pass` | 0 | 3 | 0 | `true` |
| `fail` | 1 | 3 | 2 | `false` |
| `empty` | 0 | 0 | 0 | `false` |

`fail` 故意让 clamp 直接返回输入，越界两项失败；`empty` 使用空测试套件。数量取自真实的 `TestResult`，退出码取自真实子进程。`test_log` 保留该次运行的完整测试输出。

观察脚本 `run.py` 成功输出报告时自身退出 0，这只说明采集完成；**被观察任务的退出码在 JSON 的 `returncode` 字段**。本练习的验收要求是 3 个测试实际执行、零失败、零错误、零跳过，且子进程正常退出。不要只检查观察脚本的退出码或 `PASS` 字样。

## 带回 Omp

这是通用子进程实验，不模拟 Omp 的 job manager。Omp 中 `async` 返回 job id 只表示后台启动；使用同一会话的 `read proc://<id>` 检查，或等待完成回执。`wait` 也可能因消息而返回，仍需核对任务 ID 与最终状态。`omp ps` 管理的受监督服务与普通后台 job 要分开。

## 自动验证

```sh
python -m unittest discover -s tests -p test_omp_execution_example.py -v
```

该命令从仓库根目录执行，实际启动三种子进程并断言观察结果；由现有 `bookctl.py check --fast` 通用测试套件自动覆盖。
