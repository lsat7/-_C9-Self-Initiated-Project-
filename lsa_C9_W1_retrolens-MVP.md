# C9 W1 产出 · retrolens MVP（能跑的最小闭环）

> 姓名 lsa ｜ 提交 `bdec736` ｜ 单元测试 29 个 ｜ 18 个文件 / 934 行新增

## 本轮做出了什么

- `retrolens/inventory.py`：目录扫描，输出每个文件的路径、体积、行数、扩展名分布；跳过 `.git`/`node_modules`/`__pycache__`
- `retrolens/claims.py`：把 Markdown 复盘切成一条条**断言**，并抽出五类锚点（路径 / 行号 / 数字 / 提交哈希 / URL）
- `retrolens/util.py`：路径归一（反斜杠、反引号、引号）、编码容错（utf-8-sig → utf-8 → gb18030）、行数计算
- `retrolens/cli.py`：`scan` 与 `claims` 两个子命令，支持 `--json` 落盘
- `examples/demo_project` + `examples/demo_AAR.md`：一份故意写坏的演示语料（含一个错数字、一句空话、一条判不了的外链）

## 关键实现

**断言 = 可被核对的最小单位。** 只认三种：列表项（`-`/`*`/`1.`）、以句号结尾的段落行、以及它们的续行。标题、表格、代码块一律跳过——代码块里的 `- xxx` 不是作者的主张。

**锚点抽取的四个坑（都在测试里）：**

| 坑 | 现象 | 修法 |
|---|---|---|
| 中文断言太短 | `min_len=6` 把"真断言 1"过滤掉 | 降到 4，按字符算 |
| 版本号被当路径 | `v1.0.0` 抽出路径 | 扩展名必须以字母开头 |
| Windows 路径不识别 | `src\calc.py` 抽不出 | 分隔符用 `[\\/]` |
| 行号后缀漏解析 | `a.md:12-20` 只拿到 12 | 单独匹配 `:N-M` 与 `#L N-L M` |

## 真实输出

```
$ python -m retrolens.cli scan examples/demo_project
files     : 5
bytes     : 2174
lines     : 107
by ext    : md=2, py=2, log=1

$ python -m retrolens.cli claims examples/demo_AAR.md
claims=11  with_anchor=8
```

## 复算

```bash
git checkout bdec736
python -m unittest discover -s tests -t .     # 29 passed
python -m retrolens.cli scan examples/demo_project
```

## 没做的

判定、证据核验、报告全部在 W2——本轮的产出只证明"拆得开"，不证明"判得准"。
