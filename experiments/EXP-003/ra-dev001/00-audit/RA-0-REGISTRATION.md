# RA-0 · 预登记：方法学与实现修复的通过判据

2026-11-29。执行分支 `research/exp003-ra-dev001`，入场 main `40984dd`（任务书书写 `1f27c86`，开始时最新实际提交为 `40984dd`，按任务书"重新核对最新实际提交"采用后者）。本登记在核验运行前写定判据；RA-0 是测量基础设施验收，**不是假说检验，不以模型获胜为门槛**。

## 1. 范围与对应审查缺口

| 检查 | 对应 ACG 审查缺口 | 通过判据 |
| --- | --- | --- |
| 限定标识 | §2.5 跨域同名 D | 原语/抽象标识含域+名+语义版本+类型；仅名查找抛 `NAME_ONLY_FORBIDDEN`；跨域关系声明抛 `RELATION_DOMAIN`；两域 D 语义不同且不可互换 |
| 非法绑定 | §2.5 局部 null 混入行为表 | 缺失/多余/越界/类型/域不符参数全部显式抛错；行为表不含 null 行；验证管线任一步失败返回 `{ok:false,stage,code}` |
| 依赖与展开 | §2.5 DAG/依赖/展开界 | 环抛 `DEPENDENCY_CYCLE`；缺依赖抛 `MISSING_DEPENDENCY`；未声明依赖抛 `UNDECLARED_DEP`；超节点/深度界抛 `EXPANSION_LIMIT/DEPTH`；旧版本依赖失效 |
| 版本失效 | §2.1 语义版本管理 | 依赖版本 bump 后引用旧版本的缓存条目全部失效（dropped 计数≥1） |
| 独立评价器 | §2.2 validate 被忽略 | 评价器为独立进程（`evaluator-host.mjs`），持隐藏真值，用**另一语义实现**（布尔矩阵 `relsem-alt.mjs`，非公共对集解释器）；`validateCandidate` 必须实际调用它（无评价器→`NO_EVALUATOR` 失败）；全部调用写审计日志；hello 不泄漏任何对/目标 |
| 能拒绝的负例 | §2.2 只查正常运行 | 故意错误规则→equal=false；合法但不适用（跨域限定）→独立评价器拒绝；非法对世界→`EVAL_ERROR`；两套独立实现与手算小例一致 |
| 固定池/快照 | §2.3 池随轨迹漂移 | 池身份=内容 SHA-256（canonical JSON），非"同生成器+同种子"声明；篡改→`CONTAMINATION`；深冻结防写 |
| 资源计量 | §2.6 bits 冒充计算 | 每逻辑操作命名计价（`OP_COSTS` 表），未定义操作抛 `UNDEFINED_OP`；learning/probe/deploy 三账本分离；物理 CPU/墙钟/峰值 RSS 单独报告 |
| 硬预算中断 | §2.6 事后监测 | 超限在**越界前**抛 `BudgetInterrupt`；spent≤hardLimit；中断留痕 |
| 恢复 | §2.6 恢复不越界 | 检查点恢复携带已花费预算（不退款）；恢复后可再次被硬限中断 |
| 上轮核验 | 任务书 RA-0.5 | PR#5 头本地==远端==worktree；全部 manifest 代码哈希重算一致（ worlds.mjs 在 ACG-4 运行后被扩展的事实用"source 提交回退核验"显式记录）；冻结 original.jsonl.gz SHA-256 一致；冻结测试重跑通过；ACG-3 代表性复跑 summary+raw 全确定性字段逐位一致 |
| ACG-6 阻塞规则校正 | 审查 §2.6 | 见 RA-0-AUDIT.md §4：前置=因子可识别+评价/成本可信，**不要求正效应**；零/负效应可进公平 2×2 |

## 2. 测试与核验命令

```bash
cd experiments/EXP-003/ra-dev001
node tests/run-tests.mjs          # 22 项：正例+必须拒绝的负例
node 00-audit/verify-prev.mjs     # 上轮固定原件核验 + ACG-3 代表性复跑（~80 s）
```

通过=两脚本退出码 0 且输出 JSON 全 ok。任何负例测试"未能拒绝"即 RA-0 失败，停止依赖该测量的机制解释。

## 3. 诚实性声明

- 测试套件经过 3 轮调试（expand 不理解 l/r/c 节点形状；展开递归用顶层 deps 校验子层；跨域 base 需显式域限定）。调试修改的是**新基础设施代码**，不涉及任何实验结果数据；全部修改在本分支 git 历史可查。
- 独立评价器与公共解释器为**同作者不同算法实现**，按任务书口径只称"独立语义实现"，不冒充外部独立人员。
- 代表性复跑在 scratch 副本运行，不写固定原件 worktree。