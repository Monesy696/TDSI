# TDSI 当前研究检查点

更新于 2026-11-29。GitHub 主分支是公开研究入口，[研究档案](README.md)连接历史、代码、实验和讨论。新对话或协作者可以从该页接续。

[研究导读](docs/RESEARCH_GUIDE.md) · [版本演化](versions/README.md) · [分步复现](docs/REPRODUCE.md)

| 领域 | 当前状态 |
| --- | --- |
| 理论 | 4.0 为认知检查点，4.1–4.3 为讨论标签。[4.3 后八点](versions/post-4.3/PROPOSAL.md)仍待审查。 |
| 实现 | [TDSI-Core v0.1.1](core/README.md)已公开。它实现集中式候选搜索、节点信任、依赖授权与撤回、版本化环境和检查点。其 `4.3+` 为工程讨论用语。 |
| 证据 | [EXP-001](core/results/pilot/REPORT.md)在 20 个配对种子上已完成并复跑。4 组共 3,200 条学习任务。10 项单元测试通过。 |
| 结论边界 | D 比 C 多完成 5/800 题，逻辑工作量约低 2%，最终探测相同。该环境、任务重叠和成本口径限制结论。全部四组均未通过两类保留的高阶任务。 |
| 下一步 | EXP-001-R1 优先。先冻结任务划分、实际累计预算和比较基线，再测试动态授权、依赖、撤回，并公开成功、失败和零效应。冻结模型、MRA 与分布式节点另列后续阶段。 |

[复现与原始数据](experiments/RESULTS.md) · [反例](experiments/COUNTEREXAMPLES.md) · [开放问题](theory/OPEN-QUESTIONS.md) · [贡献方式](CONTRIBUTING.md)

`core/` 保留随附工程快照及其原始源码、文档和数据。该目录内的历史发布语句描述当时状态。授权与引用以仓库根目录的 [LICENSE.md](LICENSE.md) 和 [CITATION.cff](CITATION.cff) 为准。
