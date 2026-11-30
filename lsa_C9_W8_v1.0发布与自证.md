# C9 W8 产出 · 1.0 发布与自证

> 姓名 lsa ｜ 提交 `f155aa1` ｜ tag `v1.0.0` ｜ 单元测试 95 个 ｜ 17 个文件 / +1635 −292

> 注：本页记录 v1.0（提交 `f155aa1`，95 个测试）。审计后优化使测试增至 104、版本到 v1.1.0，见 `retrolens/CHANGELOG.md`。

## 本轮做出了什么

- README 重写：问题 / 安装 / 五个命令 / 两个指标 / 自证结果 / 限制
- `docs/design.md`：9 条设计取舍 + 4 个被明确放弃的方案
- `docs/AAR.md` + `docs/dogfood-report.{md,html,json}`：用自己检查自己的复盘
- `LICENSE`（MIT）、`CHANGELOG.md`、版本 1.0.0
- **新增"例证"判定**：被当作反例引用的句子不计分
- **修 bug**：扫描时误跳过 `.github` 目录

## 自证结果

```
$ python -m retrolens.cli check . --aar docs/AAR.md
claims    : 25 stated / 3 plan
evidence  : 100.0%（15/15 有锚点的断言核上了）  anchor: 60.0%  grade: A
verdicts  : SUPPORTED=10  PARTIAL=5  UNVERIFIABLE=10  PLAN=3  EXAMPLE=1
```

## 自证打出的两个问题

**1. 它把我写的"反例"当成了我的主张。**
我的复盘里有一句："首版用关键词优先级绑数字，把『提交 2 次，代码 35 行』里的 35 判成提交数。"
这是**引文**，不是我的断言。工具却把里面的"35"绑到 git 提交数上，判了一条矛盾。
修法：新增"例证"档，命中 `反例/示例/举例/误判成/判成` 等标记的句子不计入分母。判定标签叫"例证"，报告里单独计数。

**2. `.github` 目录被跳过了。**
扫描器的过滤条件写的是 `not d.startswith(".git")`——为了跳过 `.git` 本体，顺手杀掉了所有以 `.git` 开头的正常目录，包括 `.github`。
于是 CI 配置被判"项目中不存在"。修法：只跳过 `.git` / `.hg` / `.svn` 精确名，并补了一个测试 `test_github_dir_is_scanned`。

## 复算

```bash
git checkout v1.0.0
python -m unittest discover -s tests -t .     # 95 passed
python -m retrolens.cli check . --aar docs/AAR.md --html report.html
```

## 1.0 的边界

表格里的断言仍读不到；外部仓库的路径需要 `--root`；中文以外的量词规则未适配。三条都写进 README 的"已知限制"，没有藏。
