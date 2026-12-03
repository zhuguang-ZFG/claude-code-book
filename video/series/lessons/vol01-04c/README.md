# 卷一 04C · 权限规则没命中，接下来查什么？

沿用 04B 的 `git status`。先固定命令、规则和运行模式，只换工作目录。再固定归档目录，对照默认模式和不询问模式。片尾根据退出码填写执行回条。

把练习包解压到任意目录，用 Python 3 运行。`preview/` 和 `archive/` 是教学案例里的目录标签。所有结果都由本地固定数据模拟。

```powershell
python -X utf8 exercise.py --case A
python -X utf8 exercise.py --case A --advance
python -X utf8 exercise.py --case B
python -X utf8 exercise.py --case C
python -X utf8 exercise.py --case D --advance
python -X utf8 exercise.py --test
```

第 6 幕可暂停填表。预览目录的规则未命中、上下文已允许、执行回条尚未返回。写下当前执行状态，然后用 `--case D --advance` 查看回条并定位错误。做完再看 [答案](answers.md)。课程参考和模拟约定见 [来源说明](source-notes.md)。
