# TDSI · 信任驱动的自生长智能

**Trust-Driven Self-Growing Intelligence** 是一个开放研究项目，发起人为 [Monesy696](https://github.com/Monesy696)。它研究一个可以被检验的问题：在基础模型和计算预算固定时，依据实践授予并撤回对能力的依赖权限，能否让系统持续获得更多经过独立验证的新能力、新表示和新问题？

> 信任不是对真理的永久确认，而是在现有证据、适用条件与风险约束下，对某种能力授予可撤销的依赖权限。

项目保留从最初的信任思考到 **4.0 认知检查点**、4.1–4.3 的讨论和 **4.3 后待审查提案**的演化。[研究检查点](RESEARCH_STATE.md)连接理论、当前代码、证据边界和下一步。

## 阅读与复现

| 内容 | 入口 |
| --- | --- |
| 思想演化、可取得的原话及其缺口 | [发展链](versions/README.md) · [来源索引](sources/README.md) · [变更记录](CHANGELOG.md) |
| 理论与数学 | [4.0 草案原件](versions/4.0/README.md) · [4.3 后待审查提案](versions/post-4.3/PROPOSAL.md) · [概念](theory/CONCEPTS.md) · [公式](theory/MATHEMATICS.md) |
| 架构、动态授权与组合 | [架构说明](architecture/README.md) · [四张架构图与可编辑源](architecture/DIAGRAMS.md) · [设计决策](theory/DECISIONS.md) |
| TDSI-Core v0.1.1 | [源码](core/tdsi/core.py) · [运行入口](core/README.md) · [EXP-001 试运行报告](core/results/pilot/REPORT.md) · [原始任务数据](core/results/pilot/tasks.csv) · [早期运行与修正](core/results/archive/pilot_v0/NOTE.md) |
| 实验、结果与反例 | [后续对照协议](experiments/PROTOCOL.md) · [结果登记](experiments/RESULTS.md) · [反例登记](experiments/COUNTEREXAMPLES.md) |
| 开放研究 | [未解问题](theory/OPEN-QUESTIONS.md) · [研究路线](ROADMAP.md) · [文献依据](sources/LITERATURE.md) · [参与方式](CONTRIBUTING.md) |

使用 Python 3.10+ 标准库运行第一代集中式符号原型，无需模型和外部数据。

```sh
cd core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 20 --budget 1800 --probe-budget 650 --out results/reproduction
```

EXP-001 的 20 个配对种子覆盖 4 组共 3,200 个学习任务。公开入库前已复跑，确定性结果一致。D 组比 C 组多完成 5 题，两组最终探测均为 6/12。严格预算匹配的后续验证、冻结大模型及分布式架构仍待开展。最早的 P0 演算可独立复现。[复算与局限](experiments/RESULTS.md)

新理论可以在分支上与当前方案做同预算比较，并通过 pull request 提交结果与反例。

项目代码采用 **Apache 2.0**，原创研究文档采用 **CC BY 4.0**，引用请使用 [CITATION.cff](CITATION.cff)。[许可范围及原文](LICENSE.md)
