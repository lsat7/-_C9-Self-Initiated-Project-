# C9 W3 产出 · 把 git 历史与测试日志接成事实源

> 姓名 lsa ｜ 提交 `3cd47f6` ｜ 单元测试 60 个 ｜ 9 个文件 / +598 −233

## 本轮做出了什么

- `retrolens/git_evidence.py`：只读 `git log --no-merges --pretty=format:...`，提供提交数、首末日期、作者、按前缀查提交
- `retrolens/facts.py`（扩展）：解析 unittest / pytest / 覆盖率输出，得到 `tests.passed` / `tests.count` / `coverage.percent`
- `retrolens/facts.py`：`--extra facts.json` 接收工具推不出来的实测值（如覆盖率）
- `retrolens/cli.py`：`facts` 子命令；`check` 自动发现 `artifacts/test.log`
- 降级策略：没有 `.git` 或没有 git 可执行文件时，整层返回"不可用"，提交类断言判**待核**，不判错

## 关键实现：事实必须可复算

| 事实 | 来源 | 复算命令 |
|---|---|---|
| `files.count` | 目录扫描 | `retrolens scan .` |
| `loc.total` | 逐文件行数 | 同上 |
| `git.commits` | `git log --no-merges` | `git rev-list --count --no-merges HEAD` |
| `tests.passed` | 测试日志尾部 | `tail -3 artifacts/test.log` |
| `coverage.percent` | 日志里的 TOTAL 行，或 `--extra` | 同左 |

**为什么只读 `git log`**：不引入 libgit2、不解析 `.git` 二进制、不发网络请求。一条命令能拿到的东西，不值得为它加依赖。

## 踩到的坑（当时只是打补丁，账在 W5 才算）

复盘中有一句"共提交 2 次，代码 35 行"。当时的关键词匹配把 35 也绑到了 `git.commits`，判出一条"矛盾：声称 35 / 实测 2"。

临时修法是给数字加"邻域窗口"，让口径词必须在附近。**这治了症，没治根**——真正的解法（量词优先 + 子集守卫）要等到 W5 拿真实语料打出来。

## 真实输出

```
$ python -m retrolens.cli facts examples/demo_project
git       : 2 commits (2026-11-02 -> 2026-11-03)
files.count        5
git.commits        2
loc.total          107
tests.passed       7
tests.source       artifacts/test.log
```

## 复算

```bash
git checkout 3cd47f6
python -m unittest discover -s tests -t .     # 60 passed
python -m retrolens.cli facts examples/demo_project
```
