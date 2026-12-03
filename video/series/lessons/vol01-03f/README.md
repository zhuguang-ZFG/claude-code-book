# 03F：文件的读取、局部修改与整体写入

承接 03E 的命令回执，本集用配置文件讲清 FileReadTool、FileEditTool、FileWriteTool 各自负责什么，以及修改前后要核对什么。

解压练习包后，在本地目录运行：

```bash
python exercise.py --case A
python exercise.py --json
python exercise.py --test
```

练习只使用 Python 标准库和临时目录，不联网、不执行外部命令，也不访问练习目录之外的文件。A 演示唯一匹配；B 演示重复匹配；C 演示读取之后内容发生变化；D 演示新建或整份写入。程序是教学模型，不代表产品的完整工具、权限或缓存实现。

[讲稿](script.md) · [分镜](storyboard.json) · [答案](answers.md) · [来源与边界](source-notes.md)
