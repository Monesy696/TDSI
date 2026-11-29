# W00 历史资料、运行与审查审计

**证据层：开发历史复算／复跑，不是确认性实验。** 主线基线 `65aee50b072ac9361680c87b968f2dad0c4c7d66`；隔离 Git 仓库，Node v24.22.3，未改历史分支、未远程写入。原始科学审查见 [RA-DEV-001 主研究室审查](../../EXP-003/RA-DEV-001-REVIEW.md)。

## 历史身份

读取主线状态、理论、思想历史、开放问题、任务与成果索引、归档规范；在独立临时仓库执行 `git fetch --no-tags origin refs/pull/N/head:refs/audit/prN`（N=1…6），与索引固定 SHA 逐一匹配。此核对仅确认 PR head，不把 PR 当合并或确认；PR 1–3 未逐个复跑。

| PR | 实测 head | 本轮额外检查 |
|---|---|---|
| 1 | `be49bc751fd44549c8314c11b42324b1cb1e08ad` | 身份 |
| 2 | `490bb2be44ca10eadcc9fac63216ec693c88afb7` | 身份 |
| 3 | `aa62cd8250636dde488378fa728a292414f1ab44` | 身份 |
| 4 | `2432cadf133688f6ef9bfd42d607cab060908ae5` | CI 归档固定 gzip：SHA256 `d392ee0580de467abb3e17f541c7d1af4a32e0a565f501126970c33b68a319ee`／Git blob `cec48d9739fa026dd44ff84907147a861af5e17a`／444 JSONL 行（不是444个试验的断言）；未重做 CI |
| 5 | `660410f4058653f8a385721524a5c64497a79559` | ACG 库测试旧常量失败；单独实测现版本域 121、插入至长度4、删除产生40种结果且与旋转不交换 |
| 6 | `5b0558f035328523003099b2b219292497dede37` | 优先 RA 原始归档、测试与诊断性复现，见下 |

## 复跑

每条命令在对应旧模块目录，以登记配置和固定种子运行；输出定向到本次临时目录而不覆盖旧数据。超时由 `timeout` 控制，Node V8 上限 800 MiB（不等于进程 RSS 限制）；平台物理度量不是确定性指标。日志含实际命令。第一批使用的 `/usr/bin/time` 未安装，退出127发生在启动 Node 前；用 Bash 内建 `time` 重跑。gzip 全字节比较以解压内容为准。

| 项目 | 命令（省去临时输出路径） | 结果 |
|---|---|---|
| RA-0 | `timeout 40 node tests/run-tests.mjs` | 22/22；runner 标为负例 14 项（旧报告称 12 项）；退出0 |
| RA-1 主配置 | `timeout 180 node --max-old-space-size=800 run.mjs dev-config.json OUT` | 3012/3012行逻辑字段逐行相同；只差壁钟、CPU计时、RSS；退出0、113.9秒；[日志](audit/history-ra1-dev.log) |
| RA-1 pilot v4 | `timeout 180 node --max-old-space-size=800 run.mjs pilot-v4-config.json OUT` | 502/502 行，全部非物理字段逐行相同；物理字段502行差异，严格字节不等 |
| RA-2 dev | `timeout 180 node --max-old-space-size=800 run.mjs dev-config.json OUT` | 1868/1868 行，全部非物理字段逐行相同；物理字段1260行差异，严格字节不等 |
| RA-3 dev | `timeout 120 node --max-old-space-size=800 run.mjs dev-config.json OUT` | 192/192 行，解压字节严格相同 |
| PR5 ACG-3 | `timeout 120 node --max-old-space-size=800 routing.mjs ../acg-1/frozen-data/r1-720k-frozen.json ../acg-1/frozen-data/other-arms-frozen.json OUT` | 19,200行解压字节完全一致；除源提交外汇总一致；[日志](audit/history-pr5-acg3.log) |
| PR5 库测试 | `timeout 30 node lib/test.mjs` | 历史代码退出1；失败断言实值121、旧期待40；单独域语义诊断见日志。不是全套通过 |

完整明细：[归档日志](audit/history-ra-archives.log) · [逻辑字段比较](audit/history-logical-comparison.log) · [RA-0](audit/history-ra0-tests.log) · [RA-1 pilot](audit/history-ra1-pilot-v4.log) · [RA-2 dev](audit/history-ra2-dev.log) · [RA-3 dev](audit/history-ra3-dev.log) · [PR5 tests](audit/history-pr5-tests.log)。RA-0 的 `verify-prev.mjs` 硬编码原执行机目录，不能原样作为跨机器通用复现脚本；未将其原跑的7/7冒认为本次结果。

## 归档独立复算

主配置原始数组中的 C2: R-shared 60/72、394561单位，R-local 55/72、543665单位，F-e2e 72/72、1519890单位。RA2 future 全机会：searchValue 87/96、326297累计目标代理量；mdl 71/96、564913累计目标代理量。RA3 按种子和实验条件配对、忽略策略标签，候选与 info-gain 48/48 完全相同。这些是历史数字，不是未见族的端到端证明。复算细节附归档日志。

## 新发现与保留条件

- PR6 八份 RA 原始 gzip 均解压并成功解析为 JSON，计 11,783 行（跨不同运行的原始行数，不是独立样本数）。88 个已登记源码哈希项中 87 个从该 PR head 的冻结文件匹配；历史驱动使用 `sha256(readFileSync(...))` 将 Buffer 按字典索引的字典序对象展开后再散列，**不是裸字节 SHA-256**。审计脚本 [history-verify-archives.py](audit/history-verify-archives.py) 保留两类散列口径；W00 新登记应显式记录裸字节 SHA-256 与实际 Git blob。历史 manifest 的 `source` 是当时 HEAD，不能单凭其值恢复未提交的运行源码（例如 RA1 的 `2157891…` 不含当次 worlds.mjs）。RA2 pilot 的 `run.mjs` 在 head 与其所记源提交均未匹配，故该 pilot 不能声称完整可追溯。
- RA2 dev 不是文档描述的“pool.json、selections.json 全保存”：两者只存在于 pilot；dev summary 内有 per-seed poolHash、poolSize 与选择 ID，manifest 不含 poolHash，完整候选定义和预测中间数据未单独保存。未来须把全池、接受程序来源与每策略消融的可审计身份保存下来，不能以哈希代替可读取原件。
- RA1/RA2 的旧“固定配置逐位一致”应改为“排除壁钟时间、用户/系统 CPU 时间、峰值 RSS 后，逻辑字段可重复（嵌套 proxyUnits、hardLimit、interrupted 也相同）”。重放证实脚本和档案的可重复部分，**未**消除隐藏生成式进入候选池、全域教师反馈、独立快照/累计计量、MDL覆盖与评估隔离等缺陷。可重复的旧结果只能保留诊断标签；不同预算/其他 PR 的全量复跑不在本次核验内。
