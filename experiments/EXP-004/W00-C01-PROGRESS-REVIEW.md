# EXP-004 · W00/C01 自主研究阶段检查

2026-11-29 22:55（Asia/Singapore）起核对。入场 main `88fe9888dcd2efb6c2f0c9362f660e13be269006`，专项执行分支 `074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15`，[PR #7](https://github.com/Monesy696/TDSI/pull/7) 为进行中开发草稿，不请求合并。用户询问最新进度和是否需要追加提示。已读取进度、状态、概念图、假说账本、研究队列、历史审计、构念报告、C01 登记/源码/复算及 W01/W02 草案；未自行执行这些实验或全量核验原始档案。

[进度](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/PROGRESS.md) · [恢复断点](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/RESEARCH-STATE.json) · [自主研究队列](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/RESEARCH-QUEUE.json) · [C01 实测](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/cycles/C01-order-identifiability/CYCLE-REPORT.md) · [W00 报告](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/W00/REPORT-002.md)

## 已核对的进展

- W00仍在进行，GATE-001/002 与 S4-DEV001 是最小测量构念。报告记录真实接受轨迹来源、只读快照在实际推理路径使用、拒写/权限负例、禁止终评回流、跨题累计限额、互斥可解码编码及等价动作槽。GATE-002 的盲探2正1误，另有违规查询机会；并非以验收后反复搜索制造0错误。S4刻意构造中，未来推理节约7单位，但形成/估值/维护增加47，合计77 vs37且少通过1题。不能据此估计修复后 RA-2 效应。
- [历史审计](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/HISTORY-AUDIT.md) 核对PR #1–6身份；RA-1主3012/3012、RA-2 dev1868/1868逻辑字段复跑一致（排除物理计时/内存），RA-3 dev192行解压字节相同、ACG-3 19200行相同。小荔枝发现历史源身份与档案缺口：RA-2 pilot run.mjs 哈希未匹配、dev完整候选定义/预测中间数据缺档，历史 Buffer 散列并非裸字节 SHA-256；PR5旧测试常量失败未伪报通过。原件保留；复现不等于修复旧实验的隐藏输入、终评反馈和成本问题。
- 小荔枝已提交带来源和证据边界的 CONCEPT-MAP、自主 HYPOTHESIS-LEDGER、RESEARCH-QUEUE 与 RESEARCH-STATE，体现本次自主协议已进入执行。C01自选问题连接H6/Q1/Q3及观测可辨识性：同一公开观测对应多个不同真值时，同信息的确定性单提交无法同时正确；可通过合法新观测、先验/风险或拒答改变处理，不能凭候选顺序排对称已识别。

## C01 对照（E1 固定合成构念）

固定四题×五处置，实际一次运行与一次新目录复算。机器汇总与源码一致的结构：

| 处置 | 正确/错/拒答 | 含获取的学习器代理账 | 外评点数 |
| --- | --- | ---: | ---: |
| 命名前置 | 3/1/0 | 95 | 17 |
| 同槽内联 | 3/1/0 | 95 | 17 |
| 同槽后置 | 3/1/0 | 114 | 17 |
| 平坦 | 3/1/0 | 42 | 17 |
| 歧义拒答 | 2/0/2 | 280 | 10 |

命名和内联实际共享候选/顺序/执行内容，差别仅标签；相等是设计所预期的控制，不是证明任何抽象都无意义。后移使两个歧义题对错互换、总通过不变；不是一般移除库因果。前置部署代理23 vs平坦42，但获取72抵消局部节省；实际共享训练只执行一次，不能把各臂的假想获取费用当物理实耗求和。代码的账本只计候选、原语及教师检查点，OS/存储/启动/终评另列，不能声称完整生命周期开销。四题且同一世界、语义高度重叠，未测新族迁移或独立成长。见 [控制器](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/cycles/C01-order-identifiability/controller.py) · [学习器](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/cycles/C01-order-identifiability/learner.py) · [复算](https://github.com/Monesy696/TDSI/blob/074ba6acc06e5e68bb0f24d1d3f4b423dfa9fa15/experiments/EXP-004/runs-and-research/cycles/C01-order-identifiability/results/audit.json)。

## 是否调整研究指令

当前不需要追加整套任务/改变研究授权。已读队列明确下一步为真实 RA 共同驱动：在不重叠的新关系族中把实际来源、只读冻结盲测、累计资源、同槽/后移/歧义对照接成真实端到端实验。W01/W02 是尚未冻结/实施的草案。信任草案有认证负控、共因失效、选择性/延迟回执、局部撤销、普通风险重评及强决策缓存对照；若权限租约与版本化决策缓存等价，应承认成熟缓存解释，不能只对较弱重评基线声称独立信任优势。只需提醒不要长期停在测量构念、不要待MRA出现正效应才测独立信任；共同闸门可信后，可按信息价值并行进行 W01/02 及真实RA复验。向上信任、探索/LAU、目标与问题空间是后续独立研究，不应被搜索排序替代。小荔枝继续自主选题，主研究室及时复查；未发布新增工作包、未运行E5或合并PR。当前无证据支持 TDSI 整体成长优势，也不能从 GitHub 推断其云电脑此刻仍在运行。理论检查点及历史全部保留。
