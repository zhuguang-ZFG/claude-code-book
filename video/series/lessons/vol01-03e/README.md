# 03E：命令执行工具

承接 03D 的工具筛选与权限。本集练习从工作目录、退出状态和两路输出判断命令做了什么。尝试复现同一条命令返回五本与三本的区别。

```text
python exercise.py --case A
python exercise.py --json
python exercise.py --test
```

解压后在练习目录运行。只用 Python 3.12+ 标准库；每次创建临时账本，用固定参数运行随包提供的 `ledger.py`，不接受任意命令。`argv_display` 简写可执行文件和程序路径；实际调用使用当前解释器、绝对脚本路径和隔离模式。C 的退出码由本课子程序约定，D 的空退出码表示记录的是超时状态。

| 案例 | 起点 | 结束方式 | 线索 |
| --- | --- | --- | --- |
| A | `current` | 退出码 `0` | 五本；诊断流有一条提示 |
| B | `archive` | 退出码 `0` | 三本属于归档；先查目录 |
| C | `empty` | 退出码 `2` | 有读取进度；诊断流报账本缺失 |
| D | `current` | 超时 | 仅有读取进度；未拿到最终数量 |

[讲稿](script.md) · [分镜](storyboard.json) · [来源与实验边界](source-notes.md)
