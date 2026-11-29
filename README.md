<p align="center"><b>OPEN RESEARCH　/　TRUST · ABSTRACTION · GROWTH</b></p>

# TDSI · 信任驱动的自生长智能

**Trust-Driven Self-Growing Intelligence**

能否让智能把过去的计算沉淀为可信能力，以多维递归抽象探索新的能力、表示和问题空间，在有限资源下持续成长？

[English](README.en.md) · [理论总纲](THEORY.md) · [发展历史](IDEA_HISTORY.md) · [研究任务](TASKS.md) · [实验成果](experiments/SUBMISSIONS.md) · [原始档案](archive/README.md)

[![TDSI 核心关系：关联与 MRA 候选进入独立评价，产生节点信任、TAU 或 LAU；向下压缩、向上扩展与下一轮创新。](docs/assets/hub-framework.zh.svg)](THEORY.md)

[完整理论全景](docs/assets/theory-panorama.svg) · [概念及公式](theory/CONCEPTS.md) · [架构与图源](architecture/DIAGRAMS.md)

> **科学状态：** 开放研究假说。已实现集中式符号原型与初步试运行；完整 MRA、自主目标、开放问题空间和分布式生长尚未验证。

## 01 / 发展路线

[![TDSI 六阶段研究路线：集中式 Core、严格验证、递归抽象、冻结模型、开放成长、分布式自生长。当前处于开发结果待审阶段。](docs/assets/hub-roadmap.zh.svg)](ROADMAP.md)

[完整路线与退出条件](ROADMAP.md) · [当前研究断点](CURRENT_STATE.md) · [开放问题 H1–H8](OPEN_QUESTIONS.md)

| 理论检查点 | 工程基线 | 当前实验 |
| :--- | :--- | :--- |
| **TDSI 4.0**；4.1–4.3+ 讨论演化 | **Core v0.1.1**；集中式符号原型 | **EXP-002-A** 首轮开发成果提交，待审查 |

## 02 / 当前研究任务

| 任务 | 状态 | 任务书 / 交付 |
| :--- | :--- | :--- |
| EXP-001 · 公开 pilot | 🟢 已归档 | [原报告](core/results/pilot/REPORT.md) · [跨版本总结](experiments/EXP-001-SYNTHESIS.md) |
| EXP-002-0 · 版本核对 | 🟠 公开线已提交，桌面线待核 | [公开审计](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/audits/2026-11-29-version-reconciliation/REPORT.md) |
| EXP-002-A · 严格对照（R1） | 🟠 开发成果待审，确认未运行 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md) · [PR #1](https://github.com/Monesy696/TDSI/pull/1) |
| EXP-002-B · 关联检索 | ⚪ 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md) |
| EXP-002-C · 结构去重与抽象 | ⚪ 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md) |
| EXP-002-D · LAU 与开放探索 | ⚪ 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md) |

**优先待办：** 核对桌面原件，修正开发任务的天花板和宏搜索冗余，落实真正的共同累计预算与独立评审，再冻结确认性实验。

[查看完整任务看板](TASKS.md) · [研究交接日志](archive/RESEARCH_LOG.md)

## 03 / 实验成果

### 已归档：EXP-001

公开 pilot：20 个配对种子、4 组、3,200 条学习任务。

| 对照 | 解决任务 / 800 | 最终探测 / 12 | 平均逻辑工作量 |
| :--- | ---: | ---: | ---: |
| 原语搜索 A | 620 | 5.00 | 13,777.25 |
| 程序宏库 B | 646 | 4.00 | 24,794.25 |
| 动态可靠性 C | 642 | 6.00 | 27,378.35 |
| 依赖信任 D | 647 | 6.00 | 26,823.95 |

D 多解 5 题，代理开销约低 2%，最终探测持平；四组均未解出两类额外高阶模板。另有桌面 v0.1.0 交付报告（5,120 回合、53 测试），D 总开销相对 C 增加 9.31%；两条工程线独立，尚未完整核对，不得混合。

[公开报告](core/results/pilot/REPORT.md) · [四组数据图](docs/assets/pilot-evidence.svg) · [跨线总结](experiments/EXP-001-SYNTHESIS.md)

### 已提交、待审查：EXP-002-A 开发试跑

10 个配对开发种子、6 组、6,000 学习行、240 检查点。

| 对照 | 完成 / 1,000 | 最终迁移覆盖 | 平均学习逻辑工作量 |
| :--- | ---: | ---: | ---: |
| 平坦搜索 flat | 843 | 74.375% | 86,354.2 |
| 强选择性缓存 cache | 810 | 62.500% | 108,524.1 |
| 动态授权 dynamic | 810 | 62.500% | 114,492.1 |

**本轮开发结果不支持动态授权的增量优势。** 与强缓存相比，完成数、覆盖率持平，代理工作量增加约 5.50%。冷启动迁移覆盖已达 99.375%，存在严重天花板；实际累计成本未严格匹配，尚非密封确认试验。逻辑工作量不是 FLOPs 或真实速度。

[完整六组成果登记](experiments/SUBMISSIONS.md) · [实验室原始报告](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/EXP-002/REPORT-DEVELOPMENT-001.md) · [实际运行](https://github.com/Monesy696/TDSI/actions/runs/46232219637) · [审查 PR #1](https://github.com/Monesy696/TDSI/pull/1)

**如实公开零效应、反例和失败。** 已提交不是已验收，实验尚不能证明持续成长优势或否定完整理论。

## 04 / 核心理论

TDSI 起于对熟练动作的观察：反复实践形成的能力，不必由高层意识每次重新规划全部细节。它不否认底层仍在计算，也不把神经类比当作科学证明。

| 核心概念 | 它在体系中的作用 |
| :--- | :--- |
| **节点信任** | 能力是信任对象，节点是最小授信单位；在证据、适用条件、风险与依赖约束下授予可撤销的依赖权限。 |
| **MRA · 多维递归抽象** | 跨时间、功能、空间、关系与因果等维度，向下压缩、向上扩展，抽象可再组合、再抽象。 |
| **TAU / LAU** | 可信抽象成为可依赖结构；潜伏抽象保留未完成思路、失败边界与重新激活条件。 |
| **创新／评价双循环** | 注意力与关联提出候选，评价依实践与独立证据授权或撤回，外部成功标准不由系统自改。 |
| **开放式成长** | 内部想象、自主目标、元创新与问题空间扩张；新的能力和表示又能成为探索材料。 |
| **连续性与分布式可塑性** | 思想断点、CART 隔离剥夺再生、分叉融合、具备局部学习能力的动态稀疏网络。 |

> 信任使智能能够依赖过去，抽象使智能能够压缩复杂性，想象使智能能够探索尚未发生的可能性。

注意力不等于信任；可信节点的组合也须独立验证。抽象候选可先于验证，授权必须有证据。CART 是受控实验方法，不是运行时自毁机制。

[16 张思想卡与原始出处](archive/IDEAS.md) · [完整理论](THEORY.md) · [术语](theory/CONCEPTS.md) · [数学推导及候选公式](theory/MATHEMATICS.md) · [两阶段架构](architecture/README.md)

## 05 / 思想演进与研究档案

| 阶段 | 思想变化 |
| :--- | :--- |
| 起点 / 1.0 | [熟练动作与先验信任](sources/transcripts/origin-recovered.md#origin-01)，向下压缩与向上探索 |
| 2.0 | [潜伏连接与递归重组](sources/transcripts/origin-recovered.md#origin-04)，局部稳定、整体可塑 |
| 3.0 | [问题空间、CART 与连续性](sources/transcripts/origin-recovered.md#origin-05) |
| 4.0 | [统一理论检查点](versions/4.0/README.md)：MRA、TAU/LAU、双循环、现实锚定 |
| 4.1–4.3 | [数学化与节点信任](IDEA_HISTORY.md)，从理论走向可证伪机制 |
| 4.3 后 | [局部学习与动态稀疏网络提案](versions/post-4.3/PROPOSAL.md) |
| 工程阶段 | [Core 与实验发展](CURRENT_STATE.md)，用实际结果检验与修正假说 |

[完整思想演进](IDEA_HISTORY.md) · [可视化发展链](docs/assets/idea-evolution.svg) · [历史文稿与公式](versions/4.0/README.md)

| 档案分区 | 入口 |
| :--- | :--- |
| 用户原始思想、助手回复与覆盖缺口 | [逐轮对话索引](archive/TRANSCRIPTS.md) · [结构化索引](archive/TRANSCRIPT_INDEX.json) |
| 理论概念、演化、出处和验证路线 | [思想卡](archive/IDEAS.md) · [版本链](versions/README.md) |
| 真实实验、任务书、待审结果、待办 | [任务看板](TASKS.md) · [成果登记](experiments/SUBMISSIONS.md) |
| 决策、原件治理与研究交接 | [研究档案中心](archive/README.md) · [档案规范](archive/STANDARD.md) · [交接日志](archive/RESEARCH_LOG.md) |

现有五份结构化对话来源共 28 条来源记录（有重叠）。保留原件、节选和缺失状态，不能声称已恢复全部历史聊天。4.0 是确认的理论检查点，后续讨论标签不等于新理论已证实。

## 06 / 复现与参与

Python 3.10+ 标准库；无需 GPU、模型权重或额外依赖。复现已公开的 EXP-001 pilot：

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

[完整复现说明](docs/REPRODUCE.md) · [实验账本](experiments/RESULTS.md) · [开放问题](OPEN_QUESTIONS.md) · [贡献指南](CONTRIBUTING.md) · [Issues](https://github.com/Monesy696/TDSI/issues)

交互理论图谱：[docs/index.html](docs/index.html)（下载仓库后离线打开；GitHub 文件页展示源码，非已部署站点）。

---

<p align="center"><b>OPEN SOURCE　·　REPRODUCIBLE　·　FALSIFIABLE</b><br>发起人 Monesy696 · 代码 Apache 2.0 · 原创研究文档 CC BY 4.0<br><a href="LICENSE.md">许可</a> · <a href="CITATION.cff">学术引用</a> · <a href="CHANGELOG.md">变更日志</a></p>
