# 模型还没说完，工具什么时候能开工？

卷一 03J 接着 03I 的网关配置往下读。屏幕只写出 `config/gate` 时，读哪份文件还没定。等指定调用收全、检查通过、拿到许可并有可用空位，再启动它。接着比较五个独立读取的第一张回条和整批回条何时到手。

解压练习包，在当前目录用 Python 3.10 或更新版本运行。只用标准库，所有时刻由逻辑时钟给出，每格相当于 0.1 秒。

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --predict
python exercise.py --seats 2 --first-ticks 30
python exercise.py --test
```

案例 A 的 `events` 逐步记录参数接收、块结束、校验、授权和启动。B、C 的 `spans` 给出每份工单的 `ready`、`start`、`finish`、`delivered`。先写下片尾题的答案，再用 `--predict` 看案例 D。改动空位或第一份工单的耗时时，程序会同时算出两种策略的结果。

[答案与时间轴](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [来源](source-notes.md)
