# 读找练习：公开入口在哪里

对应 Omp 第 8 章。需要 Node.js 22 或更高版本，无第三方依赖，不需要 `npm install`、模型账号或联网。

在本目录运行：

```sh
node --test check-api.mjs
```

应看到 **3 个测试通过**。测试使用包的 `name` 自引用，实际经过 Node.js 的包解析；从仓库根目录也可运行 `node --test omp/examples/read-find/check-api.mjs`。

## 先找，再验

1. 只看文件名时，猜一猜 `index.js` 是否是公开入口。
2. 读 `package.json` 的 `exports["."]`，找到实际入口。
3. 跟随入口的 `export`，找到 `clamp` 的定义，写出三个文件的路径与证据行。
4. 运行测试，核对公开名字、函数行为与未导出子路径的错误。

答案是 `package.json → src/api.js → src/mathutil.js`。根目录的 `index.js` 是教学用干扰项，它只导出 `legacyOnly`；注释中的 `clamp(` 也不是调用。`exports` 限制的是通过包名访问的路径，不会阻止直接读取本地源文件。

可选：复制整个练习目录，在副本里把 `exports["."]` 改为 `./index.js`，重跑测试。第一项必须失败；还原后应恢复 3 项通过。不要修改断言来迎合错误入口。

## Omp 读找路径

以下命令均从仓库根目录运行，要求本机已安装 Omp：

```sh
omp read omp/examples/read-find/package.json:1-8
omp read omp/examples/read-find/src/api.js
omp read omp/examples/read-find/src/mathutil.js:1-3
omp grep "clamp" omp/examples/read-find/src
omp grep "clamp" omp/examples/read-find/src -c
omp grep "clamp" omp/examples/read-find/src -f
```

先预测再运行：`grep` 的默认形态给内容位置，`-c` 给计数，`-f` 给文件名；在这个固定的 `src/` 中，`clamp` 出现在两个文件、各一行。完整显示格式与 hashline 标记以本次输出为准。把范围改到整个练习目录后，注释、说明和测试也会命中。

这是本书自建的入口追踪练习，不模拟 Omp 的工具实现。Node.js 手动验收和 Omp 工具预览是两条路径，前者通过不能证明某个模型会正确调用工具。
