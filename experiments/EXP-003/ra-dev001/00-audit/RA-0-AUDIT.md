# RA-0 · 方法学与实现修复审计

2026-11-29。分支 `research/exp003-ra-dev001`，入场 main `40984dd`（任务书书写 `1f27c86`；按"重新核对最新实际提交"采用最新 `40984dd`，差异仅为 RA 协议登记提交）。固定原件：PR#5 头 `660410f`（只读 worktree `TDSI-ref-pr5`）、冻结源 `12ff115`（`TDSI-frozen-m1dev002`）、PR#4 头 `2432cad`（`TDSI-ref-pr4`）。

**结论：RA-0 门槛通过（测量有效）。** 新基础设施 22/22 测试通过（含 12 项必须拒绝的负例）；上轮固定原件核验 7/7 通过；发现并如实记录 1 项 PR#5 低危缺陷（F1，过时测试常量，不影响 ACG-5 数据）。

## 1. 修复项与证据

| 审查缺口 | 实现 | 测试证据（tests/run-tests.mjs） |
| --- | --- | --- |
| 跨域同名 D（§2.5） | `lib/identity.mjs`：标识=域+名+semver+类型；仅名查找抛 `NAME_ONLY_FORBIDDEN`；`lib/relsem.mjs`/`relsem-alt.mjs`：base 节点可带域限定，跨域求值抛 `RELATION_DOMAIN`/`ALT_DOMAIN_MISMATCH` | T6（两域 D 语义不同、跨域声明拒绝）、T4（跨域限定候选被独立评价器拒绝） |
| 非法绑定/局部 null（§2.5） | `bindParams` 缺失/多余/越界/类型/域全部显式抛错；`lib/validate.mjs` 五阶段管线任一步失败返回 `{ok:false,stage,code}`，行为表逐行合法性断言 | T5、T5b、T11 |
| DAG/依赖/展开界（§2.5） | `checkDAG` 环/缺依赖；`expand` 逐层 owner 依赖校验、节点/深度硬界 | T7、T8、T9、T12 |
| 语义版本失效（§2.1） | `VersionedCache.bumpVersion` 丢弃引用旧版本的全部缓存条目 | T10（dropped=1） |
| 独立评价器被忽略（§2.2） | `lib/evaluator-host.mjs` 独立进程持隐藏真值，用**另一算法**（布尔矩阵 `relsem-alt.mjs`）；`validateCandidate` 强制调用（无评价器→`NO_EVALUATOR`）；全调用审计日志；hello 只公开 schema 不含任何对 | T2（日志含 validate 调用）、T17、T20、T19（计费查询） |
| 只查正常运行（§2.2） | 负例：故意错误规则、合法但不适用、非法对世界、缺参/越界 | T3（equal=false）、T4、T11、T5b |
| 固定池随轨迹漂移（§2.3） | `lib/freeze.mjs`：池身份=canonical JSON SHA-256；深冻结；篡改→`CONTAMINATION` | T13 |
| bits 冒充计算（§2.6） | `lib/resources.mjs`：`OP_COSTS` 命名操作计价表；未定义操作抛 `UNDEFINED_OP`；learning/probe/deploy 三账本分离；物理 CPU/墙钟/峰值 RSS 单列 | T16、T18 |
| 硬限事后监测（§2.6） | `Ledger.charge` 越界**前**抛 `BudgetInterrupt`；中断留痕；检查点恢复携带已花费（不退款） | T14（spent=50=limit，第 51 次拒绝）、T15 |

两套语义实现与手算小例一致（T1/T1b：compose(R,S)={(p1,p2),(p2,p2),(p3,p4)} 等）。**同作者不同算法≠外部独立人员**，按任务书口径声明。

## 2. 上轮固定原件核验（00-audit/verify-prev.mjs → verify-prev-output.json）

| 检查 | 结果 |
| --- | --- |
| PR#5 头身份 | 本地==远端==worktree==`660410f` ✓ |
| manifest 代码哈希 | **22/22 一致**。acg-4 两份 manifest 的 worlds.mjs 哈希（`c5eff132…`）对应 ACG-4 运行时版本，按 manifest source 提交 `f9cc7cd` 回退核验一致；PR#5 头的 `95b5ab52…` 是 ACG-5 扩展版——**版本差异显式记录，非篡改** |
| 归档原始数据 | `5c79ae92:run-46246335371-1/original.jsonl.gz` SHA-256 `d392ee05…`、blob `cec48d97…` 与 ACG-0 审计记录一致 ✓ |
| 冻结测试重跑 | 4/5；失败项诊断为 F1（见下） |
| ACG-3 代表性复跑 | scratch 副本运行 69.5 s；summary（除 source 字段）与 **19,200 行 raw 逐位一致** ✓ |

范围限制：acg-2/acg-3 运行目录无 manifest.json，代码身份仅由 git 提交同一性保障（acg-3 另有代表性复跑覆盖）；冻结 worktree `12ff115` 内的 `run-46246215070-1` 是更早归档，gzip 字节流与 `5c79ae92` 归档不同（解压内容各自与其 hashes.json 一致），ACG-0 审计参照的是后者。

### F1（低危，已诊断，未修改 PR#5）

PR#5 `lib/test.mjs` 测试 3 断言旧 strings 世界常量（40 状态、`step('abc',P)==='abc'`）；ACG-5 已把世界扩展为 121 状态、长度上限 4（`step('abc',P)==='abca'`）。扩展世界的语义性质（非单射 40<121、非交换、step 律）经独立断言**全部成立**；ACG-5 manifest 哈希与扩展版一致、独立复跑 0 差异，故判定为**过时测试常量**而非数据/语义损坏。修正补丁见 `proposed-pr5-test-fix.patch`（供主研究室决定，RA 分支不动 PR#5）。

## 3. 资源计量定义（RA-1/2/3 共用）

- 代理单位=一次命名逻辑操作（`OP_COSTS`：join 探测、逆对、集运算元素、类型测试、节点求值、绑定检查、候选形成 8、独立验证 16、成员查询 4、索引插入 2/ lookup 1、展开节点、维护 2/回合、存储 4/条目）。**不是 CPU 时间，不是 bits。**
- 物理量：墙钟、user/sys CPU、峰值 RSS（`process.resourceUsage`），与代理量分列。
- 三账本：learning（源学习/候选形成）、probe（开发探测）、deploy（最终推理）；硬限在 charge 时强制，中断/恢复/污染检查见 T14/T15/T13。

## 4. ACG-6 阻塞规则校正（任务书 RA-0.4）

旧 `acg-6/BLOCKED.md` 把"抽象正收益"当前置条件，与任务书不符。**校正后的前置**：
1. 因子机制可区分（信任/抽象各自有可识别的独立效应测量）；
2. 评价与成本可信（独立评价器实际调用、完整资源账本——本 RA-0 已交付）；
3. 固定评价与无信息泄漏。

**零/负效应同样可进入公平 2×2**；不为获得正向因素改造任务。当前仍缺外部独立审查与密封终评，信任协同 2×2 维持阻塞（本轮不启动）。ACG-5 R1−E 采用最终 v2 **−1.33 [−2.92,0]**；旧 BLOCKED 中的不一致数字保留来源不改写历史。

## 5. 偏离与失败记录

- 新基础设施代码经 3 轮调试：① `expand` 不理解关系表达式 l/r/c 节点形状；② 展开递归误用顶层 deps 校验子层依赖；③ 跨域 base 需显式域限定才能被独立评价器拒绝。均为 RA 新代码修改，git 历史可查，不涉及任何实验数据。
- verify-prev 脚本自身修正 2 处：manifest 模块目录解析（3 层上溯）；归档原始数据应查 `5c79ae92` 的 `run-46246335371-1` 而非冻结 worktree 的早期 run。
- 无付费算力；全部运行于 2 vCPU/4 GB 免费 VM。

## 6. 复现

```bash
cd experiments/EXP-003/ra-dev001
node tests/run-tests.mjs        # 22/22
node 00-audit/verify-prev.mjs   # 7/7（含 ~70 s ACG-3 复跑）
```