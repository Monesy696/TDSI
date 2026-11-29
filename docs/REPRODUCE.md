# 复现 TDSI 的公开结果

[项目首页](../README.md) · [研究导读](RESEARCH_GUIDE.md) · [结果登记](../experiments/RESULTS.md)

TDSI 有两个可运行的研究入口。4.0 附录的 P0 展示组合、授权和表示容量的概念。TDSI-Core 的 EXP-001 试运行记录四种方法的真实执行结果。两个入口均只用 Python 3.10+ 标准库。

## 第一站 · 运行 4.0 整数算例

在仓库根目录运行。

```sh
python -B prototype/verify_4_0.py
```

主要输出为 `p=0.90 q05=0.7169 families=11->18`。11→18 指给定原语和固定规划深度下可枚举的不同仿射函数。底层展开次数和管理费用是单独的计量项。[输入](../experiments/data/p0-affine.json) · [已保存输出](../experiments/runs/p0-2026-11-29.json)

## 第二站 · 运行 EXP-001

在仓库根目录读完说明后，进入 `core/`。每次复现用新的输出目录，同路径会覆盖同名运行文件。随仓库发布的原始结果位于 `results/pilot/`。

```sh
cd core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

单元测试应显示 **Ran 10 tests**。快速试跑生成 4 组 × 2 种子 × 40 题 = **320 条学习任务**，主要输出位于 `results/smoke/summary.csv`。用相同设置运行完整 20 个种子。

```sh
python -B -m tdsi.experiment --seeds 20 --budget 1800 --probe-budget 650 --out results/reproduction
```

完整试运行应生成 **3,200 条**学习任务。每组 800 题，A/B/C/D 的全程解决数依次为 **620 / 646 / 642 / 647**。C 和 D 的最终固定预算探测均为 **6/12**。原始归档和新运行对应的墙钟时间可随机器变化。[原始汇总](../core/results/pilot/summary.csv) · [复跑记录](../experiments/RESULTS.md)

| 文件 | 可以追查 |
| --- | --- |
| `tasks.csv` | 每组、种子、各阶段的任务结果与预算 |
| `checkpoints.csv` | 初始、稳定、新组合、漂移各阶段的只读探测 |
| `paired_D_C.csv` | 同一个种子中两组的解题、最终探测和开销差 |
| `events.jsonl` 和 `states.json` | 提升、审计、撤回事件及最终状态 |
| `config.json` 和 `timing.csv` | 代码哈希、任务额度和耗时 |

首次公开时已经复跑 20 个种子，并核对了七个确定性文件与标准输出 JSON。严格的确认性试验另见 [EXP-001-R1 协议草案](../experiments/PROTOCOL.md)。

## EXP-002 开发与版本审计

新 A 开发运行器、Linux/Python 环境、测试和输出约定见 [EXP-002 执行说明](../experiments/EXP-002/README.md)。它先复跑公开 pilot，再做开发校准；不能作为密封确认实验。

公开两提交的只读原始数据复算可使用 PowerShell 7.2+，完整 clone 必须包含历史对象，输出目录须不存在：

```powershell
pwsh -NoProfile -File tools/Audit-HistoricalPilots.ps1 -Repository . -Out ../tdsi-version-audit-new
```

[真实审计结果与限制](../experiments/audits/2026-11-29-version-reconciliation/REPORT.md)。该审计不覆盖尚未取得内容的桌面 ZIP。
