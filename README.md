# retrolens · 复盘透镜 — C9 自驱项目

> 别人帮你写复盘，我帮你查复盘。

**把一份 AAR 拆成一条条「断言」，再把每条断言钉到它引用的证据上**：文件是否存在、行号是否越界、commit 是否真在 git 历史里、数字是否与实测一致。核不上的标出来；只有形容词没有证据的标成空话；同一件事说了两个数的标成自相矛盾。

| 项 | 内容 |
|---|---|
| 挑战 | C9 Self-Initiated Project（自驱项目） |
| 提交者 | lsa（学号 2024140060423） |
| 交付形态 | 零第三方依赖的 Python CLI（3.8+），7 个子命令 |
| 版本 | v1.1.0（8 个里程碑 + 1 次审计后优化） |
| 质量 | 104 个单元测试通过（本地实测）；仓库内置 3 OS × 3 Python 的 CI 工作流（尚未在 GitHub Actions 上实跑） |
| 验收 | 6 份真实历史复盘回归，误判矛盾 4 → 0；自检证据命中率 100%，等级 A |

---

## 一、为什么做这个

复盘写作的成本已经被大模型压到接近零，**可信度**反而成了稀缺品。
「整体质量显著提升」「测试全部通过」「效率提高 30%」——写的人省事，读的人无法验证，半年后自己也想不起当初凭什么这么写。

这个问题不是别人派的，是我在自己的 C2 / C3 / C4 系列复盘里反复撞上的：复盘里写满「已完成」，翻回仓库却常常找不到对应的文件、代码行、commit 或实测数字。于是决定做一个**只做核对、不做生成**的工具。

| retrolens 做 | retrolens 不做 |
|---|---|
| 把断言与证据对上，给出可复算的判定 | 不替你写复盘 |
| 指出哪些话没有落点 | 不评判这件事值不值得做 |
| 发现同一事实被写成两个数 | 不猜哪个数才是对的 |

## 二、快速开始

零第三方依赖，Python 3.8+：

```bash
git clone https://github.com/lsat7/-_C9-Self-Initiated-Project-.git
cd -_C9-Self-Initiated-Project-/retrolens

python -m retrolens.cli --version     # 1.1.0，免安装即可用
# 或者
pip install -e .
retrolens --version
```

跑一遍自己的复盘：

```bash
# 1. 看项目里有哪些可核的事实
python -m retrolens.cli facts .

# 2. 把复盘拆成断言（只看不判）
python -m retrolens.cli claims docs/AAR.md

# 3. 逐条核对并出报告（md / html / json 三种）
python -m retrolens.cli check . --aar docs/AAR.md \
    --md report.md --html report.html --json report.json \
    --fail-under 75 --fail-on-contradiction --fail-on-conflict

# 4. 两版复盘对比（这一版比上一版好在哪）
python -m retrolens.cli diff old.json new.json

# 5. AAR 模板合规（缺章节 / 缺动力分）
python -m retrolens.cli profile docs/AAR.md --template c9
```

常用参数：`--root DIR`（补充证据根，可重复）、`--test-log FILE`（默认自动找 `artifacts/test.log`）、`--extra FILE`（补实测事实 JSON，如覆盖率）、`--fail-under N`、`--fail-on-contradiction`、`--fail-on-conflict`。

退出码：`0` 通过 / `1` 门禁失败 / `2` 输入错误 —— 可直接挂 CI 或 pre-commit（见 `retrolens/.github/workflows/ci.yml`、`retrolens/tools/pre-commit.sh`）。

## 三、两个指标怎么读

| 指标 | 算法 | 回答什么问题 |
|---|---|---|
| 证据命中率 | (支持 + 部分) / 有锚点的断言 | 你说得出处的话，是不是真的？ |
| 锚点率 | 有锚点 / 陈述断言 | 你有多少话给了可核的落点？ |

第三个数字是**自相矛盾**：同一件事被说了两个数，单条都核得上，放在一起才露馅——这是机器擅长、人几乎不会发现的错。

真实语料（6 份在本工具之前就写好的历史复盘）证据命中率 20%–79%、锚点率 4%–44%（见 `retrolens/docs/regression-W5.md`）。数字不好看，但那是真实分布：复盘本来就以叙述为主。工具的价值是把这件事显示出来，而不是给一个好看的分。判定细则见 [`retrolens/docs/rules.md`](retrolens/docs/rules.md)。

## 四、自证：用自己的工具检查自己的复盘

`retrolens/docs/AAR.md` → [`retrolens/docs/dogfood-report.md`](retrolens/docs/dogfood-report.md)，在线版 `site/dogfood.html`：

| 项 | 值 |
|---|---|
| 断言 | 25 条陈述 / 3 条计划 |
| 证据命中率 | 100%（15/15 有锚点的断言核上） |
| 锚点率 | 60% |
| 自相矛盾 | 0 |
| 单元测试 | 104 个 |

## 五、仓库结构

```
README.md                 本索引页（挑战交付物入口）
AAR.md                    C9 项目汇总 AAR（过程复盘，11840 字节）
lsa_C9_*.md               29 份交付物：提案 / 周度 AAR / 周度 AI 日志 / 里程碑文档 / 使用说明
00_全部交付物_全文.md      上述文档的完整合订本，便于单文件阅读
retrolens/                可运行的产品代码仓库
  retrolens/                核心包（清单 / 断言 / 事实 / 证据 / 判定 / 指标 / 矛盾 / diff / 模板 / 渲染 / CLI）
  tests/                    104 个单元测试
  tools/                    真实语料回归（regress.py + corpora.json）与 pre-commit 钩子
  docs/                     规则、设计取舍、回归记录、自证报告、用户测试协议
  examples/                 演示项目与故意写坏的演示复盘
site/                     公开项目页：index.html（项目介绍）/ mvp.html（MVP 演示）/ dogfood.html（自证报告）
```

## 六、挑战交付物对应表

| 挑战要求 | 对应文件 | 说明 |
|---|---|---|
| Proposal（提案） | `lsa_C9_proposal.md`（13507 B） | 选题、问题证据、方案、验收指标、非目标 |
| AAR_W（周度复盘） | `lsa_C9_AAR_W1.md` … `lsa_C9_AAR_W8.md` | 八个里程碑各一份，含卡点、决策与改进 |
| 汇总 AAR | `AAR.md`（11840 B） | 过程复盘：怎么想、错在哪、改了什么 |
| AI 日志 | `lsa_C9_AI日志.md` + `lsa_C9_W1_AI日志.md` … `W8_AI日志.md` | 汇总一份 + 逐周九份，记录提示、产出与人工修改 |
| MVP / 可运行演示 | `lsa_C9_mvp.html`、`site/mvp.html`、`retrolens/` | 页面演示 + 可直接运行的 CLI |
| 使用说明 | `lsa_C9_拿来说明.md` | 面向他人的安装、用法、判据与限制说明 |
| 里程碑文档 | `lsa_C9_W1_retrolens-MVP.md` … `W8_v1.0发布与自证.md` | 每个里程碑的目标、产出与验证 |

### 29 份交付物清单（含体积与校验值）

| 文件 | 字节 | SHA-256(前16) |
|---|---|---|
| lsa_C9_proposal.md | 13507 | 4a3b02b804931444 |
| lsa_C9_mvp.html | 6830 | 9d03d1bf0886f4e8 |
| lsa_C9_AI日志.md | 9532 | f0b0f7dacfc1ef0f |
| lsa_C9_拿来说明.md | 5543 | e23486203d9fbd4b |
| lsa_C9_W1_retrolens-MVP.md | 2108 | 021f8d0a56e64111 |
| lsa_C9_W2_evidence-verify.md | 2509 | f8c689e69175a46f |
| lsa_C9_W3_git-事实源.md | 2243 | c6c40901f04189e7 |
| lsa_C9_W4_指标与HTML报告.md | 1979 | 384720d0fbdedb1e |
| lsa_C9_W5_真实语料回归.md | 2527 | d34117f01758980f |
| lsa_C9_W6_自相矛盾检测.md | 1882 | 1632ebfb4507ba33 |
| lsa_C9_W7_对比与合规.md | 1837 | 29438a43b7729bfb |
| lsa_C9_W8_v1.0发布与自证.md | 2278 | 8f0aca0e24c62e21 |
| lsa_C9_AAR_W1.md | 1795 | a41fbec48921fe54 |
| lsa_C9_AAR_W2.md | 1865 | f5a165cbd0661ec2 |
| lsa_C9_AAR_W3.md | 1765 | 0c5ecbd59a7d1a64 |
| lsa_C9_AAR_W4.md | 1665 | facfbeca60e51956 |
| lsa_C9_AAR_W5.md | 2004 | bfe059c8f408e568 |
| lsa_C9_AAR_W6.md | 1776 | f645f5ef49367a90 |
| lsa_C9_AAR_W7.md | 1708 | f99fc76217e9de4c |
| lsa_C9_AAR_W8.md | 1977 | cfc573b4239f4c5e |
| lsa_C9_W1_AI日志.md | 1082 | 5bd492ae93339dda |
| lsa_C9_W2_AI日志.md | 1061 | fcfbe7a379613101 |
| lsa_C9_W3_AI日志.md | 993 | 02121ffc4338e7a0 |
| lsa_C9_W4_AI日志.md | 826 | f51e9abb70096edb |
| lsa_C9_W5_AI日志.md | 1030 | fc90f2a88f2d7609 |
| lsa_C9_W6_AI日志.md | 915 | 79fcc91596636cd4 |
| lsa_C9_W7_AI日志.md | 829 | 1274ea88337c34e5 |
| lsa_C9_W8_AI日志.md | 879 | 2cf540f6e51d98cb |
| AAR.md | 11840 | c5c7ac9b0c3c37c9 |

> 校验方式：`sha256sum <文件> | cut -c1-16` 与上表一致（按原始字节计算）。完整全文见 `00_全部交付物_全文.md`。

## 七、怎么复跑验证

```bash
# 1) 单元测试
cd retrolens && python -m pytest -q          # 104 passed

# 2) 历史语料回归（6 份真实复盘，期望误判矛盾 0 条）
python retrolens/tools/regress.py

# 3) 自证：检查本项目的复盘
python -m retrolens.cli check . --aar docs/AAR.md --md /tmp/selfcheck.md
```

## 八、里程碑

| 里程碑 | 提交 | 时间 | 内容 | 测试数 |
|---|---|---|---|---|
| W1 | `bdec736` | 2026-11-29 21:43 | 文件清单 + 断言切分 | 29 |
| W2 | `d4c14a4` | 2026-11-29 21:44 | 证据核验 + 七档判定 + 门禁 | 49 |
| W3 | `3cd47f6` | 2026-11-29 21:46 | git 历史与测试日志成事实源 | 60 |
| W4 | `46970b0` | 2026-11-29 21:47 | 指标 + 单文件 HTML + 等级 | 69 |
| W5 | `f11eea8` | 2026-11-29 21:52 | 6 份真实语料回归，误判 4→0 | 77 |
| W6 | `3d26956` | 2026-11-29 21:53 | 自相矛盾检测 | 85 |
| W7 | `7934ab6` | 2026-11-29 21:57 | diff / profile / CI | 94 |
| W8 | `f155aa1` | 2026-11-29 21:57 | v1.0 发布 + 自证 | 95 |
| v1.1.0 | 见 `retrolens/CHANGELOG.md` | 2026-11-30 | 审计后优化：表格断言解析 | 104 |

> **如实说明**：W1–W8 是八个**里程碑**，在集中构建窗口内依次完成，不是八个自然周。时间列就是真实提交时间，放在这里是为了让「节奏」可被直接核对，而不是靠叙述。为什么这样组织、代价是什么，写在 `AAR.md` 第一段。

## 九、已知限制（不粉饰）

1. 只判断「能不能核上」，不判断「这件事有没有价值」；它不产生洞察，只暴露缺口。
2. 表格只读数据行，表头与分隔行跳过；合并单元格、多值列会被拼成一句，读起来略生硬。
3. 外部仓库的文件需 `--root` 指定，否则判「项目中不存在」。
4. 中文以外的量词规则未做专门适配。
5. 用户测试协议已就绪但尚未执行（`retrolens/docs/user-test.md`），没有真实用户反馈数据。
6. 只在本地 Python 环境验证，未做 PyPI 发布，他人复用门槛仍高于理想状态。

## 十、许可

MIT，见 [`retrolens/LICENSE`](retrolens/LICENSE)。

## 十一、附录：交付物索引（29 份，快照 2026-11-30）

姓名：lsa ｜ 项目：retrolens ｜ 版本：v1.1.0 ｜ 生成：2026-11-30

| 文件 | 字节 | SHA-256(前16) |
|---|---|---|
| lsa_C9_proposal.md | 13507 | 4a3b02b804931444 |
| lsa_C9_mvp.html | 6830 | 9d03d1bf0886f4e8 |
| lsa_C9_AI日志.md | 9532 | f0b0f7dacfc1ef0f |
| lsa_C9_拿来说明.md | 5543 | e23486203d9fbd4b |
| lsa_C9_W1_retrolens-MVP.md | 2108 | 021f8d0a56e64111 |
| lsa_C9_W2_evidence-verify.md | 2509 | f8c689e69175a46f |
| lsa_C9_W3_git-事实源.md | 2243 | c6c40901f04189e7 |
| lsa_C9_W4_指标与HTML报告.md | 1979 | 384720d0fbdedb1e |
| lsa_C9_W5_真实语料回归.md | 2527 | d34117f01758980f |
| lsa_C9_W6_自相矛盾检测.md | 1882 | 1632ebfb4507ba33 |
| lsa_C9_W7_对比与合规.md | 1837 | 29438a43b7729bfb |
| lsa_C9_W8_v1.0发布与自证.md | 2278 | 8f0aca0e24c62e21 |
| lsa_C9_AAR_W1.md | 1795 | a41fbec48921fe54 |
| lsa_C9_AAR_W2.md | 1865 | f5a165cbd0661ec2 |
| lsa_C9_AAR_W3.md | 1765 | 0c5ecbd59a7d1a64 |
| lsa_C9_AAR_W4.md | 1665 | facfbeca60e51956 |
| lsa_C9_AAR_W5.md | 2004 | bfe059c8f408e568 |
| lsa_C9_AAR_W6.md | 1776 | f645f5ef49367a90 |
| lsa_C9_AAR_W7.md | 1708 | f99fc76217e9de4c |
| lsa_C9_AAR_W8.md | 1977 | cfc573b4239f4c5e |
| lsa_C9_W1_AI日志.md | 1082 | 5bd492ae93339dda |
| lsa_C9_W2_AI日志.md | 1061 | fcfbe7a379613101 |
| lsa_C9_W3_AI日志.md | 993 | 02121ffc4338e7a0 |
| lsa_C9_W4_AI日志.md | 826 | f51e9abb70096edb |
| lsa_C9_W5_AI日志.md | 1030 | fc90f2a88f2d7609 |
| lsa_C9_W6_AI日志.md | 915 | 79fcc91596636cd4 |
| lsa_C9_W7_AI日志.md | 829 | 1274ea88337c34e5 |
| lsa_C9_W8_AI日志.md | 879 | 2cf540f6e51d98cb |
| AAR.md | 11840 | c5c7ac9b0c3c37c9 |

> 校验：对仓库根目录文件执行 `sha256sum <文件> | cut -c1-16`（PowerShell 用 `(Get-FileHash <文件> -Algorithm SHA256).Hash.Substring(0,16)`），应与上表一致（按原始字节计算）。
> 完整全文见 `00_全部交付物_全文.md`；代码仓库见 `retrolens/`（8 个里程碑 + 1 次审计后优化，tag v1.1.0）。
