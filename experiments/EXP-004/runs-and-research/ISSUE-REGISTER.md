# W00 科学缺陷跟踪

旧 RA-DEV-001 原件、误差和不确定结论保留。S1–S4 正效应不得解释为自主抽象或净成本优势。

| 条目 | 本阶段确认 | 未闭合 |
|---|---|---|
| S1 候选来源 | GATE-001 同义生成式不改变实际候选和轨迹 | RA 两条真实工程链的重做 |
| S2 终评回流 | 小构造判错及违规查询；OS 文件与网络负控 | 只读能力接线、开发族隔离 |
| S3 累计预算与同源 | 两题累计预算逃逸负控通过 | 完整全成本、同源多臂真实比较 |
| S4 MDL 与价值 | 仍待冻结构念运行 | RA-2 修复复验 |
| S5 外推 | 未使用给定映射证明新表示 | 新载体/独立未见族 |

更新：GATE-002 的只读冻结能力在实跑路径接线且复跑一致。S4 编码/内联对照/全机会构念通过；真实 RA 效果复验仍未通过测量门（尚未运行）。新历史问题 W00-H1：RA-2 pilot run.mjs 的登记哈希未匹配；在取得匹配源内容前不称完整可追溯。W00-H2：RA-2 dev 仅有池哈希和选择 ID，缺完整定义，不据此逐条复原候选。原历史不覆盖。

- C02-ARTIFACT-01（P2，工程修复）：A01 日志超过原始 512 KiB，不能作证据；A02 限压缩 512 KiB、解压 2 MiB，有完整原件和复算。仍不能用三次执行冒充独立样本，也未完成 E3 语义族隔离。

- C05-CANONICAL-01：普通二次特征枚举次序与输出规范不一致，A01 终评拒绝；A02 排序同一组掩码，负控和独立复算通过。与结果选择无关。

- C07-REPLAY-PATH-01：重放首次启动路径错误，退出 2、求解器未运行；保留 stderr/空输出。仅移动同树到绝对路径后成功重放；数据和代码不变。

- C08-TRANSPORT-01：25 秒下载只收到 8,858,435 字节，未作为输入；一次有界重试校验通过。C08 共同分类器基准很弱，不外推可靠性，另保留时段与类/浓度分布混淆。

- C12: Version denial is not semantic freshness. Equal-closure fixtures with a trusted deletion falsify equivalence of Boolean state for revision. Multi-event and cycle validity untested. Analysis boundary correction documented, no learner rerun.

- C13: Workload-aware targeting may allocate early probes usefully but ends below flat on this fixed horizon. Authored wiring and public outcome-support heuristic limit inference. Reserve-only replay is descriptive, not an intervention. No retuning.

- C14: The periodic effect is conditional on authored order/deadline. No inference to all periodic schedules, future admission choices, or physical I/O savings; every recall child deserializes its whole archive.

- C15: Forecast reliability is specified by authored tables. Cue-only ceiling does not bound other future observables; not evidence for cue discovery or external calibration. No further tuning of this fixture.

- C16 phase-output loss at A01: aggregated stdout was empty after fixture validation failed late. Next controller should validate fixture sizes before learner launch and flush durable per-world checkpoints when practical. No A01 evidence claim.

- C17 is not an inability theorem for raw ternary induction. Prior source is reused, fresh context fits and audits are actual, and typing/alias checks preserve the limited contract.

- C18 assumes trusted locality and complete finite projection checks. Unknown scope, side effects, extrapolation and reinvestment were not tested.

- C19 truthful finite scope supplied; no external population, physical net savings or inaccurate scope inference. Broad schedule supports no incremental terminal gain.

- C20 [结构性负例](cycles/C20-imperfect-scope/CYCLE-REPORT.md)：匹配的干净和漏报环境对抽样策略不可区分，禁止把零观测差异当作未观测部分有效。外推条件包括可验证覆盖证书或明确降低可调用范围。

- C21 [局部不可识别](cycles/C21-typed-relations/CYCLE-REPORT.md)：别名需有合法的区分反例；上下文混合需新假说或拒答，不能从现有类中强选。

- C22 [可解释节省](cycles/C22-recursive-typed-view/CYCLE-REPORT.md)：有可验证旧知识时缩小搜索；不与未计整个历史成本的净用时混同。候选域不足时保留拒答。

- C23 [类外遗漏](cycles/C23-question-object/CYCLE-REPORT.md)：有限审核的同一答案不代表模型类覆盖真规律，输出能力可在外部合同上失败。

- C24 [教学覆盖](cycles/C24-catalog-transfer/CYCLE-REPORT.md)：保留艺人规则歧义；在新范围检验有限信息增益，不以多次随机抽标签替代目标。

- CL-DEV-001 [历史覆盖与未结项](cycles/CL-DEV-001-P0/CYCLE-REPORT.md)：范围是现时驱动正负控制，RA-1/2、MDL、同语义宏干预与独立下游仍待测。

- C25 [真实目录类外失败](cycles/C25-chinook-questions/CYCLE-REPORT.md)：通过两例也可仅选出不完整规则。

- [CL 范围边界](cycles/CL-DEV-001-CONTINUOUS/CYCLE-REPORT.md)：只在真实完整范围且变更少时省；环境明确不完整则安全全验，未覆盖假称完整或真实数据源。


## CL 证据费用边界

复查生成费用现已纳入一个工程对照，仍缺相同货币的下游新能力因果实验。共享全量对照是一次查询、两次替换，不是 SQLite 原生检查点最优界。 [证据和复现](cycles/CL-CERTIFICATE-ECONOMICS/CYCLE-REPORT.md)。


## G01 · 真实提交图

v0 旧终评仅覆盖正例，v1/v2 才有正反；训练与终评仅根锚点隔离，目标节点有重叠；无跨项目结论。 [报告](cycles/CL-GIT-PROVENANCE/CYCLE-REPORT.md)。


## Y01 · 有环结构与不确定性

四条可能边清单人为设计且封闭，不估计现实缺失率；静态导入不等于运行时依赖。 [报告](cycles/CL-CYCLIC-TRANSFER/CYCLE-REPORT.md)。


## D01 · 有界行动证据

目标效用与可操作原语是提供的；不把边删除当实际修复、长期能力或自主发明。 [报告](cycles/CL-DISCOVER-ACTION/CYCLE-REPORT.md)。


## F01 · 数据角色和真正失效的历史键

普通 UCC/包含对照同正确；历史时钟负控未影响本批复合终评，不因 3 个直接错误虚称复合全失败。 [报告](cycles/CL-FLIGHT-SCHEMA/CYCLE-REPORT.md)。


## I01 · 结构正确不保证语义绑定

键/版本字节不等于外部身份授权；F01 实际正确保留，I01 暴露另一类无法靠唯一性复查解决的边界。 [报告](cycles/CL-IDENTITY-BOUNDARY/CYCLE-REPORT.md)。


## CL 阶段复核

两个普通子任务合计自计约 248 ms，但外层读数只有 2–5 ms；历史物理读数必须限为部分。终评与逻辑配额不变。 [记录](review/CL-EVIDENCE-SYNTHESIS/REPORT.md)。
