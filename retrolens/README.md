# retrolens · 复盘透镜

> 别人帮你写复盘，我帮你查复盘。

把一个复盘（AAR）拆成一条条**断言**，再把每条断言钉到它引用的**证据**上：
文件是否存在、行号是否越界、提交是否真在 git 历史里、数字是否与实测一致。
核不上的标出来；只有形容词没有证据的，标成空话；同一件事说了两个数的，标成自相矛盾。

```
$ retrolens check . --aar docs/AAR.md --md report.md --fail-on-contradiction
project   : ...\retrolens (49 files)
claims    : 25 stated / 3 plan
evidence  : 100.0%（15/15 有锚点的断言核上了）  anchor: 60.0%  grade: A
overall   : 60.0%（支持+部分 / 陈述）  vapor: 0  conflicts: 0
```

## 它解决什么问题

复盘写作的成本已经被大模型压到接近零，**可信度**反而成了稀缺品。
一句"整体质量显著提升"，写的人省事，读的人无法验证，半年后自己也想不起来当初凭什么这么说。

retrolens 不做生成，只做核对：

| 它做 | 它不做 |
|---|---|
| 把断言和证据对上，给出可复算的判定 | 不替你写复盘 |
| 指出哪些话没有落点 | 不评判这件事值不值得做 |
| 发现同一事实被写成两个数 | 不猜哪个数才是对的 |

## 安装

零第三方依赖，Python 3.8+：

```bash
git clone <repo> && cd retrolens
python -m retrolens.cli --version        # 1.1.0，直接用，不必安装
# 或者
pip install -e .
retrolens --version
```

## 用法

```bash
# 1. 看项目里有哪些可核的事实
python -m retrolens.cli facts .

# 2. 把复盘拆成断言（只看不判）
python -m retrolens.cli claims AAR.md

# 3. 逐条核对并出报告
python -m retrolens.cli check . --aar AAR.md \
    --md report.md --html report.html --json report.json \
    --fail-under 75 --fail-on-contradiction --fail-on-conflict

# 4. 两版复盘对比（这一版比上一版好在哪）
python -m retrolens.cli diff old.json new.json

# 5. AAR 模板合规（缺章节 / 缺动力分）
python -m retrolens.cli profile AAR.md --template c9
```

常用参数：

| 参数 | 作用 |
|---|---|
| `--root DIR` | 补充证据根，可重复：复盘引用了别的目录时用 |
| `--test-log FILE` | 指定测试日志（默认自动找 `artifacts/test.log` 等） |
| `--extra FILE` | 补一份实测事实 JSON（如覆盖率） |
| `--fail-under N` | 证据命中率低于 N 时退出码 1 |
| `--fail-on-contradiction` | 有矛盾断言时退出码 1 |
| `--fail-on-conflict` | 同一事实两个数时退出码 1 |

退出码：`0` 通过 / `1` 门禁失败 / `2` 输入错误。可直接挂 CI 或 pre-commit。

## 两个指标怎么读

| 指标 | 算法 | 回答什么问题 |
|---|---|---|
| 证据命中率 | 支持+部分 / 有锚点的断言 | 你说得出处的话，是不是真的？ |
| 锚点率 | 有锚点 / 陈述断言 | 你有多少话给了可核的落点？ |

另有第三个数：**自相矛盾**——同一件事被说了两个数，单条都核得上，放在一起才露馅。
这是机器擅长、人几乎不会发现的错。

真实语料（6 份历史复盘）的证据命中率 20%–79%，锚点率 4%–44%（数字随每版规则变化，见 `docs/regression-W5.md`）。
不好看，但那是真实分布：复盘本来就以叙述为主。工具的价值是把这件事显示出来，而不是给一个好看的分。
判定细则见 [docs/rules.md](docs/rules.md)。

## 自证

这个项目的复盘用自己检查（`docs/AAR.md` → `docs/dogfood-report.md`）：

| 项 | 值 |
|---|---|
| 断言 | 25 条陈述 / 3 条计划 |
| 证据命中率 | 100%（15/15） |
| 锚点率 | 60% |
| 自相矛盾 | 0 |
| 单元测试 | 104 个 |

## 里程碑与提交

| 里程碑 | 提交 | 时间 | 内容 |
|---|---|---|---|
| W1 | `bdec736` | 2026-11-29 21:43 | 文件清单 + 断言切分（29 测试） |
| W2 | `d4c14a4` | 2026-11-29 21:44 | 证据核验 + 七档判定 + 门禁（49） |
| W3 | `3cd47f6` | 2026-11-29 21:46 | git 历史与测试日志成事实源（60） |
| W4 | `46970b0` | 2026-11-29 21:47 | 指标 + 单文件 HTML + 等级（69） |
| W5 | `f11eea8` | 2026-11-29 21:52 | 6 份真实语料回归，误判 4→0（77） |
| W6 | `3d26956` | 2026-11-29 21:53 | 自相矛盾检测（85） |
| W7 | `7934ab6` | 2026-11-29 21:57 | diff / profile / CI（94） |
| W8 | `f155aa1` | 2026-11-29 21:57 | 1.0 发布 + 自证（95） |
| 1.1.0 | 见 `CHANGELOG.md` | 2026-11-30 | 审计后优化：表格断言解析（104） |

> **如实说明**：八个里程碑在上述集中窗口内依次完成，不是八个自然周。时间列就是真实提交时间，
> 放在这里是为了让"节奏"这件事可被直接核对，而不是靠叙述。为什么这样组织、代价是什么，写在 `AAR.md` 第一段。

## 目录

```
retrolens/          核心包
  inventory.py        文件清单（路径/行数/体积）
  claims.py           断言切分（列表/段落/表格行）与锚点抽取
  facts.py            事实：文件 / git / 测试日志 / 外部 JSON
  evidence.py         五类证据的核验
  verify.py           七档判定
  metrics.py          指标与等级
  contradiction.py    自相矛盾与重复断言
  diff.py             两版复盘对比
  profile.py          AAR 模板合规
  render_md.py        Markdown 报告
  render_html.py      单文件 HTML 报告
  cli.py              命令行
tests/              104 个单元测试
tools/              真实语料回归（regress.py + corpora.json）
docs/               规则、设计取舍、回归记录、自证报告、用户测试协议
examples/           演示项目与演示复盘（故意写坏的）
```

## 已知限制

1. 表格只读数据行：表头与分隔行跳过；合并单元格、多值列会被「；」拼成一句，读起来略生硬
2. 外部仓库的文件需要 `--root` 指定，否则判"项目中不存在"
3. 只判断"能不能核上"，不判断"这件事有没有价值"
4. 中文以外的量词规则未做专门适配
5. 用户测试协议已就绪但尚未执行（`docs/user-test.md`），没有真实反馈数据

## 许可

MIT，见 [LICENSE](LICENSE)。
