# ACG-2 · 抽象对象与适用契约 · CONTRACT-REPORT

**任务：** EXP-003-M1-DEV-003 / ACG-2（P0）· **日期：** 2026-11-29 · **分支：** `research/exp003-acg-dev003`（源 `423a2dc3…`）· **证据身份：** 公开开发诊断；对象来自 M1-DEV-002 冻结库，本轮**没有新学习**。信任授权规则固定，不涉及 T2 因素。

## 1. 登记的设计

**目标：** 把抽象从"只有程序体的条目"扩展为可审查对象，并独立检验它是否比"只保存程序体"更懂得**何时适用**。"理解"仅作功能性定义：给定新问题的可见样例，预测某抽象（某绑定）是否适用于该问题的全域真值。

**对象 schema**（[lib/contract.mjs](../lib/contract.mjs) `makeObject`）：`id, version, body, arity, stage, parameters{observed, validated}, types, relations{parents, before, after}, domain, contract, deps, evidence{support, deltaBits, valid, provenanceTasks, method}, counterexamples, costs, provenance, status, tables, words`。候选与已验收状态分开：`candidate` 直到 harness 用**独立实现**（冻结 `oracle.mjs`）核对全部合法绑定的表后才置 `accepted`。合同与证据绑定 `version:1`。

**四级证据分开：** (1) 形式合法——类型/长度/绑定可展开；(2) 有限域行为表——公开执行表与冻结 oracle 一致；(3) 新任务适用性——样例外真值一致；(4) 净收益——在 ACG-3/4 计量，本模块不主张。

**三个预测器（只看 5 条可见样例）：**

| 级 | 预测 | 代价（代理） |
| --- | --- | --- |
| `type` | 仅类型/接口筛选：绑定合法、展开长度 ≤ MAX → 一律"可能适用" | 1 |
| `table` | 行为表：对每条样例查表比较（隐式合同，即冻结引擎实际使用的全部信息） | 5 |
| `contract` | 显式有界合同：≤3 个仿射/常量输入区域 + 单射/像集特征；区域外或无法预测 → **未确定**（三值） | 7 |

**独立测试实例**（harness 生成，学习者只见样例）：`satisfy`（真值=该绑定表）、`synonym`（同义不同语法）、`feature_violate`（样例违反特征）、`sample_consistent_wrong`（5 样例一致但样例外不同）、`param_cross`（另一绑定的表）、`compose_fail`（需继续复合且超长/语义不同）。可辨识性说明：`sample_consistent_wrong` 对任何只看样例的预测器都不可辨识，用来量化**不可约的错误推荐率**，不是任何方法的缺陷。

**预期：** `type` 召回 1、精度≈基率；`table` 无错误拒绝、错误推荐 = 不可约率；`contract` 若有增量应降低错误推荐率或成本。正控制：`satisfy` 必须 TP；负控制：`param_cross` 必须 TN。

## 2. 结果（[contract-summary.json](runs/acg2-contracts/contract-summary.json)）

**对象：** 48 个冻结库（R1/720k、R0/720k、A/260k、E/720k 各 12 种子）共 321 条目，按程序体去重后 77 个对象（L1 58、L2 19，L2 共 33 条含跨种子重复）。harness 用冻结 oracle 核对 **1,347 个绑定，0 不一致**——形式级与行为级通过。建表成本 1,530 代理单位（与冻结 `schema_contract` 计费同口径）。

| 预测器 | 实例 | 精度 | 召回 | 错误推荐 | 错误拒绝 | 未确定 | 均代价 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| type | 934 | 0.210 | 1.000 | 0.790 | 0 | 0 | 1 |
| table | 934 | 0.501 | 1.000 | 0.499 | 0 | 0 | 5 |
| contract | 934 | 0.503 | 0.247 | 0.497 | 0 | 0.281 | 7 |

按实例类型：`table` 的 195 个错误推荐 = 192 个 `sample_consistent_wrong`（不可约）+ 3 个 `compose_fail`（附加原语在该 5 输入上恰好不改变输出）；`feature_violate` 192/192 与 `param_cross` 162/162 正确拒绝；`satisfy` 192/192、`synonym` 4/4 正确接受。`contract` 另有 262 个未确定，**全部**来自需要 >3 个区域的对象（77 个对象中 48 个超出合同语言），在这些对象上它退化为"不知道"，没有换来任何精度提升。

**存储（JSON 字节/对象）：** 程序体 59 · 行为表 124 · 显式合同 1,046（含像集与区域记录）。显式合同比它要概括的表大 8.5 倍。

**真实任务上的适用性**（48 个库 × 各 27 个归档任务 = 1,296 次）：`table` 预测适用 328 次，324 次为真（错误推荐率 1.2%）；若按库顺序取**第一个**预测适用的绑定直接作答：196 次正确、3 次错误、1,097 次无适用单 token；均代价 140/任务。`contract`：195 / 3 / 1,098，196/任务。`type`：36,369 次预测适用，99.1% 为假。

**条件变化后的合同失效（漂移）：** 把 `C` 原语的阈值从 `x≥4+k` 改为 `x≥3+k` 后重验，77 个对象中 **74 个表改变**，重验总代价 11,462 单位（≈149/对象）；若信任旧表，192 个 `satisfy` 实例 **192/192** 被错误判为适用。

## 3. 判断

| 问题 | 判断 |
| --- | --- |
| 抽象对象能否携带参数/类型/关系/条件/依赖/证据/反例并可复查 | **实现并测试**（schema、版本、父依赖、来源任务、harness 验收）。 |
| 显式行为合同是否比"只保存程序体（+表）"更能识别适用性 | **不支持**。精度相同（0.503 vs 0.501），召回从 1.00 降到 0.25，代价 +40%，存储 8.5×。 |
| 形式合法是否被误认为实际有效 | 已分开：形式级 1,347/1,347 通过；任务级错误推荐 49.9%（其中 192 为样例不可辨识）。 |
| 是否有可用的"理解"信号 | **有，但是表本身**：以行为表做单 token 适用预筛，在 1,296 次真实任务评估中以 140–196 单位/任务找到 196 个正确整题答案（3 错），对比全搜索约 50,000 单位/探测。这是 ACG-3 路由的合法相关性信号，不是合同语言的功劳。 |
| 信任旧合同的风险与重验成本（供 ACG-6） | 漂移后旧表 100% 错；重验 ≈149 单位/对象，相对 50,000/探测的搜索成本可忽略。确定性有限域中"免重验的信任"没有可测节约空间。 |

**对后续模块的含义：** 保留"程序体 + 行为表"作为共同基线（ACG-3 的相关性检索与 ACG-4 的价值估计都只用它）；显式区域合同不进入后续默认配置。反例：`sample_consistent_wrong` 说明任何仅凭 5 样例的适用性判断都至少有约 20% 的基率错误（192/934），这不是工程缺陷而是观测局限，必须在 ACG-3 的路由错误中单独报告。

## 4. 复现

```bash
node --test experiments/EXP-003/acg-dev003/lib/test.mjs          # 5 tests incl. frozen-oracle equivalence and archived-probe reproduction
node experiments/EXP-003/acg-dev003/acg-2/contracts.mjs \
  experiments/EXP-003/acg-dev003/acg-1/frozen-data/r1-720k-frozen.json \
  experiments/EXP-003/acg-dev003/acg-2/runs/acg2-contracts \
  experiments/EXP-003/acg-dev003/acg-1/frozen-data/other-arms-frozen.json
```

输出：[contract-instances.json.gz](runs/acg2-contracts/contract-instances.json.gz)（934 实例与三级预测）、[objects.json.gz](runs/acg2-contracts/objects.json.gz)（321 对象含表与合同）、[build-log.json](runs/acg2-contracts/build-log.json)。Node `v22.23.4`，<1 s。

## 5. 限制

- 对象全部来自冻结库；本轮没有检验"契约是否改变形成过程"。
- 合同语言（仿射区域）针对 Z11 设计；字符串域的合同只有长度映射与像集，预测力更弱（ACG-5 另报）。
- `synonym` 实例只有 4 个（长度 ≤2 的同义词罕见），不足以单独评估。
- 代价为代理单位；表查询与区域匹配的真实 CPU 差异未测。
