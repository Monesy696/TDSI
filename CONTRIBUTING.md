# 如何更新研究档案

提交前先查阅[档案规范 v1](archive/STANDARD.md)、[思想卡](archive/IDEAS.md)、[对话来源索引](archive/TRANSCRIPTS.md)与[研究任务看板](TASKS.md)。新增原始消息须标记角色、来源、覆盖与真实时间；节选和摘要不能冒充完整原文。新实验须登记任务、运行、报告与证据状态，已提交与已审查分开。

从 [CURRENT_STATE.md](CURRENT_STATE.md) 与[统一同步流程](docs/RESEARCH_SYNC.md)开始。先运行 `python tools/research_sync.py start` 并读四份必读文件及最新实验报告；提交前运行 `python tools/research_sync.py check`。零效应、失败与替代解释均可提交。

1. 记录原材料的来源、原始时间（时区或缺失）、作者角色和获取水平。原文件按字节存放，录入 SHA-256；旧材料纠错用追加说明。
2. 在理论决策记录或开放问题表新增 ID。给出原主张、变化原因、替代方案、反例、验证路径和影响。
3. 把用户明示、助手候选、正式理论采纳、假说、外部文献与实验结果写入对应记录。正式采纳请给出用户确认的时间和出处。
4. 修改图时一起更新 Mermaid 源和文内嵌图。修改论证时保留旧快照，更新版本记录与 CHANGELOG。Git 提交用真实提交时间，来源时间放入来源账本。
5. 移动代码和实验时保存任务来源与许可、固定版本或哈希、环境、随机种子、预算、数据划分、基线和逐次结果。失败、反例和早停都有记录。
6. 引用社区工作前核对原始论文和适用范围。贡献前确认有权公开材料，并注明第三方数据和模型的来源与使用条件。[许可范围](LICENSE.md)

## 提交理论分支与实验

从 GitHub fork 开始，建立单独分支。把原假设、改动内容、对照和证伪标准写在提案里，保留基线的结果。运行可复核实验后提交 pull request，将代码、运行配置、结果和反例连到同一提交。正结果、零效应和失败都可以成为贡献。

合并时记录哪些证据支持改动、哪些条件仍有争议。如果两种解释尚难区分，保留分支与比较依据，继续在相同判定和预算下检验。

## 选择一个具体入口

- [复现记录](https://github.com/Monesy696/TDSI/issues/new?template=reproduction.yml)：报告固定提交与环境下的输出、差异或零效应。
- [反例与边界](https://github.com/Monesy696/TDSI/issues/new?template=counterexample.yml)：给出最小失败条件、对应主张与替代解释。
- [研究提案](https://github.com/Monesy696/TDSI/issues/new?template=research-proposal.yml)：先冻结假说、任务划分、强基线、预算与证伪条件。

修改可视化时编辑 `docs/research-map.json` 或 `docs/templates/atlas.html`，运行 `python tools/build_research_atlas.py` 生成图与离线图谱，再运行 `python tools/check_repository.py`。原始档案、实验数据和历史版本保留；新实验使用新的输出目录。
