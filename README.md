<p align="center"><img src="docs/assets/hero.svg" alt="TDSI 信任驱动的自生长智能：理论体系让人理解，实验结果让人信任，开放研究让人留下。" width="100%"></p>

<p align="center"><a href="THEORY.md">完整理论</a> · <a href="IDEA_HISTORY.md">思想的发展过程</a> · <a href="experiments/RESULTS.md">真实实验</a> · <a href="OPEN_QUESTIONS.md">开放问题</a> · <a href="CURRENT_STATE.md">当前研究断点</a> · <a href="README.en.md">English</a></p>

# TDSI · 信任驱动的自生长智能

**Trust-Driven Self-Growing Intelligence** 是一个由 [Monesy696](https://github.com/Monesy696) 发起的开放研究项目。

我们想回答：**智能能否依靠经过实践验证的能力，通过多维递归抽象、再组合与再抽象，不断扩展自己能够表达、验证和解决的问题空间？**

TDSI 将“信任”收敛为在证据、适用条件和风险约束下授予的**可撤销依赖权限**。可信结构支持下一步探索，尚未成熟的连接保持潜伏，新的抽象又成为下一轮的材料。总体成长命题仍是假说；目前已有集中式符号原型和可复核的试运行。

> **理论体系负责让人理解，实验结果负责让人信任，开放式研究负责让人愿意留下来。**

| 从哪里开始 | 你会看到什么 |
| --- | --- |
| **理解理论** → [核心思想](theory/CORE_IDEAS.md) · [理论总纲](THEORY.md) | 完整愿景、机制之间的关系、原始思想和工程边界 |
| **判断证据** → [实验报告](core/results/pilot/REPORT.md) · [分步复现](docs/REPRODUCE.md) | 正结果、零效应、失败、原始数据和可重复的命令 |
| **参与研究** → [开放问题](OPEN_QUESTIONS.md) · [贡献指南](CONTRIBUTING.md) | 能动手验证的问题、反例入口和下一轮强对照 |

## 01 · 看见完整的理论全景

[![TDSI 完整理论全景：研究锚点、创新与评价双循环、节点信任、多维递归抽象、TAU/LAU、主动成长、连续性与CART、两阶段架构和成长判据。](docs/assets/theory-panorama.svg)](docs/assets/theory-panorama.svg)

**[打开全景原图](docs/assets/theory-panorama.svg)** · [交互图谱文件](docs/index.html) · [可编辑的图谱与关系数据](docs/research-map.json) · [分机制架构图](architecture/DIAGRAMS.md)

交互图谱支持概念搜索、证据身份筛选、关系追踪、原始来源与全景缩放。下载仓库后直接打开 `docs/index.html` 即可使用，无外部依赖。GitHub 文件页展示源代码；本轮不将该文件描述为已上线的独立网站。

图中保留完整研究愿景。**原始思想、理论假说、数学候选、工程实现和真实实验**各有身份；箭头表示候选机制关系，不表示因果已被证明。

### 核心思想，先抓住这八件事

| 核心 | 怎样理解 |
| --- | --- |
| **信任支持未知探索** | 证据决定当前依赖权限；反例、适用域或依赖变化可触发撤回。 |
| **多维递归抽象 MRA** | 沿时间、功能、空间、关系、因果等维度抽象；向下压缩，向上扩展，再组合、再抽象。 |
| **潜伏连接与 TAU／LAU** | 可信能力成为可依赖单元；未完思想、失败路径和暂未使用的连接保留重新唤醒的机会。 |
| **局部稳定、整体可塑** | 节点是最小授信载体；成熟接口支持执行，局部新版本与组合关系重新检验。 |
| **创新与评价双循环** | 创新提出可能性，评价用实践、反例和独立标准检验。成功标准外部可读。 |
| **问题空间递归扩张** | 新表示支持新问题，新问题推动再抽象；分别测量表达、验证与求解能力。 |
| **连续性与 CART** | 保存思想断点；在隔离克隆中检验能力剥夺后的替代、重构与再生。 |
| **分布式自生长** | 先集中式验证，再研究局部可学习节点、动态稀疏底座、分叉成长与选择性融合。 |

[逐项解释与原话](theory/CORE_IDEAS.md) · [术语与边界](theory/CONCEPTS.md) · [公式出处与假设](theory/MATHEMATICS.md)

一个最小例子：`I(x)=x+1`、`D(x)=2x` 各自可靠，但 `D(I(3))=8`，`I(D(3))=7`。组合的顺序与情境需要自己的证据。若 `I` 改变，依赖它的组合也需复核。完整 MRA 还要超越程序宏，研究新表示与新问题的形成。[导读](docs/RESEARCH_GUIDE.md) · [反例](experiments/COUNTEREXAMPLES.md)

## 02 · 思想是怎样发展到这里的

![思想演进：从熟练动作与信任，到结构重组、问题空间、4.0检查点、节点授权、分布式愿景与首轮实跑。](docs/assets/idea-evolution.svg)

这条发展链由问题推动：为什么能依赖熟练能力？一次顿悟后其他路径是否仍有价值？抽象能否创造新的问题空间？停止思考后怎样续接？信任究竟授给什么？这些追问逐步形成了现在的体系。

**[逐阶段阅读思想的发展过程](IDEA_HISTORY.md)**，查看每一阶段的原始思想、变化原因、遗留问题与来源；[版本长文](versions/README.md)展开叙述；[来源账本](sources/README.md)列出可取得的原话与缺口。

4.0 是用户确认的认知检查点，4.1–4.3 是讨论标签，4.3 后八点仍为待审查提案，Core v0.1.1 是工程版本。历史思想和后来修正共同保留。

## 03 · 实验结果负责让人信任

[![EXP-001 实测：20配对种子，D比C多解5/800，最终探测同为6/12，所有组两类高阶保留模板均未通过；总体成长优势仍待验证。](docs/assets/pilot-evidence.svg)](core/results/pilot/REPORT.md)

| EXP-001 · 全部四组 | 解决任务 / 800 | 最终探测 / 12 | 平均累计逻辑工作单位 |
| --- | ---: | ---: | ---: |
| A · 原语搜索 | 620 | 5.00 | 13,777.25 |
| B · 程序宏库 | 646 | 4.00 | 24,794.25 |
| C · 动态可靠性 | 642 | 6.00 | 27,378.35 |
| D · 依赖信任 | 647 | 6.00 | 26,823.95 |

D 比 C 多解 **5/800** 题，平均代理工作量约低 **2%**；最终探测持平。A 总成本更低且漂移阶段解题更多，B 的漂移前成长效率更高。所有组均未通过额外两类高阶模板。

模板重叠、实际累计预算未严格匹配、基线强度和代理成本限制解释。现有证据没有确认普遍成长优势，也没有验证完整 MRA、自主目标或分布式自生长。下一步 **EXP-001-R1** 将使用新任务族、强基线、累计等预算和消融。[报告与局限](core/results/pilot/REPORT.md) · [任务数据](core/results/pilot/tasks.csv) · [配对差值](core/results/pilot/paired_D_C.csv) · [反例](experiments/COUNTEREXAMPLES.md)

### 亲自复现

Python 3.10+ 标准库，无需 GPU 或模型权重。请使用新的输出目录。

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

[完整 20 种子复现与预期输出](docs/REPRODUCE.md) · [P0 合成算例](prototype/README.md) · [真实结果登记](experiments/RESULTS.md)

## 04 · 开放式研究，欢迎留下一个可检验的问题

| 你可以参与 | 从这里动手 |
| --- | --- |
| **复现与核验** | [复现记录模板](https://github.com/Monesy696/TDSI/issues/new?template=reproduction.yml)：给出提交、环境、配置与实际差异。 |
| **反例与替代解释** | [反例模板](https://github.com/Monesy696/TDSI/issues/new?template=counterexample.yml)：指出主张边界，提交最小可复算失败例。 |
| **实验与理论提案** | [研究提案模板](https://github.com/Monesy696/TDSI/issues/new?template=research-proposal.yml)：提出假说、强基线、预算和证伪条件。 |

**零效应和失败同样欢迎。** 当前最需要的是 EXP-001-R1 的协议评审与强对照；MRA、LAU、注意力信息、CART 和分布式网络也各有开放路线。[H1–H8 与加入入口](OPEN_QUESTIONS.md) · [贡献指南](CONTRIBUTING.md) · [路线图](ROADMAP.md)

## 05 · 网页端与桌面端，接续同一研究断点

共同基线是 Git 中的文件与提交。每次先读取 **[CURRENT_STATE.md](CURRENT_STATE.md)、[THEORY.md](THEORY.md)、[IDEA_HISTORY.md](IDEA_HISTORY.md)、[OPEN_QUESTIONS.md](OPEN_QUESTIONS.md)** 和其中指定的实验报告，结束后更新适用档案并提交。

```sh
python tools/research_sync.py start
# 阅读统一入口与最新报告，继续研究
python tools/research_sync.py check
# 更新、提交，再推送或合并到共同基线
```

检查脚本核对远端主分支、当前分支、会话起点与文件哈希，发现旧版本或获取失败时阻止“已同步”的判断。**同处一个 ChatGPT 项目不等于文件和代码已自动同步；本轮没有验证两个客户端的私人聊天自动同步。** [同步机制与核验边界](docs/RESEARCH_SYNC.md)

---

代码 **Apache 2.0** · 原创研究文档 **CC BY 4.0** · [许可范围](LICENSE.md) · [引用](CITATION.cff) · [变更记录](CHANGELOG.md)
