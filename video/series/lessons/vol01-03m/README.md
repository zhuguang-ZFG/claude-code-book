# 收到停止请求后，怎么确认工具退出？

卷一 03M 接着 03L 的 17 号网关工单。练习在一条时间轴上记下停止请求、进程退出和清理结果，再读取正式配置，确认已经发生的修改。

## 自己填一次交接单

先猜案例 D 的答案。第 3 格只收到外层退出回条，第 4 格检查进程才退出，第 5 格清理失败。分别记录已退出的进程、临时文件状态，以及正式配置的当前值。接下来从哪一步接手？

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --test
```

解压后在同一目录运行，需要 Python 3.10 或更新版本。练习重放模拟的进程记录，并在系统临时目录写入、移除和重新读取示例文件。

[案例答案](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [依据和设定](source-notes.md)
