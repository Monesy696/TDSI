# TDSI 研究档案规范 v1

[档案首页](README.md) · [对话索引](TRANSCRIPTS.md) · [思想卡](IDEAS.md) · [研究任务](../TASKS.md)

## 1. 原件、索引、解释、验证分层

| 层 | 保存位置 | 规则 |
| --- | --- | --- |
| 原始来源 | sources/transcripts、versions/4.0/originals、原始运行目录 | 原件只读；新增补档，不覆盖旧字节，不伪造历史提交、日期或对话 |
| 统一索引 | archive/TRANSCRIPT_INDEX.json、TRANSCRIPTS.md、sources/README.md | 保存稳定来源 ID、角色、顺序、时间或缺失、JSON Pointer、Git blob 与覆盖状态 |
| 思想抽象 | archive/IDEAS.md、IDEA_HISTORY.md、theory/ | 每条思想有稳定编号、原始来源、助手解释、演化及证据状态；概括不冒充原话 |
| 理论决策 | theory/DECISIONS.md、versions/ | 区分用户确认、助手候选、工作定义、工程决定；附版本与反例 |
| 实验管理 | TASKS.md、experiments/PROTOCOL.md、experiments/RESULTS.md、experiments/ | 每一任务/运行有 ID、状态、方案、数据、源提交、预算及判定；负面结果同等归档 |
| 当前入口 | CURRENT_STATE.md | 唯一当前断点；历史快照与未合并提交明确分开 |

## 2. 对话记录最小标准

原始消息采用 UTF-8。保留可取得的 Markdown、公式、表格、引用与附件；渲染可见文字、完整源文本与交互原件分开标识。时间只能使用来源中确有记录的时间及其时区，无法确认写 null。研究对话归档应去除不相关个人内容和凭据，保留公开授权范围；缺失不等于不存在。

- 来源 ID 形如 S01，轮次形如 turn-06 或 ops-05，索引 ID 为 S01/turn-06；不同来源保存同一轮次不得强行去重或重编号。
- 角色为 user、assistant；正文 text 与研究摘要 summary 分离。对话时间不同于归档日期。
- 原件记录的覆盖标签保留原义；full 是原来源标记的完整正文，visible_text/retrieved_text/visible_rendered_text 是可见或取得文本，expanded_text 是补充版本，as_retrieved 不保证完整。excerpt 仅节选，headings_only 仅标题，missing/missing_in_this_source 表示没有正文或本来源未收录。
- JSON Pointer 精确指向对应字段；Git blob 固定来源文件版本。length_utf16 是索引检查辅助值，不是字节长度、Token 数或来源真实性证明。
- 如果同一条答复后来取得更完整版本，新增 source 记录并明确 supersedes/overlaps 的关系，同时保留原节选。不得根据上下文生成“遗失的助手原文”。

## 3. 思想卡标准

每一项至少包含：ID、标题、用户原始来源、演化过程、助手候选解释（如有）、相关理论/公式/架构、证据身份、未解问题、实验入口。新编号不可重用。正式采纳引用用户确认的来源；局部工程实现不能晋升整个假说。

证据身份：原始思想 / 用户确认的研究定义 / 理论假说 / 数学候选或推导 / 工程实现 / 实测证据 / 反例与零效应。可以同时标明不同层次，但不将这些身份合并为单一“已完成”。

## 4. 实验及任务标准

任务状态：planned（规划）、ready（已发布待执行）、running（有实际启动证据）、submitted（结果已提交待审）、blocked（前置条件未满足）、accepted（审查后纳入当前共同版本）、superseded（保留历史并给出替代链接）。**未合并不等于已验收，开发试跑不等于确认实验。**

每个实验报告保存：任务 ID、运行 ID、源码提交、数据与配置身份、随机种子、环境、预算及计费、对照组、独立验证器、主要指标、所有失败与零效应、原始数据链接、统计限制、复现命令。运行清单与协议在终评前冻结，修改新建版本，不能以结果反向改写假说。

## 5. 每次交接

开始先读取四份统一入口和任务指定报告，确认 Git 版本；结束追加研究日志、更新任务账本及当前断点，保留来源与未解问题。若不同分支同时修改当前状态，先核对、整合，禁止强推。网页 Chat 不能证明实际运行本地脚本时必须如实注明；可通过连接器读取固定 SHA、核查 blob、分支和实际提交，不能声称等同完成 CI/浏览器测试。

图谱已有生成源保持不变：docs/research-map.json 与 tools/build_research_atlas.py。首页新建的 hub-framework/hub-roadmap SVG 是独立可编辑原件，不属于旧生成产物；更改其内容时同步中英文、替代文本、任务账本与对应理论，并检查渲染。

[既有研究同步说明](../docs/RESEARCH_SYNC.md) · [贡献指南](../CONTRIBUTING.md)
