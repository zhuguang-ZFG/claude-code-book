# 同一条 git status，为什么有时还要问你？

卷一 04A 对应书稿 §4.1。跟着一张命令单核对参数、规则、工作目录和审批，再从执行回条判断命令是否跑过。

解压练习包，用 Python 3.10 或更新版本运行。四个案例都在内存中模拟，程序只返回固定的示例回条。

```bash
python exercise.py --case D
python exercise.py --case D --answer yes
python exercise.py --case D --answer no
python exercise.py --case D --answer yes --changed-repository
python exercise.py --test
```

先做第 7 幕的暂停题，再试案例 D 的三种变化。

[四个案例的答案](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [依据和设定](source-notes.md)
