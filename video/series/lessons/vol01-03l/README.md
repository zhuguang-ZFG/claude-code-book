# 一个工具出了错，旁边那一个要停吗？

卷一 03L 从上集的 42 号错误回条接着讲。用相同的配置和工单比较三种情况。上传缺一份文件时，网关仍可读取自己的文件。计划要用上传读到的次数，就得等它有结果。两次读取共用配置盘时，盘故障会影响仍在读取的任务。

## 自己收一次回条

先猜案例 D。网关在第一格交出结果，配置盘在第二格才出故障。三张工单最后各是什么状态？

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --test
```

解压后在同一目录运行，需要 Python 3.10 或更新版本。练习在系统临时目录里读两份配置，用逻辑格模拟共享磁盘故障和停止回执。每条终端记录带调用编号和发生的时间格。

[案例答案](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [依据和设定](source-notes.md)
