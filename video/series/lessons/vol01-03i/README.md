# 好几个工具调用，哪些能一起跑？

卷一 03I 从 03H 的网关回条接着讲。网关和上传服务各有一份配置，初始重试次数都是三。这次我们把网关改成五，然后重新读它。看完可以沿请求顺序分批，画出每项调用什么时候开始、什么时候读到数值。

## 先画一条时间轴

在纸上写下「读网关、读上传、改网关、复查网关」。给允许并发的读取画圈，把这次修改单独隔开。桌上有两个空位时，哪张纸条最先交回结果？只留一个空位，分批和结束时刻各有什么变化？

## 在本机核对

解压练习包，在同一目录用 Python 3.10 或更新版本运行。每次运行都会新建临时配置，用整数格记录开始、读写与完成的顺序。

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D
python exercise.py --predict
python exercise.py --test
```

在 `batches` 里看分组，在 `spans` 里对每张纸条的起点、终点和读数，在 `events` 里看实际完成顺序。片尾的三张纸条对应 `--predict`。[答案与时间轴](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [来源](source-notes.md)
