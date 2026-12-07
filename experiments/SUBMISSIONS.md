# 实验成果与提交登记

[首页](../README.md) · [任务看板](../TASKS.md) · [正式结果账本](RESULTS.md) · [当前断点](../CURRENT_STATE.md)

## 最新核对 · EXP-005 公开因果复验已归档

[PR #7 固定审定包](https://github.com/Monesy696/TDSI/blob/74d1a431fbc9b9bac84ecac12febdb8dc83a7687/experiments/EXP-004/runs-and-research/causal-preflight/FINAL-ADJUDICATION.md) 已收录 Wiki-Vote 和 GrQc 实跑、独立复算及恢复副本控制。每批 7/8 复查反转、2/8 证书与下游结果变化；W1 相对 ADAPT 7 平 1 负，LAU 索引同动作。两批开发作业完成，建议暂不冻结主实验。复核细节见[盘点](../docs/reports/2026-12-07-tdsi-review-and-small-model.md)。

## 历史开发进展 · EXP-005 依赖因果预检

[PR #7](https://github.com/Monesy696/TDSI/pull/7) 固定提交 `1cf96429d75469f7f9adee86610dc6fb01bd54b6` 的 [开发预检](https://github.com/Monesy696/TDSI/blob/1cf96429d75469f7f9adee86610dc6fb01bd54b6/experiments/EXP-004/runs-and-research/stage-2-dev/PREFLIGHT-REPORT.md) 报告 A1 反转 12/24、净增长 24/24 平局，B1 注入负控 4/4 候选落后。复查结果尚未传递至后续取证；LAU 索引和普通扫描选相同菜单。[EXP-005 依赖因果预检长任务](EXP-004/EXP-005-CAUSAL-PREFLIGHT-TASK.md)已发布，等待新公开任务族实跑、复算与冻结建议。

## 此前开发进展 · M02 与 CL-DELAYED-EVIDENCE

[PR #7](https://github.com/Monesy696/TDSI/pull/7) 固定执行点 `dcfd6471924d2fbac7da358f401fe8233fbd8124`。[M02](https://github.com/Monesy696/TDSI/blob/dcfd6471924d2fbac7da358f401fe8233fbd8124/experiments/EXP-004/runs-and-research/cycles/CL-SHARED-OBSERVATION/CYCLE-REPORT.md) 同一实际扣款账本，候选和普通增量各 6 项新增，累计各 38 条记录。全量复查 4 项，累计 78 条。各组旧任务 216/216。证据限于有限 E2。[延迟与互补证据任务](EXP-004/DELAYED-EVIDENCE-TASK.md)已发布，待按同预算预登记、执行及复验。

## 此前进行中研究 · EXP-004 C10–C24

[PR #7](https://github.com/Monesy696/TDSI/pull/7) · [固定进度](https://github.com/Monesy696/TDSI/blob/bf301db5dea8bc3e172f73a40085f01240464a93/experiments/EXP-004/runs-and-research/PROGRESS.md) · [EXP-004-CL-DEV-001 任务](EXP-004/CONTINUOUS-LEARNING-TASK.md)。有限 E2：C19 稀疏变更时，复查节余支持新目标 24/32，普通增量同结果。C20 漏报反例产生错误。C22 调用真实下层关系，普通融合同覆盖。C24 播放列表 250/250（8 正例），艺人歧义 400 次拒答。新任务已发布，待运行。W00/W01 整链与正式确认尚未通过。

## 此前进行中研究 · EXP-004 C09

[PR #7](https://github.com/Monesy696/TDSI/pull/7) · [固定进度](https://github.com/Monesy696/TDSI/blob/513871386b99a6be6b65b1ee53b4adcec5b3a3cb/experiments/EXP-004/runs-and-research/PROGRESS.md) · [规模审查](EXP-004/C09-SCALE-REVIEW.md)。C09为E2受控合成连续积累：27→51→88/128，普通SCC等价；无分组76。三批共享原始边状态而非持久学习抽象，未测真实授信资源转移。未独立重跑，不合并。

## 此前进行中研究 · EXP-004 C02–C08

[PR #7](https://github.com/Monesy696/TDSI/pull/7) · [固定进度](https://github.com/Monesy696/TDSI/blob/24855659a970ec177b7ea5933ddc453218aba022/experiments/EXP-004/runs-and-research/PROGRESS.md) · [概念纠偏](EXP-004/C02-C08-CONCEPT-REVIEW.md)。C02–C06有限合成能力/信任/探索诊断，C07/C08真实公开测量锚点。普通强方法仍能解释或优于候选；C05重复重建口径敏感性、C08高基础错误率与模拟复查边界保留。无完整成长净增益或确认证据，继续自主研究，不合并草稿。

## 此前进行中研究 · EXP-004 W00/C01

[PR #7](https://github.com/Monesy696/TDSI/pull/7) · [固定进度](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/PROGRESS.md) · [主研究室阶段检查](EXP-004/W00-C01-PROGRESS-REVIEW.md)。部分测量构念实跑、历史复核及自主C01实验；同槽命名与内联一致，前置/后置交换歧义对错，含获取成本不优于平坦。本轮仅E1固定合成诊断，RA真实新族复验及W01/W02仍未运行，E5未授权；不合并草稿。

## EXP-004 / TIRP 总任务

[综合机制验证与自生长研究](EXP-004/MASTER-PLAN.md) · [机制矩阵](EXP-004/MECHANISM-MATRIX.md) · [完整性协议](EXP-004/INTEGRITY-PROTOCOL.md) · [初始账本](EXP-004/MECHANISM-LEDGER.json)。12个工作包覆盖H1–H8/Q1–Q4，优先修复RA科学缺陷、真实能力、信任/MRA及价值，后续探索/LAU/新问题/协同/连续性/CART/分布式/冻结模型按门槛执行。用户将交接小荔枝；已获进行中研究提交，见上方；正式确认仍未授权。

## 最新实验 · RA-DEV-001 提交待审

[PR #6](https://github.com/Monesy696/TDSI/pull/6) · [固定总报告](https://github.com/Monesy696/TDSI/blob/5b0558f035328523003099b2b219292497dede37/experiments/EXP-003/ra-dev001/FINAL-REPORT.md) · [主研究室科学审查](EXP-003/RA-DEV-001-REVIEW.md)。RA-1主覆盖+6.94pp区间跨0；RA-2共享池87/96 vs71/96、未来代理量比0.578；RA-3与标准信息增益48行相同。源码显示候选池含隐藏生成式、普通目标有全域教师反馈、累计计量及MDL有缺口，保留数值但限制证据解释，正式确认阻塞。

## RA-DEV-001 历史任务

[多维关系抽象、跨表示迁移与功能性价值](EXP-003/RA-DEV-001-TASK.md) 已发布。修复 ACG 评价/域语义/固定池问题，独立检验共享关系迁移、边际搜索价值与主动反例；主比较、建议效应与风险边界、抽样/停止规则需在正式确认前冻结。已提交开发结果，见上方；不提高证据等级。

## 最新实验 · ACG-DEV-003 提交待审

[PR #5](https://github.com/Monesy696/TDSI/pull/5) · [固定总报告](https://github.com/Monesy696/TDSI/blob/660410f4058653f8a385721524a5c64497a79559/experiments/EXP-003/acg-dev003/FINAL-REPORT.md) · [主研究室审查](EXP-003/ACG-DEV-003-REVIEW.md)。六模块执行、一模块阻塞；432历史复跑确定性零差异，冻结库五策略留出通过集合均72/228；第二域精确库优于递归，训练代理成本与真实部署成本区分。适用性人工歧义测试、价值规则失效与LAU阻塞、无共享表示的跨域限制及全部偏离保留。正式确认未运行。

## ACG-DEV-003 历史任务

[自主抽象成长闭环大任务](EXP-003/ACG-DEV-003-TASK.md) 已发布：复现审计、冻结干预、适用契约、关联路由、长期价值、第二域成长与条件性信任协同。用户将任务转交独立执行 Agent；已提交 ACG 开发结果，见上方；无确认性数据。

## 最新实验 · M1-DEV-002 开发提交待审

[PR #4](https://github.com/Monesy696/TDSI/pull/4) · [固定报告](https://github.com/Monesy696/TDSI/blob/2432cadf133688f6ef9bfd42d607cab060908ae5/experiments/EXP-003/m1-dev002/REPORT.md) · [主研究室审查](EXP-003/M1-DEV-002-REVIEW.md)。432/432运行、12/12种子自主形成二层共33个；R1 720k留出72/228（结构族0/60），A 260k逐种子通过相同集合且训练代理量更少。6次二层调用均在开发诊断，留出未直接使用。开发证据非确认，原始数据及负面结果保留。

## EXP-003 首轮开发提交待审

[PR #3](https://github.com/Monesy696/TDSI/pull/3) · [固定开发报告](https://github.com/Monesy696/TDSI/blob/aa62cd8250636dde488378fa728a292414f1ab44/experiments/EXP-003/DEVELOPMENT-REPORT.md) · [主研究室审查](EXP-003/DEVELOPMENT-REVIEW.md)。T 7,040、M 432 运行，6 项测试通过；SMOKE-001 Node 复跑一致。T2 突变高上限下有效率提高、实际资源增加，低上限劣势；M1 二层缩短高层计划，自发现二层失败，强逆推基线满覆盖且成本低。仅开发证据，正式确认未启动。

## M1-DEV-002 历史任务

[自主抽象形成与递归生长](EXP-003/M1-DEV-002-TASK.md) 已获实验室开发结果提交；见上方最新审查。首轮 M1 自发现 0/12 二层形成及平坦逆推反例保持可查；固定信任与评价规则，分离候选生成、结构选择、递归再抽象及实际成本。

## EXP-003-SMOKE-001 主研究室合成诊断

[登记](EXP-003/SMOKE-REGISTRATION.md) · [实际结果](EXP-003/SMOKE-RESULTS.json) · [报告](EXP-003/SMOKE-REPORT.md) · [新任务](EXP-003/PROTOCOL-DRAFT.md)。672 策略运行、403,200 次合成决策、8 项断言。隐藏漂移中双时标候选相对情境 EWMA 模拟损失 −134、模拟资源 +143.21、总效用成本 +9.21；未支持跨环境稳定优势。参数化抽象在构造的结构化目标中缩短高层表示；完整平坦原语深度4也能覆盖全部57目标，未测盲求解或开放生长。无独立终评，不与 EXP-001/002 的工作量或任务数量直接合并。

## A. 主分支已归档成果

| 编号 / 身份 | 主要结果 | 可复核入口 |
| --- | --- | --- |
| P0 合成算例 | 固定规划深度的仿射函数族 11→18；不是开放问题空间的证据 | [原始复算](RESULTS.md) · [代码](../prototype/verify_4_0.py) |
| EXP-001 · 公开历史 v0.1.1 pilot | 20 配对种子，3,200 学习任务；D 647/800，C 642/800；最终探测均 6/12；D 代理开销约低 2%，所有组高阶保留模板失败 | [报告](../core/results/pilot/REPORT.md) · [原始数据](../core/results/pilot/tasks.csv) · [复现指南](../docs/REPRODUCE.md) |
| EXP-001 · 独立桌面 v0.1.0 报告 | 5,120 回合，53 测试；D 成功率较 C +0.86 个百分点，校准开销 −15.04%，总工作量 +9.31%。原件与 Git 映射待核对 | [跨线总结](EXP-001-SYNTHESIS.md) |

公开 Git 的历史 v0.1.0 是另一份 3,200 行/8 测试初版，并不等同桌面报告。各线的配置、统计口径与成本定义禁止混合。

## B. 实验室已提交 · 待主研究室审查

**EXP-002-A / EXP-001-R1 首轮开发试跑**（非密封确认实验）

[PR #1](https://github.com/Monesy696/TDSI/pull/1) · [报告固定版本](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/EXP-002/REPORT-DEVELOPMENT-001.md) · [真实 CI 运行](https://github.com/Monesy696/TDSI/actions/runs/46232219637) · [原始运行清单](https://github.com/Monesy696/TDSI/blob/be49bc751fd44549c8314c11b42324b1cb1e08ad/experiments/EXP-002/results/development-46232219637-1/run-manifest.json)

| 对照组 | 完成 / 1000 | 最终迁移覆盖 | 平均学习逻辑工作量 |
| --- | ---: | ---: | ---: |
| flat 平坦搜索 | 843 | 74.375% | 86,354.2 |
| global 全局复核 | 810 | 62.500% | 108,588.8 |
| cache 强选择性缓存 | 810 | 62.500% | 108,524.1 |
| dynamic 动态授权 | 810 | 62.500% | 114,492.1 |
| dynamic_no_gate | 810 | 62.500% | 116,246.1 |
| dynamic_no_transfer | 810 | 62.500% | 114,703.0 |

10 配对开发种子 × 6 组 × 100 批 = 6,000 学习行，240 检查点。dynamic 对 cache 完成数和覆盖完全持平，平均代理成本 **+5.50%**。平坦搜索在本设置更好；冷启动迁移覆盖已高达 **99.375%**，任务缺乏成长区分力。实际累计成本并未严格匹配，终评尚未独立设计/密封。代理逻辑单位不是 FLOPs 或实际 CPU 时间。当前数据**不支持这一设置下的动态授权增量优势**，也不能直接判定全部 TDSI 理论失效。

来源提交：`be49bc751fd44549c8314c11b42324b1cb1e08ad`；原始运行源码先登记于 `837c7c454c0f2ed619864fcf43c021bf081d540b`；结果归档 `110df39c5f5b2ec9ba867272d4884ce1d8ad3be1`。实验室报告称公开 pilot 八份确定性文件复跑一致，262 文件保存原始字节及 SHA-256；本次门户只读取报告和提交，不冒认重新运行或独立验证全部原始数据。

## DEV-002 新提交 · 待审

[PR #2](https://github.com/Monesy696/TDSI/pull/2) · [DEV-002 固定报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DEV-002-REPORT.md) · [桌面溯源报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DESKTOP-LINEAGE.md)。10 配对种子、9 组、630 隔离运行；静态冷启动 19%，64k 共同预算相关检索组 23%、全库枚举组 6.5%、平坦 19%。检索覆盖主效应 +16.5 个百分点、授权主效应 0。桌面 5,120 条独立任务与四原始提交的归档证据已提交。见[主研究室设计审查](EXP-002/REVIEW-DEV-002.md)，不等同重跑或独立终评；PR 保持待审。

## 主研究室审查与下一阶段

[DEV-001 阶段性审查](EXP-002/REVIEW-DEV-001.md)基于固定提交的报告与汇总、开发登记和独立复算，不冒认重跑或完整审核。下一任务 [DEV-002](EXP-002/DEV-002-TASK.md) 已发布并获 PR #2 开发结果；PR #1 仍待审，正式确认性实验尚未启动。保留所有不利结果。

## C. 尚未提交／未完成

正式确认性 R1 未运行；B/C/D 尚未启动；完整 MRA、冻结语言模型、自主目标、认知连续性完整检验、CART 和分布式网络仍待实验。见[任务看板](../TASKS.md)。

## 提交记录规范

每个新结果保持任务 ID、运行 ID、源码 SHA、配置和数据身份、种子、预算与资源计量、独立判定、原始输出、失败、统计限制与报告。分支报告使用固定提交链接；合并后更新 main 的结果账本和当前断点，不改写历史原件。研究者可从此页回到[档案规范](../archive/STANDARD.md)及[开放问题](../OPEN_QUESTIONS.md)。
