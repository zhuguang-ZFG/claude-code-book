# 卷一·03G：文件这么多，先找哪一个？

本集承接 03F 的文件读写核对，讲清 GlobTool 按路径和文件名找候选、GrepTool 按文件内容找匹配。讲解用配置搜索贯穿全程，并区分“没有候选文件”和“候选文件里没有内容命中”。

解压练习包后运行：

```bash
python exercise.py --case A
python exercise.py --json
python exercise.py --test
```

练习只在临时目录中创建示例文件，不联网、不执行外部命令，也不读取项目目录。程序是标准库教学模型，不复刻产品搜索实现。

[讲稿](script.md) · [分镜](storyboard.json) · [答案](answers.md) · [来源与边界](source-notes.md)
