# ACG-DEV-003 · 复现指南

**环境（实际运行）：** Linux x64（云主机，2 vCPU / 4 GB），Node `v22.23.4`，Python 3.12.11（仅 ACG-0 审计脚本）。无付费算力、无外部 API、无网络依赖（clone 之外）。所有命令从仓库根目录执行；`D=experiments/EXP-003/acg-dev003`。

## 0. 入场核对

```bash
git rev-parse HEAD                       # 本分支最终 SHA 见 PR 说明
node --version                           # v22.23.4
node $D/lib/test.mjs                     # 5 项共享库测试（含与冻结 oracle 的语义一致性）
```

## ACG-0 · 历史复现与审计（~5 min）

需要两个只读 worktree（结束后 `git worktree remove`）：

```bash
EXP=experiments/EXP-003/m1-dev002
git worktree add ../TDSI-frozen-m1dev002 12ff11570bf0787ab8bfc9c61bf977cd90c16444
git worktree add ../TDSI-ref-pr4 2432cadf133688f6ef9bfd42d607cab060908ae5
RUN=../TDSI-ref-pr4/$EXP/runs/run-46246335371-1
python3 experiments/EXP-003/acg-dev003/acg-0/audit.py "$RUN" ../TDSI-frozen-m1dev002/$EXP/src --negative-control
(cd ../TDSI-ref-pr4/$EXP && node verify-archive.mjs runs/run-46246335371-1)
(cd ../TDSI-frozen-m1dev002/$EXP && node --test src/test.mjs && node src/run.mjs /tmp/acg0-rerun)
node experiments/EXP-003/smoke.js
```

审计输出：`acg-0/audit-output.json`、`acg-0/rerun-compare.json`、`acg-0/logs/`。432/432 确定性字段 0 差异。

## ACG-1 · 冻结库因果干预（~2 min）+ 等暴露学习（~4 min）

```bash
cd $D/acg-1
node intervene.mjs frozen-data/r1-720k-frozen.json runs/acg1-intervention
node learn.mjs runs/acg1-learn           # 96 runs（8 臂 × 12 种子）
node aggregate.mjs runs/acg1-learn       # 从 learn-raw.json.gz 重新聚合（勿用内联聚合）
```

## ACG-2 · 抽象契约（~40 s）

```bash
cd $D/acg-2
node contracts.mjs ../acg-1/frozen-data/r1-720k-frozen.json runs/acg2-contracts ../acg-1/frozen-data/other-arms-frozen.json
```

## ACG-3 · 路由（~72 s；注意相对路径需在 acg-3 目录下运行）

```bash
cd $D/acg-3
node routing.mjs ../acg-1/frozen-data/r1-720k-frozen.json ../acg-1/frozen-data/other-arms-frozen.json runs/acg3-routing
```

## ACG-4 · 保留与价值（~90 s，132 runs）

```bash
node $D/acg-4/retention.mjs $D/acg-4/runs/acg4-retention
```

`runs/acg4-retention-v1-failed/` 保留 v1 的 12 个失败记录（F 臂分支 bug），不是有效数据。

## ACG-5 · 第二领域与共享库（~8 min，84 runs）

```bash
node --max-old-space-size=800 $D/acg-5/growth.mjs $D/acg-5/runs/acg5-growth
```

`runs/acg5-growth-v1-counter/` 保留 v1（跨域候选计数器把两域共有的 D 原语误判为跨域；数值结论不受影响，v2 修正后全量重跑）。单 worker 调试：`node growth.mjs -worker 5300 D2-R1`。

## ACG-6 · 阻塞

无运行。见 `acg-6/BLOCKED.md` 的前置条件核对。

## 数据与哈希

- 每个 runs/ 目录含 `manifest.json`（Git SHA、Node 版本、源文件 SHA-256、配置、种子）与原始 `*.json.gz`。
- 冻结数据快照：`acg-1/frozen-data/r1-720k-frozen.json`、`other-arms-frozen.json`（从 PR #4 头 `2432cadf…` 提取，未改动）。
- 原始归档 `original.jsonl.gz` SHA-256 `d392ee0580de467abb3e17f541c7d1af4a32e0a565f501126970c33b68a319ee`（blob `cec48d97…`）。
- 确定性字段（通过集合、库、谱系、代理计数）可逐位复现；CPU/wall 时间不可比（ACG-0 实测浮动 −33%…+31%）。
