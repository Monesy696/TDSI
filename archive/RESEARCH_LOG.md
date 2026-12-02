# 研究交接日志

本页是阶段性研究摘要，不替代原始对话或实验数据。当前状态以 [CURRENT_STATE.md](../CURRENT_STATE.md) 与真实 Git 提交为准。原始对话见[逐轮索引](TRANSCRIPTS.md)。

| 日期 | 事项 | 记录与交接 |
| --- | --- | --- |
| 2026-11-28 至 11-29 | 理论 4.0 检查点与 4.1–4.3 演化 | [思想发展](../IDEA_HISTORY.md)、[版本链](../versions/README.md)、[来源](../sources/README.md) |
| 2026-11-29 | 第一代工程与公开 pilot | [公开结果](../experiments/RESULTS.md)，另保留桌面交付线 |
| 2026-11-29 | EXP-001 跨线归档 | `586971cf6dd5f05526431c50dc9d35fb1be34be7`；[总结](../experiments/EXP-001-SYNTHESIS.md) |
| 2026-11-29 | EXP-002 任务发布 | `05fada7453461bd6295995ea861d66aa71992efb`；[任务书](../experiments/EXP-002/PROTOCOL-DRAFT.md) |
| 2026-11-29 | 统一断点与展示 v2 | `965af580f359c1bd8d61c201da3ff57112236e9e`、`2b7170f886b5dc0e9fecf590cfbe91ef10a0eded` |
| 2026-11-29 | 实验室首轮开发成果提交 | [PR #1](https://github.com/Monesy696/TDSI/pull/1)，`be49bc751fd44549c8314c11b42324b1cb1e08ad`；[报告](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/EXP-002/REPORT-DEVELOPMENT-001.md)，提交待审，不是确认性结果 |
| 2026-11-29 | Research Hub v3 档案与门户重构 | 增加首屏机制图、路线图、任务看板、成果登记、5 份来源的逐条索引、16 张思想卡及标准。未改写实验数据或已生成理论全景；未补造缺失的助手全文 |

| 2026-11-29 | Research Hub v4 视觉化理论导览 | 用户希望首页滚动时直观理解理论，而非以研究目录和表格为主。新增 24 份独立 SVG 图源；中英文各嵌入 14 图，原始思想、旧档案、实验成果和待审身份保留。[图源](../docs/assets/visual-v4/README.md) · [设计记录](../docs/design/RESEARCH-HUB-V4.md) |

| 2026-11-29 | DEV-001 阶段性审查、DEV-002 发布及 v5 规划 | 固定实验提交 `be49bc751fd44549c8314c11b42324b1cb1e08ad`；[审查](../experiments/EXP-002/REVIEW-DEV-001.md)、[新任务](../experiments/EXP-002/DEV-002-TASK.md)。保留 v4 样式，[研究中心版式规划](../docs/design/RESEARCH-CENTER-V5.md)未部署。无新实验执行或理论版本升级。 |

| 2026-11-29 | DEV-002 结果及实验设计审查 | 固定实验室提交 `490bb2be44ca10eadcc9fac63216ec693c88afb7`，[PR #2](https://github.com/Monesy696/TDSI/pull/2)；[设计审查](../experiments/EXP-002/REVIEW-DEV-002.md)记录检索主效应、授权零效应、源码范围和候选下一步。未重跑、未合并、未发布新执行任务。 |

| 2026-11-29 | EXP-003 重新设计与最小合成验证 | 用户要求重新设计并验证；源码冻结 `d319160e706d403ad329258c1c53ddd406a368d6`，实跑结果 `8514fc1bb6a73be161a6a1e69ffd69e4b988ecc1`；[报告](../experiments/EXP-003/SMOKE-REPORT.md) · [新任务](../experiments/EXP-003/PROTOCOL-DRAFT.md)。8 断言通过、负效应保留，非确认结果。 |

| 2026-11-29 | EXP-003 首轮开发进展与审查 | 实验室 `aa62cd8250636dde488378fa728a292414f1ab44`，[PR #3](https://github.com/Monesy696/TDSI/pull/3)；[审查](../experiments/EXP-003/DEVELOPMENT-REVIEW.md)记录 T2 权衡、M1 自发现失败及候选修正。未重跑、未合并、未发布下一任务。 |

| 2026-11-29 | M1-DEV-002 自主抽象形成任务发布 | 用户决定深入研究抽象形成；基于首轮 M1 的 12/12 共享轨迹与 0/12 自发现结果，发布[任务书](../experiments/EXP-003/M1-DEV-002-TASK.md)。不改历史，不运行新实验，不合并待审 PR。 |

| 2026-11-29 | M1-DEV-002 最新结果审查 | 实验室 `2432cadf133688f6ef9bfd42d607cab060908ae5`，[PR #4](https://github.com/Monesy696/TDSI/pull/4)；[审查](../experiments/EXP-003/M1-DEV-002-REVIEW.md)登记形成、调用、留出与成本的证据边界，未重跑、未合并或发布新任务。 |

| 2026-11-29 | ACG-DEV-003 大任务发布 | 用户要求交另一 Agent；[七模块任务](../experiments/EXP-003/ACG-DEV-003-TASK.md)以 PR #4 与 `4e76ba5839616f71c5962f9b7424802cf6b4829c` 为入场依据。模块依赖、资源、科学验收和独立分支交付已明确。仅发布任务，未实际派发、执行或合并旧 PR。 |

| 2026-11-29 | ACG-DEV-003 阶段性审查 | 专项 Agent `660410f4058653f8a385721524a5c64497a79559`，[PR #5](https://github.com/Monesy696/TDSI/pull/5)；[审查](../experiments/EXP-003/ACG-DEV-003-REVIEW.md)登记复现、各模块负面与边界、候选问题。未独立重跑全部实验，未合并或发布新任务。 |

| 2026-11-29 | RA-DEV-001 科学研究任务发布 | 用户要求“继续发布更科学的任务”；[任务书](../experiments/EXP-003/RA-DEV-001-TASK.md)以 main `1f27c868dbc85f3a1bd90154ffa0f27107491c4b` 和 ACG 固定报告 `660410f4058653f8a385721524a5c64497a79559` 为依据。新主比较、固定池/主动查询、功效及外部确认门槛；未执行新实验或合并旧 PR。 |

| 2026-11-29 | RA-DEV-001 科学审查 | 实验室 `5b0558f035328523003099b2b219292497dede37`，[PR #6](https://github.com/Monesy696/TDSI/pull/6)；[审查](../experiments/EXP-003/RA-DEV-001-REVIEW.md)核对数值及源码证据，限制自主归纳和全成本解释；未重跑全部、未合并、未发布新任务。 |

| 2026-11-29 | EXP-004/TIRP 综合研究总计划 | 用户要求由小荔枝持续验证大多数机制并探索真实能力/信任/抽象；[总计划](../experiments/EXP-004/MASTER-PLAN.md)、[机制矩阵](../experiments/EXP-004/MECHANISM-MATRIX.md)及[自查协议](../experiments/EXP-004/INTEGRITY-PROTOCOL.md)，入场 main `8d9a58d81e387d3e983f107894d04f932ec271c2`、RA实验室 `5b0558f035328523003099b2b219292497dede37`。仅发布，未派发或执行；旧PR保留。 |

今后每条日志附研究问题、决定、证据、遗留问题、任务及真实提交，不使用假造历史日期。

## 2026-11-29 · EXP-004 自主研究补充

用户要求专项 Agent 自己理解理论、研究、实验、验证和迭代。发布 [自主研究协议](../experiments/EXP-004/AUTONOMOUS-RESEARCH.md)，同步总计划、完整性协议、机制矩阵和研究断点。新增自主理论理解、竞争假说账本、研究队列、真实检查点及每轮验证/纠错记录要求。原始理论、历史实验、资源授权与正式确认限制不变。本轮只发布研究流程；没有实际启动小荔枝或新增实验数据。

## 2026-11-29 · EXP-004 W00/C01 进度检查

用户询问最新进度及是否需追加提示。核对实验分支 `074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15`、PR #7、概念图、队列、状态、报告及C01源码/复算。已见真实构念和自选假说，尚无真实新族复验或信任效果，保留负证据，不改变总授权或发布新工作包。[阶段检查](../experiments/EXP-004/W00-C01-PROGRESS-REVIEW.md)。未独立复跑全部实验、未合并PR。

## 2026-11-30 · EXP-004 C02–C08 概念复查

用户询问最新进展并要求纠正方向/概念；重试时执行分支已至 `24855659a970ec177b7ea5933ddc453218aba022`。核对报告、登记、机器复算、关键学习器源码和原始思想；记录C02–C08局部证据、普通方法反例及现实数据边界，建议连续成长主线而非孤立风险/缓存研究。主研究室未独立复跑、未获取全部外部原件、未合并或发布新固定任务。[审查](../experiments/EXP-004/C02-C08-CONCEPT-REVIEW.md)。

## 2026-11-30 · EXP-004 C09尺度审查

用户询问当前研究及扩大规模/复杂度。核对执行分支 `513871386b99a6be6b65b1ee53b4adcec5b3a3cb`、C09登记、源码、复算、状态与ARC输入预检。记录连续积累、SCC等价、原始边持久/分组重算与下一队列，建议渐进结构扩展；未独立复跑、未改变权限或合并PR。[审查](../experiments/EXP-004/C09-SCALE-REVIEW.md)。

## 2026-11-30 · EXP-004 持续能力学习任务发布

用户要求把方向审查转为库内任务，并自行转交小荔枝。基于 main `a47831495bfb14774e5e14147227c56136b41bea` 与实验室 `bf301db5dea8bc3e172f73a40085f01240464a93`（C24）发布 [EXP-004-CL-DEV-001 任务书](../experiments/EXP-004/CONTINUOUS-LEARNING-TASK.md)。先贯通 W00/W01，再在共同环境测已验能力怎样支撑进一步学习及变更后保持。Chinook 主动辨别安排一轮独立诊断。主研究室核对了关键报告、源码及归档复算，并用 C24 冻结投影预检候选区分力。持续学习主实验待执行，PR #7 保持开发草稿状态。

## 2026-11-30 · 延迟与互补证据任务发布

用户要求在库内发布可执行设计，并自行交给小荔枝。根据 main `bd67a53b3eca75a4d50f5beb33e3b66115c4f3fe` 和实验室 `dcfd6471924d2fbac7da358f401fe8233fbd8124` 的 [M02](https://github.com/Monesy696/TDSI/blob/dcfd6471924d2fbac7da358f401fe8233fbd8124/experiments/EXP-004/runs-and-research/cycles/CL-SHARED-OBSERVATION/CYCLE-REPORT.md)，发布 [CL-DELAYED-EVIDENCE](../experiments/EXP-004/DELAYED-EVIDENCE-TASK.md)。任务固定候选组合评分、LAU 留存唤醒及有界预留，普通多步规划拥有同信息、同动作和同总预算。两期可手算控制、强对照、弃用索引消融、独立族复验及停止条件已写入。等待执行者运行，PR #7 为开发草稿。

## 2026-12-03 · EXP-005 依赖因果预检长任务发布

用户要求发布下一阶段长任务并让小荔枝每 15 分钟监视与续跑。基于 main `42a7717dc8f18a3ee9dc82605b317c7cbe73fd93` 及实验室 `1cf96429d75469f7f9adee86610dc6fb01bd54b6` 的 [A1/B1 预检](https://github.com/Monesy696/TDSI/blob/1cf96429d75469f7f9adee86610dc6fb01bd54b6/experiments/EXP-004/runs-and-research/stage-2-dev/PREFLIGHT-REPORT.md)，发布 [EXP-005 依赖因果预检与连续执行](../experiments/EXP-004/EXP-005-CAUSAL-PREFLIGHT-TASK.md)。开发批按任务预设前置条件续跑；统计与停止边界、恢复记录、独立终评和主实验冻结审定分列。本提交只发布任务书，开发作业及监视由执行者实际启动。
