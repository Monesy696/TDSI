# TDSI · 信任驱动的自生长智能

**Trust-Driven Self-Growing Intelligence**

一个开放研究项目，探索智能系统如何把经过验证的能力变成可以依赖的积木，并在环境变化后撤回失效的依赖。核心问题是：**在同等计算预算下，这套机制能否帮助系统持续获得更多可验证的新能力？**

[研究导读](docs/RESEARCH_GUIDE.md) · [理论演化](versions/README.md) · [快速复现](#快速复现) · [实验与原始数据](experiments/RESULTS.md) · [English](README.en.md)

![TDSI 研究闭环。提出带有任务目标的组合，检验它的契约，按证据和上下文授予调用权，再将已授权的能力用于后续组合。反例或依赖变化时重新验证或撤回。](docs/assets/dependency-loop.svg)

## 一个例子

令 `I(x) = x + 1`，`D(x) = 2x`。两项能力各自可靠，但 `D(I(3)) = 8`，`I(D(3)) = 7`。如果目标是 `2x + 2`，系统必须验证 **有顺序的组合** 才能把它作为一个可复用节点。以后 `I` 的行为若改变，依赖它的节点也需要复查。可以用 [4.0 合成算例](prototype/README.md)复现组合顺序的反例。

TDSI 将**信任**定义为在证据、适用条件与风险约束下授予的**可撤销依赖权限**。可靠性回答“过去表现如何”，授权回答“当前能否沿这条依赖行动”。成熟能力可以服务于下一轮探索，尚不可靠但有价值的线索可以保留，等出现新证据再试。

| 研究对象 | 当前实现与待验证边界 |
| --- | --- |
| **能力节点与组合** | TDSI-Core 搜索有顺序的程序组合，并为节点保存接口样例、证据、版本和依赖 |
| **动态授信与撤回** | 符号原型实现信任下界、情境检查和依赖失效处理。独立贡献仍需更强对照 |
| **多维递归抽象（MRA）** | 当前实现复用程序宏。自动形成新表示、提出新问题和分布式节点成长属于研究方向 |

## EXP-001 已观察到什么

首个试运行在可控整数环境中完成 **4 组、20 个配对种子、3,200 个学习任务**。关键比较是普通动态可靠性 C 与加入依赖授信的 D。

| 试运行指标 | C · 动态可靠性 | D · 依赖信任 |
| --- | ---: | ---: |
| 全程解决任务 | 642 / 800 | 647 / 800 |
| 最终固定预算探测 | 6.00 / 12 | 6.00 / 12 |
| 平均累计逻辑工作单位 | 27,378.35 | 26,823.95 |

D 多解了 5 题，最终探测与 C 持平。所有组都未解出两类保留的高阶组合任务。工作单位是搜索、执行和审计的代理计量。下一轮 **EXP-001-R1** 会换用新任务族、强对照和严格匹配的累计预算，检验这一差异是否能转化为持续成长。

[原始报告](core/results/pilot/REPORT.md) · [任务数据](core/results/pilot/tasks.csv) · [配对差值](core/results/pilot/paired_D_C.csv) · [反例](experiments/COUNTEREXAMPLES.md)

## 快速复现

使用 Python 3.10+ 标准库，无需 GPU、模型权重或安装依赖。

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

两种子运行写出任务、汇总、证据事件和检查点。[复现指南](docs/REPRODUCE.md)提供完整 20 种子命令、预期结果与核对方法。

## 沿哪条线继续读

| 想了解 | 推荐入口 |
| --- | --- |
| **为什么会有 TDSI** | [从人的熟练动作到可检验的假说](versions/README.md) · [早期原话](sources/transcripts/origin-recovered.md) |
| **完整理论和工程边界** | [研究导读](docs/RESEARCH_GUIDE.md) · [4.0 原件](versions/4.0/README.md) · [4.3 后八点](versions/post-4.3/PROPOSAL.md) |
| **机制如何计算** | [数学](theory/MATHEMATICS.md) · [架构图和图源](architecture/DIAGRAMS.md) · [源码](core/tdsi/core.py) |
| **从哪里加入** | [当前研究检查点](RESEARCH_STATE.md) · [开放问题](theory/OPEN-QUESTIONS.md) · [贡献方式](CONTRIBUTING.md) |

由 [Monesy696](https://github.com/Monesy696) 发起。代码 **Apache 2.0**，原创研究文档 **CC BY 4.0**。[许可范围](LICENSE.md) · [引用](CITATION.cff)
