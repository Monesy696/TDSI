# ACG-0-AUDIT · M1-DEV-002 历史复现与数据审计

**任务：** EXP-003-M1-DEV-003 / ACG-0 · **日期：** 2026-11-29 · **执行分支：** `research/exp003-acg-dev003`（入场 main `756356189affe67a0e51602d9c493047427df56c`）· **证据身份：** 历史数据审计与确定性复现；不产生新独立样本，不改变任何既有结论的证据等级。

**结论：** 固定源码、12 个归档哈希、432 次运行、27,540 条探测、33 个二层抽象、6 次二层调用及 A/260k 与 R1/720k 逐种子相同通过集合全部核验一致；归档核验器与 5 项冻结测试在本机通过；冻结代码完整复跑 432/432，所有确定性字段（36 个格、432 条记录、全部原始轨迹）与原件逐字段相同，CPU/墙钟浮动 −33%…+31%。未发现不一致。**ACG-1 的冻结库前提成立，不阻塞。**

## 1. 固定引用与哈希

| 对象 | 固定提交 / 哈希 | 本轮核对 |
| --- | --- | --- |
| 冻结源码 | `12ff11570bf0787ab8bfc9c61bf977cd90c16444`（独立 worktree） | 7 个 `src/` 文件 SHA-256 与 `manifest.json.sourceHashes` 逐一相等（[audit-output.json](audit-output.json) `allSourceHashesOk: true`） |
| 报告 / 核验器 | `2432cadf133688f6ef9bfd42d607cab060908ae5`（PR #4 头） | `verify-archive.mjs` SHA-256 `7c760968b80ef3bd11b0a0f0ae34d79cee47d1fabac641b53d6fba559b690089`；`audit-archive.json` `853cab51…` |
| 原始数据 | `5c79ae92aaf2d61bf2420a8ed727c87413c59a02` | `original.jsonl.gz` 的 Git blob `cec48d97…` 在 `5c79ae92` 与 `2432cadf` 相同；文件 SHA-256 `d392ee05…` 与 `hashes.json` 相等 |
| 运行目录 12 个文件 | `runs/run-46246335371-1/hashes.json` | 12/12 相等（[audit-output.json](audit-output.json)） |
| 负对照 | 篡改 `summary.json` 一个字节 | 哈希改变，核验器有区分力（不是空断言） |

## 2. 账本复算

[audit.py](audit.py)（Python 3.12.11，独立于 Node 核验器）直接解压 `original.jsonl.gz` 复算，与归档 `audit-archive.json` 及 Node 核验器输出三项对照：

| 项目 | 归档 audit-archive.json | Node verify-archive | 本轮 Python 复算 |
| --- | ---: | ---: | ---: |
| 运行 | 432 | 432 | 432（无重复键） |
| 通过路径 | 2,524 | 2,524 | 2,524 |
| 探测 | 27,540 | 27,540 | 27,540（1,020 个检查点 × 27） |
| 已记录拒绝候选 | 860 | 860 | 860 |
| 保留词典条目 | 1,305 | 1,305 | 1,305 |
| 二层抽象 | 33 | 33 | 33（父节点均先于子节点入库，stage 严格更早） |
| 检查点预算终止 | — | 215 | 215 |
| 归纳预算取消 | 191 | 191 | 191 |
| 子进程失败 | 0 | 0 | 0 |
| 账本原子性 | — | — | 432/432：`used = Σcounts`，`used ≤ cap`，`left = cap − used` |

二层调用 6 次全部在 `development` 探测（5200、5201、5203、5205、5210、5211 各一），5 次通过；留出与保持集合 0 次。A/260k 与 R1/720k 最终留出通过集合 12/12 种子逐种子相同；平均训练代理量 260,000 对 527,493。以上与原报告一致。

## 3. 测试与复跑

- 冻结 5 项测试：**5/5 通过**（[logs/frozen-tests.txt](logs/frozen-tests.txt)，Node `v22.23.4`）。
- 归档核验器：退出码 0（[logs/verify-archive-stdout.json](logs/verify-archive-stdout.json)）。
- **完整复跑**（冻结源码 `12ff1157`、冻结配置、新输出目录、Node `v22.23.4` vs 原 `v22.23.5`，2 vCPU）：432/432 完成，0 失败，墙钟 236 s。36 个格的确定性字段、432 条记录的确定性字段、全部原始轨迹（`used`、`counts`、`metrics`、`library`、`checkpoints`、`traces`、`candidates`）与原件 **0 差异**；CPU 均值相对差 −12.3%（范围 −32.9%…+31.4%），墙钟均值 +2.6%（[rerun-compare.json](rerun-compare.json)）。`original.jsonl.gz` 字节不同，原因是压缩包内嵌 `cpu/wallMs/rss` 字段；解压后的确定性内容相同。
- 预登记子集种子 5200/5205/5211 包含在完整复跑中，均一致。
- 旧入口：`node experiments/EXP-003/smoke.js`（SMOKE-001）在 0.25 s 内复跑，输出与归档 `SMOKE-RESULTS.json` **完全相同**；M1 首轮（PR #3，`research/exp003-development` 分支 `experiments/EXP-003/dev/`）的登记、配置、源码、运行目录与哈希清单仍在该分支可查，本轮未重跑该大实验。

## 4. 实际命令

```bash
git clone https://github.com/Monesy696/TDSI.git && cd TDSI
git checkout research/exp003-acg-dev003
git worktree add --detach ../TDSI-frozen-m1dev002 12ff11570bf0787ab8bfc9c61bf977cd90c16444
git worktree add --detach ../TDSI-ref-pr4 2432cadf133688f6ef9bfd42d607cab060908ae5
EXP=experiments/EXP-003/m1-dev002; RUN=../TDSI-ref-pr4/$EXP/runs/run-46246335371-1
python3 experiments/EXP-003/acg-dev003/acg-0/audit.py "$RUN" ../TDSI-frozen-m1dev002/$EXP/src --negative-control
(cd ../TDSI-ref-pr4/$EXP && node verify-archive.mjs runs/run-46246335371-1)
(cd ../TDSI-frozen-m1dev002/$EXP && node --test src/test.mjs && node src/run.mjs /tmp/acg0-rerun)
node experiments/EXP-003/smoke.js
```

完整复跑的输出目录（约 2 MB，与原件确定性内容相同）不重复入库；其 12 个文件哈希记录在 [rerun-compare.json](rerun-compare.json)，需要时按上述命令重新生成即可。

## 5. 限制

- 同一 Agent 的复跑不是独立人员评审；Node 小版本不同（22.23.4 vs 22.23.5）但确定性输出相同。
- 原实验自身的局限不变：单一合成域、开发诊断非确认集、代理单位不是物理成本、探测诊断与部署成本未分离。
- 归档复算只核验已持久化的轨迹；被打断的归纳内部未提交候选在原件中即不完整。
