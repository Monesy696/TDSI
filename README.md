# TDSI-Core

**Trust-Driven Self-Growing Intelligence · 信任驱动的自生长智能研究原型**

理论检查点：**TDSI 4.0**。软件：**0.1.0**。许可证：**Apache-2.0**。

TDSI 的研究问题是：经过验证、可以撤销的能力依赖权限，能否支持一个系统以更有效的方式持续形成、组合和修补能力？这个问题尚未得到证明。本仓库把讨论中的一小部分机制实现为可运行、可反驳的实验。

第一代是标准库 Python 的有界符号程序系统。它会形成能力宏、保存条件化实践证据、决定哪些宏可以被依赖、在底层实现变化时撤销相关授权，并从检查点恢复。当前没有训练语言模型，也没有实现每个节点独立学习的神经网络。

## 开始运行

需要 Python 3.10 或更新版本；运行核心和实验不需要 GPU、API Key 或第三方 Python 包。
在项目根目录执行：

```bash
python -m unittest discover -s tests -v
python -m tdsi_core demo --output results/local/demo
python -m tdsi_core experiment --config experiments/EXP-001/config.json --output results/local/reproduction
```

完整默认实验为 20 个配对种子 × 4 组 × 每组 64 题。仅做一个种子的开发试跑：

```bash
python -m tdsi_core experiment --config experiments/EXP-001/config.json --output results/local/smoke --seeds 1
```

查看或恢复检查点：

```bash
python -m tdsi_core checkpoint-info results/local/reproduction/tdsi_seed_000.checkpoint.json
python -m tdsi_core resume results/local/reproduction/tdsi_seed_000.checkpoint.json --output results/local/resumed
```

完整检查点再次恢复不会追加新的学习题目。需要继续未完成运行时，Python API
`run_one(..., stop_after=N)` 可保存题目边界，`resume` 从保存的位置继续。
恢复粒度是题目边界；不声称能够恢复任意神经活动或执行到一半的函数栈。

## 已实现的闭环

| 研究概念 | 第一代对应实现 | 明确边界 |
|---|---|---|
| 能力节点 | 不可覆盖定义的宏程序与稀疏依赖图 | 节点暂时不是自主神经网络 |
| 显式信任 | 节点、任务契约、实现作用域下的证据和权限 | Beta 下界只是模型化估计 |
| TAU | 通过校准、满足门槛且未被阻断的节点 | 有适用条件，可撤销 |
| MRA | 组合已有宏形成更高层宏 | 尚未学习新的表示语言或抽象算法 |
| LAU | 尚未解出任务的候选、反例和作用域记录 | 不是完整想象或自动目标生成 |
| 双循环 | 共同搜索器提出候选，独立函数契约校准 | 最终测试从不反馈给学习 |
| 受损后修补 | 已宣布 inc 变更后的重验与重新组合 | 不是 CART 完整克隆再生实验 |
| 连续性 | 完整 JSON 状态、原子保存、完整性核验 | 不依赖聊天自动记住所有细节 |

## 实验与当前状态

正式方案在首次试跑前记录：[EXP-001 方案](experiments/EXP-001/PROTOCOL.md)。
实际完成状态、运行版本与结果以 [CURRENT_STATE.md](CURRENT_STATE.md) 为准。
结果公开时应同时附配置、全部原始记录、源文件哈希及失败情况。

已完成 **53 项测试**与 **20 个配对种子、80 次运行、5,120 题**。完整结果见
[EXP-001 实测报告](results/EXP-001-2026-11-29/REPORT.md)。TDSI 相对普通置信度门控
成功率提高约0.86个百分点，校准成本降低约15%，但合成总工作量增加约9.3%。
这不是总体效率优势的证明。

![EXP-001实际测量，误差线为种子间样本标准差](results/EXP-001-2026-11-29/comparison.png)

四个处理组共享候选生成器与信息条件：无记忆搜索、每次校准的技能库、全局撤销的普通置信度门控、依赖选择性撤销的 TDSI。主要比较是后两者；仅优于无记忆搜索不能证明独立的信任贡献。

任务只有 16 个预定义目标模板，种子改变顺序和输入采样。重复任务的缓存命中是复用。宏改变有限搜索语法能够表达的程序，所有真正执行的原语仍计费。不能把节点增多、重复调用或单次成功直接称为开放式创新。

## 研究导航

- [当前研究断点](CURRENT_STATE.md)：先读这个，再继续下一轮。
- [理论与定义](docs/THEORY.md)、[实现架构](docs/ARCHITECTURE.md)。
- [思想演进](docs/research/IDEA_HISTORY.md)、[主张来源](docs/research/SOURCE_MAP.md)。
- [20 项未解问题](docs/research/OPEN_QUESTIONS.md)、[后续实验](docs/research/NEXT_EXPERIMENTS.md)。
- [设计决策](docs/decisions/README.md)、[独立实验审查](docs/research/EXPERIMENT_REVIEW.md)。
- [如何继续讨论与实验](docs/CONTINUITY.md)、[协作约定](AGENTS.md)。

## 公开协作

欢迎贡献反例、失败复现、强基线、第二环境和明确的机制定义。每个改变应说明它解决哪个问题、用什么独立证据判断，以及完整成本是否发生变化。不要用节点数或理论版本号替代能力测量。具体流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。

项目已获得提出者的公开开源意愿，但仓库是否发布必须以实际可访问的远端为准；项目包不自动等于 GitHub 已发布。没有伪造过去的 Git 提交或完整逐字聊天档案。

## English overview

TDSI-Core is an early research prototype, not an established theory of general intelligence.
It studies conditional, revocable reliance on capability nodes using a bounded integer DSL,
program composition, deduplicated evidence, dependency invalidation and resumable state.
The core uses only the Python standard library. EXP-001 is a small synthetic comparison of
four archive/validation policies. Positive results would not establish open-ended invention;
negative results and full costs are retained. See the protocol and current state for claims
that the implementation actually supports.
