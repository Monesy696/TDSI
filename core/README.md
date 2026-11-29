# TDSI-Core v0.1.1

**Trust-Driven Self-Growing Intelligence / 信任驱动的自生长智能**

TDSI 4.3+ 的第一代 CPU 符号实验原型。研究命题：显式、可撤销的节点信任能否在有限资源下改善能力复用、组合及持续成长？这是待验证假说；本项目不是大语言模型，不具备已验证的通用自主创新或超级智能能力。

## Quick start / 快速复现

仅依赖 Python 3.10+ 标准库，无网络、GPU、模型权重或 pip 安装要求。进入本目录：

```sh
python -m unittest discover -s tests -v
python -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
python -m tdsi.experiment --seeds 20 --budget 1800 --probe-budget 650 --out results/reproduction
```

第二条是快速试运行，第三条复现随附 20 个配对种子的 pilot。结果会写入新目录，不覆盖现有记录。确定性指标应一致，实际运行时间可能不同。不要把 pilot 已使用的任务作为今后的独立确认测试。

## Project index / 工程索引

| Path | Purpose |
|---|---|
| `RESEARCH_STATE.md` | 新对话必读：研究检查点、决定、未知事项、下一步 |
| `CHANGELOG.md` | 真实代码版本变更与原因 |
| `docs/THEORY_TRACE.md` | TDSI 1.0–4.3+ 理论发展索引（摘要，非完整聊天转录） |
| `docs/DECISIONS.md` | 研究决策及证伪标准 |
| `docs/EXPERIMENT_PROTOCOL.md` | EXP-001 实验规范、数学模型、限制 |
| `docs/OPEN_QUESTIONS.md` | 研究 LAU / 待验证问题 |
| `tdsi/core.py` | 能力节点、信任估计、依赖图、授权、搜索、状态恢复 |
| `tdsi/experiment.py` | 独立参考语义、输入划分、四组配对实验、指标 |
| `tests/test_core.py` | 10 项单元测试 |
| `results/pilot/REPORT.md` | 已执行试验的结果及解释 |
| `results/pilot/{tasks,checkpoints,summary,paired_D_C,timing}.csv` | 实际产生的原始记录及汇总 |
| `results/pilot/{events.jsonl,states.json,config.json,unit_tests.txt}` | 审计、状态、配置、测试日志 |
| `results/archive/pilot_v0/` | 早期实际运行记录（仅历史档案，见 NOTE） |

## Architecture / 架构

```mermaid
flowchart TD
    E[环境与独立参考语义] --> A[关联与程序组合]
    U[基础操作与能力节点] --> A
    A --> V[训练例与验证例]
    V --> T[节点信任和授权]
    T --> M[递归抽象 / 宏封装]
    M --> U
    E --> R[版本变化 / 反例]
    R --> T
    T --> L[LAU / 暂停授权]
    L --> A
    H[隐藏输入 / 独立评估] -.仅记录结果.-> O[实验报告]
    M --> O
```

创新和评价为逻辑上的双循环，当前由一个控制器执行。图中 LAU 的实现仅限保留失效节点、重验证与重新搜索，不等于已实现通用未完成思维压缩。抽象目前为可复用程序宏；并无独立神经网络训练，也没有自主目标生成、真正的多维表征学习、分布式生长或 CART。

## Publication / 发布

> **历史发布说明。** 下段保留随原始工程包附带的时间状态。Core 现已整合进本公开仓库，署名和最终许可见根目录 [LICENSE.md](../LICENSE.md)；当前研究入口为 [CURRENT_STATE.md](../CURRENT_STATE.md)。

用户已明确希望研究公开、完全开源。本包尚未上传 GitHub，且没有最终 LICENSE；建议代码 Apache-2.0、原创文档 CC BY 4.0，由研究发起人明确许可和署名后添加。不得把未获授权的第三方内容或私人对话当成开源材料。贡献规范见 `CONTRIBUTING.md`。
