# TDSI 研究任务看板

> EXP-004 自主研究补充：[自主研究协议](experiments/EXP-004/AUTONOMOUS-RESEARCH.md)。工作包为覆盖地图；专项 Agent 在授权范围和累计资源上限内自主选题、设计、实验、验证、纠错及迭代，提交可复查的研究状态，不等待逐项指令。同题超过两次实质修正须审查；正式确认仍未授权。

[首页](README.md) · [当前断点](CURRENT_STATE.md) · [成果登记](experiments/SUBMISSIONS.md) · [发展路线](ROADMAP.md) · [档案](archive/README.md)

**EXP-002 历史状态核对：2026-11-29。** main 入场提交 `2b7170f886b5dc0e9fecf590cfbe91ef10a0eded`；实验室执行分支 `research/exp002-20261129` 的已读报告提交 `be49bc751fd44549c8314c11b42324b1cb1e08ad`，[PR #1](https://github.com/Monesy696/TDSI/pull/1) 尚待合并审查。以下状态依据可取得的实际 Git 证据，而不是对其他聊天窗口的实时监控。

## 当前总任务 · EXP-004 / TIRP

**当前优先 · EXP-005 依赖因果预检** [长任务](experiments/EXP-004/EXP-005-CAUSAL-PREFLIGHT-TASK.md)已发布，交小荔枝。P0 新任务族，P1 复查影响下游，P2 LAU 与强普通索引，P3 联合规划校验和开发复验。每 15 分钟核查实际作业并在批次验收后继续，向用户提交主实验冻结建议。 [PR #7](https://github.com/Monesy696/TDSI/pull/7)

**此前任务 · CL-DELAYED-EVIDENCE** [任务书](experiments/EXP-004/DELAYED-EVIDENCE-TASK.md)已发布。冻结互补/延迟环境、TDSI 组合评分与 LAU 唤醒、普通多步信息价值对照和真实同预算。先运行精确规划校验和区分力测试，再开展主要比较，保留负效应。待小荔枝执行，沿用 [PR #7](https://github.com/Monesy696/TDSI/pull/7) 开发分支。

**此前任务 · EXP-004-CL-DEV-001**：[任务书](experiments/EXP-004/CONTINUOUS-LEARNING-TASK.md)已发布，待小荔枝执行登记。P0 贯通 W00/W01 真实学习、外评与累计账本，再在同一轨迹验证持久能力、变更与再投入。P1 是一轮独立 Chinook 主动辨别诊断。执行交接以 [PR #7](https://github.com/Monesy696/TDSI/pull/7) 实际 HEAD 为准，[本次阅读点](https://github.com/Monesy696/TDSI/blob/bf301db5dea8bc3e172f73a40085f01240464a93/experiments/EXP-004/runs-and-research/PROGRESS.md)到 C24。

C09阶段：[规模审查](experiments/EXP-004/C09-SCALE-REVIEW.md)。真实三阶段有限连续学习已实测，普通SCC强基线完全等价；下一队列检验向下净节省能否资助后续探索。建议渐进增加结构异质性、持久节点与多阶段依赖，先验测量有效性再扩样本。不是新增固定工作包或资源授权。

2026-11-30 阶段检查：[C02–C08进度与概念纠偏](experiments/EXP-004/C02-C08-CONCEPT-REVIEW.md)；[固定进度](https://github.com/Monesy696/TDSI/blob/24855659a970ec177b7ea5933ddc453218aba022/experiments/EXP-004/runs-and-research/PROGRESS.md)。W00部分链路、W02–04/06/07局部诊断及公开数据锚点已实测，不等于各工作包完成。重点由孤立机制转向真实多阶段能力形成、双向信任、MRA与可追溯成长，保留自主选题及科学门槛。执行分支状态索引仍需更新至C08；完整测量门和正式确认未通过。

[总计划](experiments/EXP-004/MASTER-PLAN.md) · [12包机制矩阵](experiments/EXP-004/MECHANISM-MATRIX.md) · [完整性与纠错协议](experiments/EXP-004/INTEGRITY-PROTOCOL.md) · [初始机器账本](experiments/EXP-004/MECHANISM-LEDGER.json)。已发布，小荔枝已提交 [PR #7](https://github.com/Monesy696/TDSI/pull/7) 进行中草稿；[阶段检查](experiments/EXP-004/W00-C01-PROGRESS-REVIEW.md)。下列为新工作包的发布状态，不抹去历史实验。可在范围内连续执行、逐阶段提交；门槛是可识别和可信，不要求先获胜。

| 工作包 | 优先级 | 状态 | 研究方向 |
| --- | --- | --- | --- |
| W00 | P0 | 进行中；部分构念实跑 | 概念/历史、RA修复、科学基础 |
| W01 | P0 | 草案，未运行；待有效性门 | 真实能力基准、盲测、能力卡 |
| W02 | P0 | 草案，未运行；待共享测量门 | 向下信任、TAU、可撤销依赖 |
| W03 | P0 | 待W00/01 | 自主MRA、关系跨表示、再抽象 |
| W04 | P0 | 待合法固定池 | 功能价值、组合路由、全成本 |
| W05 | P1 | 待合法评价/查询 | 注意力证据、反例、双循环 |
| W06 | P1 | 待合法候选/评价 | 向上信任、探索、LAU |
| W07 | P1 | 待可测成长机制 | 连续批次、目标、新问题/表示 |
| W08 | P1 | 条件性 | T×M及探索协同，因子可区分 |
| W09 | P1 | 待可复现状态/能力 | 连续性、隔离CART再生 |
| W10 | P2 | 条件性 | 分叉融合、局部学习、分布式 |
| W11 | P2 | 条件性 | 冻结模型、外部复验、确认准备 |
| 正式确认E5 | P2 | 阻塞/未授权 | 外部独立审查、密封终评、功效与用户授权 |

## 上一阶段 · RA-DEV-001 科学机制验证

[完整任务书](experiments/EXP-003/RA-DEV-001-TASK.md)；已提交 [PR #6](https://github.com/Monesy696/TDSI/pull/6)，待审。[科学审查](experiments/EXP-003/RA-DEV-001-REVIEW.md)：发现隐藏表达式与计量缺陷，原结果保留，后续修复复验纳入 EXP-004/TIRP。先修复测量，再验证关系抽象；RA-2/3 独立进行，不叠加收益或以胜出作门槛。

| 模块 | 优先级 | 当前状态 | 验收门槛 |
| --- | --- | --- | --- |
| RA-0 研究完整性与修复 | P0 | 已提交，仍有驱动缺陷 | 域/版本限定，非法绑定负例，独立评价器实际调用，隔离与固定池哈希 |
| RA-1 关系抽象与迁移 | P0 | 已提交待审；证据不足 | 同源快照开/关，强平坦/精确库/普通关系基线，新结构与负迁移；独立任务族 |
| RA-2 功能性价值 | P1 | 已提交待审；需修复复验 | 固定库与候选池，配对边际搜索收益/正确性/全成本，MDL/随机/频率 |
| RA-3 主动反例 | P1 | 已提交待审；本构造等价标准方法 | 同候选、等查询与资源预算、风险-覆盖、标准主动学习对照 |
| 正式确认 | P2 | 阻塞，未授权 | 外部独立审查、密封集、主比较/效应阈值/风险、功效及固定样本量 |

## 上一阶段 · ACG 大任务（EXP-003-M1-DEV-003）

[完整执行任务书](experiments/EXP-003/ACG-DEV-003-TASK.md)；已获 [PR #5](https://github.com/Monesy696/TDSI/pull/5) 开发结果提交，等待审查。[总报告](https://github.com/Monesy696/TDSI/blob/660410f4058653f8a385721524a5c64497a79559/experiments/EXP-003/acg-dev003/FINAL-REPORT.md) · [主研究室审查](experiments/EXP-003/ACG-DEV-003-REVIEW.md)。开发验收不要求正面效果；按前置条件推进，缺条件记录阻塞并继续独立模块。

| 模块 | 优先级 | 当前状态 | 阶段门槛 |
| --- | --- | --- | --- |
| ACG-0 历史审计 | P0 | 已完成复跑，待审 | 固定源、原始数据、哈希、运行与词典可恢复 |
| ACG-1 冻结库干预 | P0 | 已完成开发，待审 | 二层调用、展开等价、顺序与候选池控制 |
| ACG-2 适用契约 | P0 | 已完成开发，待审 | 外部行为验证、参数/条件、反例与隔离 |
| ACG-3 动态路由 | P0 | 已完成开发，待审 | 同K、同库、同求解器，原语回退及完整开销 |
| ACG-4 价值/保留 | P1 | 已完成开发，LAU 阻塞 | 全生命周期成本、同容量、LAU 条件支线 |
| ACG-5 两域递归成长 | P1 | 已完成开发，待审 | 强外部基线、跨结构、连续批次、预算与反例 |
| ACG-6 信任协同 | P2 | 阻塞，未执行 | T/M 各自可区分及公平 2×2 因子开发；不可自封确认 |

专项 Agent 提交独立分支/PR、阶段报告、真实数据及可复现命令；已提交执行结果，不等于已验收或已确认。

## 已提交成果 · Submitted for review

**最新：** [PR #6](https://github.com/Monesy696/TDSI/pull/6) RA-DEV-001 开发交付；[审查](experiments/EXP-003/RA-DEV-001-REVIEW.md) · [报告](https://github.com/Monesy696/TDSI/blob/5b0558f035328523003099b2b219292497dede37/experiments/EXP-003/ra-dev001/FINAL-REPORT.md)。未确认自主抽象及全成本独立增量，修复复验纳入 [TIRP](experiments/EXP-004/MASTER-PLAN.md)。

**此前：** [PR #5](https://github.com/Monesy696/TDSI/pull/5) ACG 六模块开发完成、一模块阻塞；[审查](experiments/EXP-003/ACG-DEV-003-REVIEW.md)。下一任务 [RA-DEV-001](experiments/EXP-003/RA-DEV-001-TASK.md) 已发布。

**此前：** [PR #4](https://github.com/Monesy696/TDSI/pull/4) 提交 M1-DEV-002；[阶段审查](experiments/EXP-003/M1-DEV-002-REVIEW.md) · [报告](https://github.com/Monesy696/TDSI/blob/2432cadf133688f6ef9bfd42d607cab060908ae5/experiments/EXP-003/m1-dev002/REPORT.md)。自主形成可运行，独立迁移与成本优势未建立。下一任务 [ACG-DEV-003](experiments/EXP-003/ACG-DEV-003-TASK.md) 已发布。

**此前：** [PR #3](https://github.com/Monesy696/TDSI/pull/3) 提交 EXP-003 T1/T2/M1 开发结果；[主研究室审查](experiments/EXP-003/DEVELOPMENT-REVIEW.md) · [报告](https://github.com/Monesy696/TDSI/blob/aa62cd8250636dde488378fa728a292414f1ab44/experiments/EXP-003/DEVELOPMENT-REPORT.md)。下一任务 [M1-DEV-002](experiments/EXP-003/M1-DEV-002-TASK.md) 已发布待执行。

**此前：** [PR #2](https://github.com/Monesy696/TDSI/pull/2) 提交 DEV-002 开发结果与桌面原件溯源，实验分支 `490bb2be44ca10eadcc9fac63216ec693c88afb7`。见[主研究室审查](experiments/EXP-002/REVIEW-DEV-002.md)；仍未验收或启动确认性实验。

| 任务 | 状态 | 已提交的证据 | 验收门槛 |
| --- | --- | --- | --- |
| EXP-002-0（公开工程线） | 已提交待审 | [公开历史审计](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/audits/2026-11-29-version-reconciliation/REPORT.md)；20 种子复跑八份确定性文件一致 | 核对数据、运行身份和提交来源 |
| EXP-002-A-DEV-001（原 R1 开发阶段） | 已提交待审 | [开发报告](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/EXP-002/REPORT-DEVELOPMENT-001.md)；6,000 学习行、240 检查点 | 审查零效应、成本劣势、天花板及独立性，不作为确认实验 |

## 已发布并获执行提交 · Submitted

**[EXP-002-A-DEV-002](experiments/EXP-002/DEV-002-TASK.md)**：搜索效率、证据授权与成长区分力，已提交开发结果待审。主研究室 [DEV-001 审查](experiments/EXP-002/REVIEW-DEV-001.md)为任务依据。开发诊断不要求 TDSI 获胜，不解封确认集，不以大模型替代可区分的基线；桌面原件溯源并行。状态更新依据 main 入场 `888ef67ab6d0102154e0a8700976fb9d032943a5` 与实验室原报告提交。

## EXP-003 · 重新设计任务

[任务书](experiments/EXP-003/PROTOCOL-DRAFT.md) · [已执行的合成诊断报告](experiments/EXP-003/SMOKE-REPORT.md)

| 优先级 | 任务 | 状态 | 验收门槛 |
| --- | --- | --- | --- |
| P0 | EXP-003-SMOKE-001 | 合成诊断已执行、已登记 | 8 项断言、配对与结果汇总核对；不是确认实验 |
| P0 | EXP-003-T1/T2 | 首轮开发已提交待审 | 可撤销授权、风险与验证成本；确定性负对照、不确定/未知漂移；同信息强风险基线 |
| P0 | EXP-003-M1 | 首轮开发已提交待审 | 真实结构归纳、两层再抽象、未见结构族和强技能/常规抽象基线；全成本 |
| P0 | EXP-003-M1-DEV-002 | 开发结果已提交待审 | [自主抽象形成任务书](experiments/EXP-003/M1-DEV-002-TASK.md)；[结果审查](experiments/EXP-003/M1-DEV-002-REVIEW.md)，后续干预纳入 ACG |
| P0 | EXP-003-M1-DEV-003 / ACG | 开发结果已提交待审 | [七模块大任务](experiments/EXP-003/ACG-DEV-003-TASK.md)；阶段门槛见本页首表 |
| P1 | EXP-003-T3/M2 | 规划 | 向上信任、新表示及新问题独立外评 |
| P2 | EXP-003-G1 | 阻塞待单机制开发 | 2×2 因子、共同资源、独立终评与预注册 |

## EXP-002 历史任务与独立支线 · Next / blocked

| 优先级 | 任务 | 状态 | 下一交付物与依赖 |
| --- | --- | --- | --- |
| P0 | EXP-002-0（桌面工程线） | 已提交溯源待审 | [溯源报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DESKTOP-LINEAGE.md)；独立原件与历史已归档，主研究室尚未完整复核 |
| P0 | EXP-002-A-DEV-002 | 开发结果已提交待审 | [报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DEV-002-REPORT.md) · [审查](experiments/EXP-002/REVIEW-DEV-002.md)；下一主线 EXP-003 已发布 |
| P0 | EXP-002-A / EXP-001-R1 确认试验 | 阻塞 | 独立评审通过、密封任务、共同累计预算、正式样本量及分析协议冻结后才启动 |
| P1 | EXP-002-B 关联与稀疏检索 | 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md)；全库/等 K 随机/类型过滤/检索＋探索消融 |
| P1 | EXP-002-C 结构去重与递归抽象 | 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md)；语义等价、局部共性、原语展开及迁移成本 |
| P2 | EXP-002-D LAU 与保留探索 | 待开展 | [任务书](experiments/EXP-002/PROTOCOL-DRAFT.md)；有界存储、随机探索与延迟收益对照 |

## 已归档 · Recorded on main

| 记录 | 状态 | 入口 |
| --- | --- | --- |
| P0 合成算例 | 实测复算归档 | [结果登记](experiments/RESULTS.md) |
| EXP-001 公共 pilot | 真实试运行归档，非确认实验 | [原报告](core/results/pilot/REPORT.md) · [跨线总结](experiments/EXP-001-SYNTHESIS.md) |
| EXP-001 桌面交付记录 | 报告归档，原件映射未完成 | [跨线总结](experiments/EXP-001-SYNTHESIS.md) |
| EXP-002 任务 | 任务书已发布，开发结果另见待审区 | [协议草案](experiments/EXP-002/PROTOCOL-DRAFT.md) |

## 后续研究储备 · Backlog

| 方向 | 前置证据 | 开放问题 |
| --- | --- | --- |
| 冻结轻量模型、注意力与显式信任 | 集中式机制与公平基线可复现 | H1/H3/H4 |
| 完整 MRA 与问题空间 | 新任务族、表示生成和独立验收 | H2/H6 |
| 认知连续性、CART 与分叉融合 | 隔离副本、等预算再生、恢复对照 | H7 |
| 局部学习与分布式动态稀疏网络 | 版本、证据冲突、撤销传播、通信预算 | H5 |
| 非即时收益探索、自主目标、元创新 | 有界资源、独立成功标准与长期收益对照 | H8 |

这些是计划而非承诺的日期，也不是已取得的实验结果。[完整 H1–H8](theory/OPEN-QUESTIONS.md)

## 状态治理

任务书是方案，提交记录是运行事实，审查是证据判断；不要将三者合并。每次执行新增运行 ID、源码 SHA、配置、原始报告及失败记录；每次审查明确 accepted、需要修正或证据不足，并更新 CURRENT_STATE.md。若执行分支与 main 同时改变，必须先整合再发布。
