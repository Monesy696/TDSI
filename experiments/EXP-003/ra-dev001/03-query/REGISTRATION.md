# RA-3 · 预登记：主动反例与适用性（独立机制；开发诊断，非确认）

2026-11-29 · 分支 `research/exp003-ra-dev001`。**独立机制，不叠加 RA-1/RA-2；信任规则固定，主动查询效果不称信任授权增量。** **公开开发诊断，非确认；无外部审查/密封终评。**

## 1. 假说（可证伪）

- **H-RA3（主）**：固定查询预算 Q 与资源上限下，候选合同引导反例查询（candidate）相对最强标准主动查询（version-space 信息增益 info-gain）在有效覆盖（pass/n）上更大、错误率不升。**若 candidate 实证等同 info-gain，按任务书合并并报告"无新算法"**（预设可证伪零假说：Δ=0）。
- 次：info-gain vs 等 Q 随机/固定顺序补样例（主动查询相对被动补样的价值）；风险-覆盖前沿与拒答合理性。

## 2. 构造（冻结）

- 冻结候选库：小域（scene，8 对象）精确枚举一致行为版本空间（maxSize=5），**真目标不入候选分歧**；学习端只见初始公开样例 + 等预算计费 membership 查询（ev.query，独立评价器持真值）。**无返回隐藏程序/全域签名/免费反例的 oracle**。
- 条件分层：IDENT（T1，k=10 正常样例，低歧义）；FEW（T3 vs T1 冲突样例 k=6，差少数反例）；IND（冲突 k=2）；INDHARD（冲突 k=1，大版本空间）。保留 ACG-2 歧义压力测试精神（冲突样例不可辨识）。
- 四策略**共享**候选池/初始信息/Q=4/单题与全成本预算/停止拒答规则/任务机会：
  - fixed：固定字典序补样例；random：等 Q 随机查询；
  - info-gain：每步选最大分割平衡（min(inn,out)）的分歧对（成熟版空主动查询）；
  - candidate：最大分割平衡 × 结构相关权重（关系端点对优先，合同引导反例）。
- 停止/拒答：Q 耗尽后候选 >1 → 拒答；=1 → 作答（=真目标 pass，否则 wrong）；=0 → 拒答。**不以增加已作答分母或改失败定义制造高精度**；正确/错误/拒答全计入 n。

## 3. 指标/预算/统计（冻结）

主指标：固定 Q 下 pass/wrong/abstain、已作答精度 pass/(pass+wrong)、覆盖 (pass+wrong)/n、有效率 pass/n、查询数、资源单位；风险-覆盖前沿、未见反例排除（targetInVS 审计）。主预算 maxQueries=4，bCollect=60000，bQuery=20000，Btotal 硬限，maxSize=5，kIdent=10/kFew=6/kInd=2/kIndHard=1。12 独立种子块（8000–8011）配对，t(11)=2.201。阈值（开发草案）：candidate−info-gain 覆盖 CI 下界>0.05 且错误增量≤+1pp 才支持新机制；**CI 含 0 且点估计≈0 → 合并/无新算法**。次：info-gain−random/fixed 覆盖差。Holm（主+关键次），其余探索性。不以"90% 精度"为唯一验收，固定覆盖+失败代价+资源一起报告。失败/超限照实纳入。

## 4. 构念试跑

pilot（2 种子）：candidate 与 info-gain 逐条件 pass/wrong/查询数**完全相同**（结构权重未改变所选对）→ 预示合并。info-gain prec1.0、IDENT/IND/INDHARD cov0.5（Q=4 预算不足时合理拒答）、FEW cov1.0、**0 错误**；fixed/random cov0（查询浪费在非分歧对）。拒答/风险-覆盖前沿已行使。pilot 存 `runs/ra3-pilot/`。

## 5. 复现
```bash
cd experiments/EXP-003/ra-dev001/03-query
node --max-old-space-size=800 run.mjs dev-config.json runs/ra3-dev
```