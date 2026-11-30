# 运行状态练习：类型正确，金额仍然错误

对应 Omp 第 11 章。只需 Python 3.12+，使用标准库；无需模型、联网、语言服务器或 DAP 适配器。

`pricing.py` 的参数和返回值都是 `int`，类型检查找不到问题；`check_pricing.py` 却会失败。练习用标准库 `bdb` 在标记行停下，读取变量后继续运行，全程不修改源码。

## 先看失败

从本目录运行：

```sh
python -m unittest check_pricing
```

预期 `FAILED (failures=1)`：期望 `1300`，实际 `800`。断言只说明结果不对，没有说明哪一步状态出错。

## 再看现场

从书籍仓库根目录运行：

```sh
python omp/examples/debug-state/trace.py hit
python omp/examples/debug-state/trace.py miss
```

| 场景 | 断点标记 | 命中次数 | 关键变量 | 程序结果 |
| --- | --- | ---: | --- | ---: |
| `hit` | `before-total` | 1 | `subtotal = 1800`，`discount = 1000` | 800 |
| `miss` | `empty-order` | 0 | 无 | 800 |

`hit` 停在计算总价之前：小计正确，折扣却是 1000。两行商品各扣了一次 500 分，原因因此落到循环里的 `discount += coupon_cents`。`miss` 把断点放在空订单分支，本例订单非空，程序直接跑完，没有任何停点。两种情况下 `source_unchanged` 都应为 `true`。

练习到此为止。修复方式不止一种，修完仍以 `check_pricing.py` 通过为准。

## 可选：确认检查器真的读到了文件

如果本机装有 Pyright，可在本目录运行 `pyright pricing.py`。输出应包含 `0 errors`。只看这一行还不够：用 `pyright --verbose pricing.py` 确认出现 `Found 1 source file`。在 Pyright 1.1.411 上实测，把同一文件放进以点号开头的目录（例如 `.scratch/`）后，默认排除规则 `**/.*` 会生效，输出 `No source files found.`，结尾仍是 `0 errors`。

## 带回 Omp

这是 Python 调试器实验，不模拟 Omp 的 `debug` 工具。对应关系只用于建立判断习惯：

- `set_breakpoint` 返回断点清单，只说明断点已登记，不说明会命中；
- `continue` 的结果要看 `details.state` 与 `details.timedOut`，区分停在断点、程序结束和超时；
- 停住后再取 `stack_trace`、`scopes`、`variables`；
- `lsp` 诊断返回 `OK`，只说明服务器没有报告问题，业务结果仍靠测试。

真实 DAP 会话需要本机装有对应适配器（Python 为 `debugpy`），未实测的组合请标「未验证」。

## 自动验证

```sh
python -m unittest discover -s tests -p test_omp_debug_state_example.py -v
```

该命令从仓库根目录执行，实际运行两种场景并核对命中次数、变量与源码哈希；由现有 `bookctl.py check --fast` 通用测试套件自动覆盖。
