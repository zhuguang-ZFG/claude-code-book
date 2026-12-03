# 两张回条先后颠倒，怎么认出各是谁的？

卷一 03K 承接 03J 的交付顺序题。网关与上传服务都调用同一个读取工具，各有一个调用编号。你会看到进度交错、结果倒序，以及只有一份文件报错时的记录。片尾用三张纸条练习处理陌生号码与重复结果。

## 自己收一次件

把纸分两栏，左边登记网关十七号，右边登记上传四十二号。写着“三”的回条先回来。先写下你打算填哪栏，再运行案例 A 看纸角的编号。

```bash
python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --predict
python exercise.py --first gateway --order request
python exercise.py --test
```

解压后在同一目录运行，需要 Python 3.10 或更新版本。程序在临时目录内建立配置文件。用 `finished` 看完成顺序，用 `delivered` 看交付顺序，`message` 是收齐后可递交的用户消息。案例 D 的 `pending` 会告诉你还有谁没回来。

[案例答案](answers.md) · [讲稿](script.md) · [分镜](storyboard.json) · [依据与设定](source-notes.md)
