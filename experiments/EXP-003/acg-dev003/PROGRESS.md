# ACG-DEV-003 · 执行进度

**分支：** `research/exp003-acg-dev003` · **入场 main：** `756356189affe67a0e51602d9c493047427df56c` · **执行日期：** 2026-11-29 · **环境：** Linux x64 云主机，Node v22.23.4，2 vCPU / 4 GB，无付费算力。

| 模块 | 状态 | 运行编号 | 报告 | 一句话结论 |
| --- | --- | --- | --- | --- |
| ACG-0 历史复现审计 | 完成 | rerun-full（432/432）+ smoke 复跑 | [ACG-0-AUDIT.md](acg-0/ACG-0-AUDIT.md) | 归档全部确定性字段 0 差异；ACG-1 不阻塞 |
| ACG-1 二层因果干预 | 完成 | acg1-intervention（324 复现 + 5 策略）、acg1-learn（96） | [CAUSAL-REPORT.md](acg-1/CAUSAL-REPORT.md) | 二层调用对留出零效应；R1−A +0.58 [−0.25,1.50]；增益主要是候选重排 |
| ACG-2 适用契约 | 完成 | acg2-contracts（1,347 绑定 + 934 实例 + 1,296 任务） | [CONTRACT-REPORT.md](acg-2/CONTRACT-REPORT.md) | 行为表可核验但独立精度 ~0.50（不可约样例一致错误）；显式区域合同无增量 |
| ACG-3 关联路由回退 | 完成 | acg3-routing（912 留出 × 8 策略 + 误导/规模变体） | [ROUTING-REPORT.md](acg-3/ROUTING-REPORT.md) | 全库枚举仍是覆盖上限；索引只省路由代价（−92%）；路由对库规模稳健、全库枚举不稳健 |
| ACG-4 价值与沉淀 | 完成（LAU 阻塞） | acg4-retention（132；v1 失败 12 保留） | [VALUE-REPORT.md](acg-4/VALUE-REPORT.md) | 局部 MDL 系统性高估（47/96）；预期净价值规则保留 0 条；库的真实价值在搜索节省而非描述长度；LAU 唤醒 0 |
| ACG-5 跨领域递归生长 | 完成 | acg5-growth（84，v2 容量修正）+ acg5-verify（84 复跑核对） | [GROWTH-REPORT.md](acg-5/GROWTH-REPORT.md) | 第二域中普通技能库胜参数化反统一（+2.67 [1.33,4]，成本 −15%）；跨域候选 0；无复利成长；共享库无遗忘 |
| ACG-6 信任×抽象 | **阻塞** | 无 | [BLOCKED.md](acg-6/BLOCKED.md) | 四项前置条件均不满足（评价不可信、可节省成本 <1%），不开展 2×2 |

## 失败与修正记录（全部保留）

1. ACG-1 `learn.mjs` 内联聚合 bug → 独立 `aggregate.mjs` 从原始 gz 重聚合。
2. ACG-2 冻结 R1 数据缺 arm/cap 标签 → 入口补默认值后重跑（fe3d90d 后一次未提交重跑，随本提交入库）。
3. ACG-4 v1：F 臂误入生命周期分支崩溃（12 失败）→ `runs/acg4-retention-v1-failed/` 保留，v2 修正重跑。
4. ACG-5 v1：单域臂容量误为 16（登记 8）→ `runs/acg5-growth-v1-cap16-deviation/` 保留，v2 修正重跑；跨域计数器 D 原语歧义同步修正。
5. ACG-5 一次被中断运行残留 `runs/acg5-growth-v1-counter/`（仅 manifest）。
6. 共享引擎补 `canonical` 多解剪枝以与冻结引擎一致（ACG-4 前）；`lib/test.mjs` 5 项通过。

## 交付索引

- 源码：`lib/`（worlds/engine/contract/test）、各模块 `*.mjs`、`acg-1/frozen-src/`（冻结副本）。
- 数据：各模块 `runs/`（manifest + 原始 gz + summary + failures）、`acg-1/frozen-data/`。
- 文档：[REPRODUCE.md](REPRODUCE.md) · [FINAL-REPORT.md](FINAL-REPORT.md) · [MODULE-STATUS.json](MODULE-STATUS.json)。
- 仓库状态更新：CURRENT_STATE.md、TASKS.md、experiments/SUBMISSIONS.md、IDEA_HISTORY.md、OPEN_QUESTIONS.md、archive/RESEARCH_LOG.md。
