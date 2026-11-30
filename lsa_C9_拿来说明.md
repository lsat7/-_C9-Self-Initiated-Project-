# C9 拿来说明 · 参考来源与归属

> 姓名：lsa ｜ 项目：retrolens（复盘透镜）｜ 日期：2026-11-29
> 原则：**凡是借来的，写清出处；凡是自己写的，说清边界。** 不把公共知识包装成原创，也不把原创说成"参考了某某"。

---

## 一、思想与方法来源

| 来源 | 链接 | 我拿了什么 | 用途 | 许可 / 性质 |
|---|---|---|---|---|
| Toulmin 论证模型 | https://zh.wikipedia.org/wiki/图尔敏模型 | claim（主张）– warrant（依据）– evidence（支撑）的三段结构 | 整个判定的骨架：一条断言必须有凭据才成立，没凭据的只能算主张 | 公共知识 / 学术理论，无版权限制 |
| AAR（After Action Review）四问 | https://en.wikipedia.org/wiki/After-action_review | 预期 → 实际 → 差距 → 改进 的提问结构 | `profile` 的模板检查（做了什么 / 有效 / 无效 / 下周计划） | 公共方法论 |
| Atlassian 无责复盘模板 | https://www.atlassian.com/incident-management/postmortem/templates | "对事不对人"的写法：只核对事实，不评价人 | 判定用词全部中性（支持/待核/空话），没有"差/烂/不合格" | 公开模板，仅参考结构，未复制文本 |
| Keep a Changelog | https://keepachangelog.com/zh-CN/1.1.0/ | CHANGELOG 的分类与写法 | `CHANGELOG.md` | CC BY 3.0（仅参考格式） |

## 二、工程参考（行为参考，非代码复制）

| 项目 | 链接 | 它做了什么 | 我从它那里学到的 | 我没有拿的 |
|---|---|---|---|---|
| git-cliff | https://github.com/orhun/git-cliff | 从 commit 生成 changelog | **把 git 历史当结构化事实源**：不去问人"提交了几次"，直接读 `git log` | 没有使用它的代码、模板或配置；本项目只用 `git log --pretty` 一条命令 |
| changeloggithub | https://github.com/antfu/changeloggithub | 由 commit/PR 生成 release notes | 提交信息应当可被机器读取（前缀、范围） | 未使用其任何实现 |
| Retrium | https://retrium.com | 敏捷回顾会议平台 | 复盘需要"结构"才能比较；结构化的下一步是"可核" | 未使用其产品、界面或文案 |
| git（本身） | https://git-scm.com/ | 版本控制 | `git log --no-merges --pretty=format:...` 与 `git status --porcelain` 两个用法 | 标准命令行调用 |

> **代码层面的独立性声明**：retrolens 的全部实现为本项目原创，只用 Python 标准库（`os`/`re`/`json`/`subprocess`/`difflib`/`dataclasses`/`unittest`），
> **没有引入任何第三方依赖，也没有复制上述项目的源码**。上述项目提供的是"该做什么"的启发，不是"怎么写"的代码。

## 三、数据来源（回归语料）

W5 的回归用了 6 份真实历史复盘，全部是**我自己在 2026-10 至 11 月的其他挑战交付物**，不是为测试编造的数据：

| 语料 | 路径（本机） | 为什么选它 |
|---|---|---|
| C6-web-app | `C6交付/AAR.md` | 部署类项目，含链接与视频引用 |
| C3-群内参与 | `C3交付/lsa_C3_七维AAR.md` | 大量叙述，几乎没有锚点 |
| C5A-GitHub入门 | `C5A交付/lsa_C5A_AAR.md` | 引用外部仓库的文件，考验证据根 |
| C4D-Agent技能 | `outputs/c4d/lsa_C4D_AAR.md` | 大量实测数字，考验数字绑定 |
| C8-真实项目 | `C8_lsa/lsa_C8_AAR_W1.md` | 有量化目标与偏差分析 |
| C4C-作业求解 | `outputs/C4C_提交_lsa/lsa_C4C_AAR.md` | 证据几乎全在表格里（暴露了已知限制） |

这些语料包含我自己的失败与错误，**没有做任何"为了让工具好看"的修改**。回归结果里 C4C 的锚点率是 0%，如实保留。

## 四、工具与素材

| 用途 | 工具 | 说明 |
|---|---|---|
| 代码编写、测试、文档 | WorkBuddy（对话式 Agent）+ Python 3.13 | 过程见 `lsa_C9_AI日志.md` 与各周 AI 日志 |
| 版本控制 | git 2.55 | 8 次里程碑提交 + tag `v1.0.0` |
| 报告目检 | Chrome 无头模式（`--headless --screenshot`） | 仅用于截图确认排版，不参与生成 |
| 字体 | 系统字体栈（system-ui / Microsoft YaHei / Segoe UI） | 不引用任何 Web Font，报告可离线打开 |
| 图标 / 图片 | 无 | 报告与展示页全部为纯文本 + CSS，无外部素材 |

## 五、明确没有做的事（避免夸大归属）

1. **没有使用任何大模型 API 参与判定**。判定全部是确定性规则，`retrolens/` 里没有任何网络调用。
2. **没有复制开源项目的代码**。全部逻辑按公开文档描述的"行为"重新实现，并对借鉴点逐条标注在上述表格。
3. **没有编造用户**。C9 要求"每周有可展示产出"，但本机无法组织真人测试，因此 W5 用"6 份真实历史复盘"代替"5 位用户"，并在 `docs/regression-W5.md` 与 AAR 里写明这一替代及其局限。
4. **没有伪造公开数据**。GitHub 仓库与群内同步为本项目真实发布渠道；如某周尚未推送，AAR 中标注"待推送"而不是写一个假链接。
5. **没有把"计划"写成"已完成"**。每周产出只写当周真实提交的内容，未完成项在 AAR 的"哪些无效"里列出。

## 六、引用格式（如需转述本项目）

```
lsa. (2026). retrolens: 把复盘里的每句断言钉到证据上 (v1.0.0) [Computer software].
```

---

> 这份说明本身也遵守项目的规则：每一条归属都能点开链接核对，每一条"没做"都能在代码里验证（`retrolens/` 下无 `requests`/`urllib`/`openai` 等网络或模型调用）。
