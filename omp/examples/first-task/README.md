# 第一次改代码：clamp 练习

只需 Python 3.12+，不安装第三方依赖。手动完成时不需要模型账号；让 omp 动手时需要先完成第 5 章接入。

从书籍仓库根目录复制到一个尚不存在的练习目录：

```bash
python -c "import shutil; shutil.copytree('omp/examples/first-task', 'omp-first-task-lab')"
cd omp-first-task-lab
python -m unittest discover -s tests -v
```

首次应显示 `Ran 5 tests` 和 `NotImplementedError`，退出码非 0。这表示验收用例已收集到，函数还没有实现；`Ran 0 tests` 不是成功。

需求：只修改 `src/mathutil.py` 中的函数体，将有限数字 `x` 限制在闭区间 `[lo, hi]`，本练习保证 `lo <= hi`。例如 `clamp(-2, 0, 10)` 为 `0`，`clamp(12, 0, 10)` 为 `10`，区间内的 `4.5` 保持不变；上下界相同也要成立。反向区间、NaN 和非数字不在本练习范围内。

可以自己写，也可以在这个副本中启动 omp，要求它先运行基线、解释失败，再只修改函数体并运行同一条测试命令。原始测试不应被删掉、跳过或改成无条件通过。

结束时自行运行测试，确认仍是 5 个测试且全部通过。比较原文件与修改后文件，保存自己的副本与测试记录。不要把练习副本复制回原模板；想重做时另取一个新的目录名。完整流程见 [Omp 第 6 章](../../ch06.md)。
