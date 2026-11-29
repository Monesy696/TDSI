# REPRODUCE · EXP-003-RA-DEV-001

环境：Linux VM，Node.js（见各 manifest.json `node` 字段），免费算力，无付费 API。所有运行确定性（固定种子），原始数据/评价器日志/hosts 真值/失败记录全保留。

## 0. 前置测试与上轮核验（RA-0）

```bash
cd experiments/EXP-003/ra-dev001
node tests/run-tests.mjs                 # 22/22，含 12 个必须拒绝错误结果的负例
node 00-audit/verify-prev.mjs            # 上轮核验 7/7（PR5 头/manifest 哈希/ACG-3 复跑）
```

## 1. RA-1 关系迁移（主实验）

```bash
cd experiments/EXP-003/ra-dev001/01-relations
node --max-old-space-size=800 run.mjs dev-config.json    runs/ra1-dev        # 主预算 15000
node --max-old-space-size=800 run.mjs dev-b8000.json     runs/ra1-dev-b8000  # 次预算
node --max-old-space-size=800 run.mjs dev-b40000.json    runs/ra1-dev-b40000 # 次预算
# pilot（构念试跑 v4，保留）
node --max-old-space-size=800 run.mjs pilot-v4-config.json runs/ra1-pilot-v4
```

## 2. RA-2 功能性价值（阶段 A 固定池）

```bash
cd experiments/EXP-003/ra-dev001/02-value
node --max-old-space-size=800 run.mjs dev-config.json runs/ra2-dev
node --max-old-space-size=800 run.mjs pilot-config.json runs/ra2-pilot
```

## 3. RA-3 主动反例

```bash
cd experiments/EXP-003/ra-dev001/03-query
node --max-old-space-size=800 run.mjs dev-config.json runs/ra3-dev
node --max-old-space-size=800 run.mjs pilot-config.json runs/ra3-pilot
```

## 4. 文件布局

```
ra-dev001/
├── lib/                      # RA-0 共享基础：identity/freeze/resources/relsem/relsem-alt/
│                             #   evaluator-host/evaluator/validate（独立评价器+资源账本+冻结）
├── tests/run-tests.mjs       # 22 项含 12 负例
├── 00-audit/                 # RA-0 登记/审计/上轮核验/测试输出/F1 提案补丁
├── 01-relations/             # RA-1：worlds/search/learn/run + 登记/报告 + 配置
│   └── runs/ra1-dev{,-b8000,-b40000}/  # raw.json.gz/summary.json/manifest.json/failures.json/
│                             #   evaluator-log.jsonl/hosts/*.json（真值，审计用）
├── 02-value/                 # RA-2：value/run + 登记/报告 + 配置
│   └── runs/ra2-dev/         # 同上 + pool.json（共同冻结池+poolHash）/selections.json
├── 03-query/                 # RA-3：run + 登记/报告 + 配置
│   └── runs/ra3-dev/         # 同上
├── FINAL-REPORT.md / PROGRESS.md / MODULE-STATUS.json / REPRODUCE.md
└── CONFIRMATION-PROTOCOL-DRAFT.md
```

## 5. 哈希与身份

每个 `runs/*/manifest.json` 记录：`source`（git HEAD）、`node`、`platform`、`config`、源码 `hashes`（sha256）。RA-2 另含 `poolHash`（共同候选池内容哈希，对_all策略一致）。原始数据 `*-raw.json.gz` 为 gzip JSON，逐行含 arm/policy/strat、cond、fam、status、units、validations、queries、seedKind、physical、seed。

## 6. 独立评价器

`lib/evaluator-host.mjs` 独立进程持隐藏真值，`lib/relsem-alt.mjs` 布尔矩阵另一语义实现；学习端经 `lib/evaluator.mjs` 客户端计费查询/验证。RA-0 负例测试验证评价器拒绝不一致候选、非法绑定抛错、污染检查、预算硬限中断与恢复。

## 7. 复现注意

- 确定性：固定种子（RA-1 6000–6011、RA-2 7000–7011、RA-3 8000–8011）；同配置复跑逐位一致。
- 预算硬限：超限时 BudgetInterrupt，状态记 budget/exhausted/abstain，照实纳入分母。
- 不挑成功子集、不事后调阈值/难度；失败记录见各 failures.json。