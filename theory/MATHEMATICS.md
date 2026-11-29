# 历史公式与初期数学候选

历史公式保留在 [4.0 原始文稿](../versions/4.0/originals/manuscript.txt)、[PDF](../versions/4.0/originals/TDSI-4.0.pdf) 和[后续对话](../sources/transcripts/4.0-through-post-4.3.md)。以下索引保留出处，并为首轮实验补充一个可审查的定义。

## 4.0 公式索引

| 编号 | 内容 | 原件章节 |
| --- | --- | --- |
| 01–02 | 二项证据累计、可靠性估计和风险／适用域授权 | 03 关联发现与动态信任 |
| 03–04 | 库与数据合计描述长度、可生成且可校验的问题等价类 | 04 多维递归抽象与处理单元 |
| 05–06 | 知识、问题、抽象增量的探索价值，及学习价值函数 | 05 潜伏抽象与探索价值 |
| 07–08 | 目标合同与预算下目标选择 | 06 内部想象与自主目标 |
| 09 | 独立损失、基线差值 | 07 双循环与现实锚定 |
| 10–11 | 断点续接率 CC、CART 再生率 CRR | 08–09 |
| 12–14 | 全状态元组、外部协议保护的事务提交、元策略选择 | 10 底层架构与状态演化 |
| 15–16 | 有界枚举候选数、Brier 分数 | 11–12 |

## 4.1–4.3 的新增表达

- 4.1 定义候选单元为 $(F_i,B_i,E_i,D_i,C_i,\sigma_i)$，以 Beta 后验估计可靠性，用 $\text{开销}+(1-q)\text{失败损失}$ 比较直接调用与再验证，给出等预算可解集合。来源 turn-07-assistant。
- 4.2 分开当前相关性与情境可靠性，给出用 $\lambda\log(t_{ij}+\epsilon)$ 调整注意力 logits 的候选方式。定义 $u=\Phi(H)$，使抽象算法 $\Phi$ 可独立于授信。向下信任估计执行成功，向上信任估计探索带来独立验证增量。来源 turn-08-assistant。
- 4.3 使用 $u_i=(F_i,B_i,E_i,T_i,D_i)$，候选生成 $\mathcal C$ 与验证 $\mathcal V$ 分开。提出用注意力特征 $a$ 与情境 $x$ 估计 $\hat T=\Psi_\theta(a,x)$，并用反例说明 $B\circ A\ne A\circ B$。授权集合在实际实现需能增减。来源 turn-09-assistant。

## 本轮工程候选

令 $u=(id,v,f,\mathcal D,\mathcal E,\mathrm{deps})$ 表示节点版本。$f$ 是带类型的能力接口，$\mathcal D$ 是适用域，$\mathcal E$ 是证据和反例，依赖记录具体版本。组合 $r=(u_{1:k},\pi,x)$ 明确节点版本、顺序／路由 $\pi$ 和上下文 $x$。在冻结的评估协议 $\Pi$ 下定义结果 $Y=1$ 为通过该合同。

$$
p_{u,x}\mid s,f_{\rm miss}\sim\mathrm{Beta}(\alpha_0+s,\beta_0+f_{\rm miss}),
\qquad q_{u,x}=F^{-1}_{p_{u,x}}(\gamma).
$$

统计单元是独立试验簇。Beta–Bernoulli 模型假设同一上下文内试验簇可交换，且共享成功率。4.0 的加权更新属于候选近似。强相关运行、分布漂移以及证据加权需要另行校准。配置 $\Pi$ 记录 $\gamma$、先验、失效规则和置信阈值。

$$
\operatorname{Auth}_{\Pi}(u,x,t) =
\mathbf1\{n \ge n_{\min},\ q_{u,x}\ge\tau(x),\
x\in\mathcal D,\ \operatorname{Risk}(u,x)\le\rho(x),\
\operatorname{DepsOK}(u,x,t),\ \operatorname{EvidenceValid}(u,x,t)\}.
$$

当反例、过期或依赖版本变化使某个谓词失效时，调用路由阻断该版本并排入复核。$r$ 的成功概率要从其组合测试或形式验证获得。即使 $A(x)=x+1$ 与 $B(x)=2x$ 均通过原语验证，$B(A(3))=8$ 与 $A(B(3))=7$ 对应用途不同。

离散原型以冻结的语义等价判定 $[q]_{\sim_\Pi}$ 去重。令预算为可比较的向量 $\mathbf B$，$C$ 包括模型调用、符号搜索和独立评估。

$$
\mathcal P_t(\mathbf B)=
\{[q]_{\sim_\Pi}: q\in\mathcal Q_{\rm locked},\
C_t(q)\preceq\mathbf B,\ \operatorname{Valid}_{\Pi}(q,t)=1\}.
$$

报告新增 $|\mathcal P_t\setminus\mathcal P_0|$ 与遗忘 $|\mathcal P_0\setminus\mathcal P_t|$。把可复核的新问题单独计数。试验中的预算从冷启动累计。对照实验的原始预算向量优先展示，增长率分母仅用预先声明的单位。

抽象价值记录为 $\Delta L$、后续可复用性、问题/能力收益和维护成本的多目标量。在未来使用未知时，以小额探索资源重新评估 LAU。所有权重在开发集上固定后才进入终测。[实验协议](../experiments/PROTOCOL.md)
