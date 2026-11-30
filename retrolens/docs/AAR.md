# retrolens 项目复盘（自证版）

> 这份复盘用 retrolens 自己检查，报告见 `docs/dogfood-report.md`。

## 做了什么

- 交付了 `retrolens/cli.py`，提供 scan / facts / claims / check / diff / profile 六个子命令。
- 判定逻辑集中在 `retrolens/verify.py`，共七档，其中两档专门表达"我核不了"。
- 数字绑定规则在 `retrolens/facts.py`，靠量词优先 + 邻近名词 + 子集守卫 + 全局量词四道闸。
- 断言切分在 `retrolens/claims.py`，支持目录锚点、手工折行合并、去 Markdown 强调、表格数据行。
- 回归脚本 `tools/regress.py` 与语料清单 `tools/corpora.json`，跑 6 份真实历史复盘。
- 单元测试 104 个全部通过，日志在 `artifacts/test.log`。
- 提交历史按 W1–W8 八个里程碑推进，每个里程碑一次提交，可用 `git log --oneline` 复核。
- W5 的回归记录在 `docs/regression-W5.md`，删掉了 4 条会冤枉人的判定。
- 规则文档 `docs/rules.md` 把每条判定条件写成可手算的清单。
- 设计取舍记录在 `docs/design.md`，含 4 个被明确放弃的方案。
- 单文件 HTML 报告在 `retrolens/render_html.py`，零外链、零 JS。
- CI 覆盖 3 个操作系统 × 3 个 Python 版本，配置在 `.github/workflows/ci.yml`。
- 演示语料 `examples/demo_project` 故意写坏，用来验证"坏复盘长什么样"。
- 预提交脚本 `tools/pre-commit.sh` 先跑单测再自审。
- 版本 1.0.0，变更记录在 `CHANGELOG.md`，许可证见 `LICENSE`。

## 哪些有效

- **先做"能不能核"再做"核得准"**：W1–W2 只做锚点核验，把判定跑通，W5 才敢拿真实语料来打。
- **真实语料回归**：6 份历史复盘一次性暴露了 4 处误判矛盾，这是 fixture 永远测不出来的。
- **把误判当一级 bug**：每次误判都写进 `docs/regression-W5.md`，并且改的是规则不是数据。
- **自己检查自己**：`docs/AAR.md` 就是 dogfood 的输入，改完规则立刻能看到自己的分数变化。

## 哪些无效

- 首版主指标"断言覆盖率"是错的：真实语料只有 0%–6%，等于惩罚把话说完整的人。
- 首版用关键词优先级绑数字，把"提交 2 次，代码 35 行"里的 35 判成提交数。
- 首版没有折行合并，C4C 的复盘被切成 4 条残句。
- 上一版读不到表格，C4C 的锚点率是 0%；W9 补上表格解析后升到 10.6%，但合并单元格会被拼成一句。

## 动力检查

- 本周动力 8 分。
- 变化原因：W5 的误判让工具第一次显得"值得被人用"，之前只是在满足自己。
- 需要调整：把"误判"当成产品指标盯住，而不是当成 bug 列表。

## 下周计划

- 表格里的多值列（如「A / B / C」）拆成独立锚点，而不是拼成一句。
- 给 `--root` 加自动推断：从断言里的相对路径反推证据根。
- 用 `docs/user-test.md` 的 5 分钟测试收一轮真人反馈。
