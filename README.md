<p align="center"><img src="docs/assets/hero.svg" alt="TDSI — Trust-Driven Self-Growing Intelligence" width="100%"></p>
<p align="center"><b>信任 · 多维递归抽象 · 自主生长</b></p>
<p align="center"><a href="THEORY.md">理论全景</a> · <a href="IDEA_HISTORY.md">思想发展</a> · <a href="experiments/RESULTS.md">实验证据</a> · <a href="OPEN_QUESTIONS.md">参与研究</a> · <a href="README.en.md">English</a></p>

# TDSI：智能如何实现自我生长？

当人学会拿起一个杯子，就不再需要有意识地规划每一次肌肉收缩。熟练能力成为下一步思考的基础；新的想法又可以组合这些能力，创造过去没有的行为。

**如果人工智能也能依赖已经验证的能力、抽象过去，并用它们探索未知，它能否以有限的计算资源持续扩展自身的问题空间？**

TDSI（Trust-Driven Self-Growing Intelligence，信任驱动的自生长智能）是由 [Monesy696](https://github.com/Monesy696) 发起的开放研究。我们不是假设智能可以凭空增长，也不排斥 Transformer、概率计算和现有算法，而是研究一种可验证、可撤销、可递归的能力成长机制。

> **稳定的是执行方式与逻辑，突破的是想法与能力。**
>
> 研究状态：理论假说 + 集中式符号原型 + 可复现的初步试运行。完整自生长、问题空间的开放式扩张和分布式智能均尚未证实。

## 01 / 从哪里开始 · Start here

| 阅读路径 | 你会获得什么 |
| :--- | :--- |
| **第一次了解 TDSI** | [核心思想](theory/CORE_IDEAS.md) → [理论总纲](THEORY.md)：先理解问题、机制与愿景 |
| **追溯思想的诞生** | [思想发展](IDEA_HISTORY.md) → [原始讨论与来源](sources/README.md)：为什么出现每一个概念 |
| **做数学与算法研究** | [术语](theory/CONCEPTS.md) → [数学](theory/MATHEMATICS.md) → [架构](architecture/README.md) |
| **复现或加入研究** | [实验账本](experiments/RESULTS.md) → [复现](docs/REPRODUCE.md) → [开放问题](OPEN_QUESTIONS.md) |
| **继续当前工作** | [唯一研究断点](CURRENT_STATE.md) → [EXP-002 任务](experiments/EXP-002/PROTOCOL-DRAFT.md) |

## 02 / 理论核心 · The growth mechanism

### 信任不是一个永久的正确率

**信任的对象是能力，最小授信单位是节点。** 在现有证据、适用条件和风险约束下，系统授予某个版本的能力可撤销的依赖权限。可靠性估计、调用授权与长期保留价值必须区分。两个可信节点的组合仍需要自己的证据；注意力能够提出关联，但不自动证明它真实。

### 多维递归抽象（MRA）

| 向下压缩 | 向上扩展 |
| :--- | :--- |
| 长链路沉淀为可调用单元，减少上层必须处理的细节。 | 将抽象跨时间、功能、空间、关系、因果等维度重新组合，探索新能力与新表示。 |
| 让可信能力成为稳定基础。 | 让新抽象成为下一次再抽象的原料。 |

**压缩不是为了减少智能，而是为了腾出智能继续增长的空间。** 规划成本与实际执行成本需要分开测量；抽象的形成算法不等同于信任机制。

```mermaid
flowchart TD
    A["已有能力节点 + 潜伏连接"] --> B["创新循环：关联、想象与候选组合"]
    B --> C["评价循环：实践、独立验证与反例"]
    C -->|"在适用域内通过"| D["TAU：可信抽象与可撤销授权"]
    C -->|"证据不足或失效"| E["LAU：潜伏抽象与唤醒条件"]
    D --> F["MRA：压缩、重组、再抽象"]
    F --> G["候选新能力、表示与问题"]
    G --> B
    E -->|"新知识、新能力或新证据"| B
    R["现实反馈、漂移、依赖变化"] --> C
    D --> A
```

*概念机制图：抽象可在验证之前提出；只有符合条件的版本才能成为已授权能力。箭头是候选机制关系，不是已证明的因果。*

### 四个层次，连接整个理论

| 层次 | 研究对象 | 现阶段 |
| :--- | :--- | :--- |
| **01 稳定依赖** | 节点信任、关联、双循环、现实锚定 | 部分工程实现 |
| **02 递归生长** | MRA、TAU 可信单元、LAU 潜伏单元、再组合与再抽象 | 程序宏与有限潜伏机制；完整 MRA 待验 |
| **03 开放式认知** | 内部想象、自主目标、问题空间扩张、自我评价与元创新 | 研究假说 |
| **04 长期可塑性** | 认知连续性、CART 受控再生、分叉融合、动态稀疏的局部学习节点 | 有限状态保存；其余待验证 |

现实锚定贯穿四个层次：新抽象须能接受可观察的预测、执行、证明或反例检验。即使内部表征超出人的直观理解，外部评价标准仍必须可审查。CART 是隔离副本中的受控能力剥夺—再生实验，不是运行时自毁机制。

**深入阅读：** [完整理论全景图](docs/assets/theory-panorama.svg) · [完整理论与概念关系](THEORY.md) · [架构图与图源](architecture/DIAGRAMS.md) · [交互图谱](docs/index.html)（下载仓库后离线打开，GitHub 文件页展示源码）。

## 03 / 思想如何生长 · Evolution

| 研究阶段 | 当时的核心问题 |
| :--- | :--- |
| [起点 / 1.0](versions/README.md) | 人为何能够依赖熟练动作？信任能否先于当前详细计算，推动尝试？ |
| [2.0](versions/README.md) | 一次思维贯通后，其他连接能否潜伏？能否重组与再生？ |
| [3.0](versions/README.md) | 新抽象能否创造新问题？智能如何中断并继续思考？ |
| [4.0 · 理论检查点](versions/4.0/README.md) | 怎样统一 MRA、TAU/LAU、双循环、现实锚定和认知连续性？ |
| [4.1](versions/4.1.md) → [4.2](versions/4.2.md) → [4.3](versions/4.3.md) | 如何数学化信任、验证关联、确定最小能力节点？ |
| [4.3 后提案](versions/post-4.3/PROPOSAL.md) | 如何从集中式验证走向具备局部学习的动态稀疏网络？ |
| [工程与实验](CURRENT_STATE.md) | 哪些机制实际有效？怎样建立公平的基线并公开反例？ |

[完整发展链与原话](IDEA_HISTORY.md) · [思想演进图](docs/assets/idea-evolution.svg) · [原始理论文稿](versions/4.0/README.md)

4.0 是用户确认的理论检查点，4.1–4.3 是讨论标签，4.3 后八点为待审查提案；软件版本另行管理。所有原始思想和后来修订均保留。

## 04 / 实践检验假说 · Evidence

当前公开实现 [TDSI-Core v0.1.1](core/README.md) 是集中式符号原型，不是已实现自生长的语言模型。

**EXP-001 · 公开 pilot：** 20 个配对种子，4 组，3,200 个学习任务。

| 对照组 | 成功 / 800 | 最终探测 / 12 | 累计逻辑工作量（均值） |
| :--- | ---: | ---: | ---: |
| A · 原语搜索 | 620 | 5.00 | 13,777.25 |
| B · 程序宏库 | 646 | 4.00 | 24,794.25 |
| C · 动态可靠性 | 642 | 6.00 | 27,378.35 |
| D · 依赖信任 | 647 | 6.00 | 26,823.95 |

D 相对 C 多解 5 题，代理工作量约低 2%，最终探测持平；所有组均未解出两类保留高阶模板。A 成本最低且漂移阶段解题更多，B 的漂移前增长效率更高。**这些数据尚不能证明等累计预算下的持续成长优势。** 逻辑工作单位不是 FLOPs，累计预算未严格匹配，部分任务模板重叠。

另一条桌面端 v0.1.0 交付记录报告 5,120 个任务回合，D 相对 C 校准开销下降约 15.04%、总工作量上升约 9.31%。两条工程线的配置和口径不同，桌面原始数据与 Git 历史映射待核对，不能混合或挑选更有利的结果。

[跨版本总结](experiments/EXP-001-SYNTHESIS.md) · [公开原报告](core/results/pilot/REPORT.md) · [原始数据](core/results/pilot/tasks.csv) · [四组实测图](docs/assets/pilot-evidence.svg) · [反例](experiments/COUNTEREXAMPLES.md)

### 下一步：EXP-002

任务已发布，尚未完成预注册冻结或实施。先核对工程版本，再完成严格的 EXP-001-R1 对照（映射为 EXP-002-A），继而分别检验关联检索、结构去重及 LAU 探索。所有阶段报告新增能力、旧能力遗忘和完整开销。

**[阅读实验任务书](experiments/EXP-002/PROTOCOL-DRAFT.md)** · [路线图](ROADMAP.md) · [最新状态](CURRENT_STATE.md)

## 05 / 从复现到参与 · Open research

Python 3.10+ 标准库；无需 GPU、模型权重或额外依赖。先从公开 pilot 的两种子快速复现开始：

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

[完整复现步骤](docs/REPRODUCE.md) · [P0 数学算例](prototype/README.md)

| 你想贡献什么 | 入口 |
| :--- | :--- |
| 复现、报告差异或零效应 | [复现记录](https://github.com/Monesy696/TDSI/issues/new?template=reproduction.yml) |
| 提供反例、挑战理论或发现等价机制 | [反例与边界](https://github.com/Monesy696/TDSI/issues/new?template=counterexample.yml) |
| 提出数学定义、算法或实验 | [研究提案](https://github.com/Monesy696/TDSI/issues/new?template=research-proposal.yml) · [H1–H8](OPEN_QUESTIONS.md) |

**欢迎不同解释、失败与零效应。** 从同一 Git 版本分叉，以独立验证比较研究路径，再审查合并。[贡献规范](CONTRIBUTING.md) · [跨端同步](docs/RESEARCH_SYNC.md) · [变更记录](CHANGELOG.md)

---

<p align="center"><b>开放研究 · 可复现 · 可证伪</b><br>发起人 Monesy696 · 代码 Apache 2.0 · 原创研究文档 CC BY 4.0<br><a href="LICENSE.md">许可范围</a> · <a href="CITATION.cff">学术引用</a> · <a href="README.en.md">English</a></p>
