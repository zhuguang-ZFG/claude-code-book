# 权限规则怎么判

卷一 04B 对应书稿 §4.1.2 和 §4.4.1 的精确命令规则。四个案例沿用同一条 `git status`。先挑出管这条命令的规则，再判断有几条同时命中。

在第 6 幕暂停，填好规则结果和执行回条。解压练习包，用 Python 3.10 或更新版本重跑案例 D。再比较案例 A 在规则阶段和模拟工具返回后的两份记录。

```bash
python -X utf8 exercise.py --case D
python -X utf8 exercise.py --case A
python -X utf8 exercise.py --case A --advance
python -X utf8 exercise.py --json
python -X utf8 exercise.py --test
```

[四个案例的答案](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [依据和设定](source-notes.md)
