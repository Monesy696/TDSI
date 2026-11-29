# DEV-002 主研究室审查：实验构念与信任机制覆盖

2026-11-29。入场 main 36a2baaca5da5e6fa3f389839455f8e20b430754；实验室提交 490bb2be44ca10eadcc9fac63216ec693c88afb7，PR #2 尚待合并审查。本审查读取开发报告、登记、汇总、配对效应及冻结源码 engine.py/world.py/run.py/analysis.py/test_dev002.py；未重跑 630 个子进程、未逐字节独立核对全部原始数据或签署外部审查。

[实验室报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DEV-002-REPORT.md) · [原始汇总](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/dev002-runs/run-46239493799-1/summary.json) · [配对差值](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/dev002-runs/run-46239493799-1/paired.json) · [冻结源码](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/engine.py) · [PR #2](https://github.com/Monesy696/TDSI/pull/2)。

## 1. 真实开发结果

10 个配对种子、9 组、630 次隔离运行全部完成。冷启动迁移覆盖 19%（DEV-001 不同任务环境为 99.375%），改善了天花板，但不能跨环境比较算法收益。静态共同预算 64,000 下 F=19%、C-E/T-E=6.5%、C-R/T-R=23%、C-R-sort=24%。检索因素主效应 +16.5 个百分点，是相对于全库枚举，而非 F；C-R/T-R 相对于 F 仅 +4 个百分点。十个配对种子的授权覆盖主效应均为 0。C-R/T-R 平均净新增均 3.6（新增 7.1、遗忘 3.5），包含 discovery、validation、transfer 三个集合，不是新增 3.6 个未知任务族。固定 100 题静态 C-R/T-R 均 26%，逻辑工作量 112071.4/115064.9；公告漂移后均 16%，T-R 多 1647.4 代理单位，T-E 比 C-E 低 2 个百分点。逻辑单位不是 FLOPs 或实测运行时间。

桌面独立工程线：[溯源报告](https://github.com/Monesy696/TDSI/blob/490bb2be44ca10eadcc9fac63216ec693c88afb7/experiments/EXP-002/DESKTOP-LINEAGE.md)登记四个原始提交与 ZIP/bundle、228 文件、5120 任务及冻结/交付版 52/53 项实跑测试；独立引用 [archive/desktop-core-v0.1.0](https://github.com/Monesy696/TDSI/tree/archive/desktop-core-v0.1.0)。实验室已提交溯源证据，待主线审查；不混合两条工程线，也不声称历史主实验本轮重跑。

## 2. 源码发现与解释

1. [world.py](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/world.py#L7-L36) 固定 9 个状态、5 个确定性置换原语、最大展开深度 7；发现/迁移共享 motifs、同一 DSL，按种子内全域静态语义去重。每题六个确定性输入输出样例（四拟合、二验证）；全域 oracle 在学习外。公告漂移改变原语 0，两组均能获版本信息。该世界适合程序宏和检索诊断，不代表一般问题空间扩张；强缓存本来就是合理强基线。
2. [engine.py 72–83](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/engine.py#L72-L83) 与 [135–145](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/engine.py#L135-L145)：新增节点通过样例即 active=True；动态组在缓存的版本/失效检查上增加祖先门控、每 20 题的周期复查及 calibration_calls 计费。未见独立的上下文成功概率估计、证据不确定性更新、风险成本权衡或按信任决定直接执行/复核/探索的策略。同一静态确定性程序反复验证同一 anchors 不会产生新可靠性信息。因此静态零覆盖增量具有机制上的解释：当前授权规则在这一条件下几乎退化为缓存加额外检查。零效应是真实负面证据，不得以设计缺陷抹去；也不等于完整信任概念必然无效。
3. [engine.py 89–114](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/engine.py#L89-L114)：检索以本题前两个样例匹配评分，从可用宏取 top3 加一个探索位。收益混合任务相关评分、候选数量与枚举次序。必须增加等 K 随机、等 K 仅类型/简单结构、同 K 相关检索等对照，所有适用组共享去重/排序；不能把候选缩减的收益称为 MRA 或信任的独有收益。
4. [analysis.py 33–38](https://github.com/Monesy696/TDSI/blob/38283d110c94166d12466ed2fac4a88f23fc420e/experiments/EXP-002/dev002/analysis.py#L33-L38)：净增集合包含三类任务；宏库造成固定预算下原有任务失解不等于内部知识被擦除。共同上限接近同实际代理消耗，但各组处理不同任务前缀；评估的是端到端预算效率，仍需固定暴露、匹配评估资源、硬限制和成本权重敏感性并列。未冻结独立结构族、终评和样本量。

## 3. 候选下一步（待用户研究决定，不是新实验任务发布）

- T1 确定性负对照：保留可完全验证的契约环境。若强缓存已经足够，信任策略应允许降低或关闭额外复核；测同等准确率下全成本。保留 DEV-001/002 的全部原件及反例。
- T2 信任辨别实验：在同样候选和表示下设计有独立、相关、过期/分布变化证据、不同失败损失、验证费用和未公告漂移的可控环境，先冻结任务生成与风险规则。比较验证每次、固定审计、强缓存/依赖、普通置信度与风险阈值、候选动态上下文授权；所有组可使用同样的证据/检测及反馈。实现可撤销的直接调用/复核/回退/探索选择而非单纯多加周期检查。分别测可靠性校准、错误授权、错误拒绝、检测延迟、风险损失、预算和新增/遗忘；显式动态机制相对强基线无增量仍可否定当前实现的价值。
- MRA 独立实验：任务族共享可复用结构，同时保留组合、跨类型/表示及新任务族。对比平坦搜索、等深度强技能库、结构抽象/子程序学习与递归再抽象，分离执行和选择成本；允许全部组以相同底层能力和预算获得合法表示，不以 TDSI 专属捷径制造优势。先测可验证的能力增长，再研究自主生成新问题、LAU、CART、分布式，不混称全部已实现。

本次理论建议：信任不应被等同于每次调用都增加验证；它是根据证据、条件与风险分配可撤销依赖权限，在确定性已证契约中可能退化为简单授权，在不确定环境中才需检验主动审查/撤销的价值。研究选择是待审的工程具体化，不改写用户原始理论或升级 4.0 检查点。正式 R1 暂不启动，下一执行任务待明确发布。