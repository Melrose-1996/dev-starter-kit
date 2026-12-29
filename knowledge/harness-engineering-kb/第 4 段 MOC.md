---
up:
related:
date: 2026-06-06
type: MOC（Map of Content / 主题地图）
gate: pending  # 8 张卡待 card-quality-eval 通过后改 ✅（当前卡在 模型服务波动，非质量问题）
source: 🟦 Anthropic Prithvi §78-§148（Sprint Contract / Evaluator / Iterating）+ 🟧 用户 工程实战（Agent 编排平台-deliverable-contract + gate）
---

> **这是什么**：第 4 段「Sprint Contract 详细机制 + Evaluator 调教 + 做减法」主题地图。第 3 段讲了 GAN 三角和 7 个真实案例（注：第 3 段 MOC 尚未单独成文，内容在学习日志 Section 3）；第 4 段钻进**评估这一环的内部机制**——契约怎么定、evaluator 怎么打分、调教要付什么代价、模型升级后怎么剪。
>
> **怎么用**：想回顾整段脉络 → 读这一份；想深挖某个观点 → 跳到对应 [[卡片]]。

---

## 故事线

第 3 段确立了 GAN 三角（generator / evaluator / planner）这个骨架。第 4 段问一个更具体的问题：**评估这一环，到底怎么做才算做到位？** 答案分四步铺开——先定契约（评什么），再定尺子（怎么打分），再认清代价（调教多贵、天花板在哪），最后学会做减法（模型变强后剪什么）。

### 一、契约层：评估的前提是先有一份白纸黑字的合同

evaluator 凭什么判"对不对"？凭一份 **Sprint Contract**。它有 4 个必备槽位：Scope（做什么）、Done Criteria（验收标准）、Verification Method（怎么验）、Negotiation Trace（协商痕迹）。前 3 件是给 evaluator 用的尺，第 4 件是抗 generator 投机的钢印。

→ 详见 [[Sprint Contract 的 4 个必备槽位]]

而第 4 个槽位 Negotiation Trace 的真价值，一开始我推论成"钢印效应"，被 用户 修正为更硬的 **目标隐藏原则**：目标必须有（否则搜索空间爆炸），但目标必须对 evaluator 隐藏（否则 Goodhart 投机必然发生）。

→ 详见 [[Negotiation Trace 是抗 Goodhart 的钢印]]（已修正为 revised-hypothesis）

### 二、尺子层：4 维评分尺 + 一票否决

契约定好后，evaluator 拿什么打分？Prithvi 给的是一套 **4 维评分尺**（产品深度 / 功能性 / 视觉设计 / 代码质量），从前面 frontend 实验的 4 条 criteria 演化而来。关键不是加权平均，而是 **每条都有硬阈值，任一维掉线 → 整个 sprint fail**。短板决定下限，不是平均分——地基塌了房子再美也不能住。

→ 详见 [[evaluator 4 维评分尺与一票否决]]

### 三、代价层：开箱即用是个烂 QA，调教很贵，而且有两层天花板

这是全段最反鸡汤的一节。Prithvi 直说 "Out of the box, Claude is a poor QA agent"——开箱即用的 evaluator 有两个病：自我说服放行（老好人）+ 只测表面。要靠"读日志→找分歧→改 prompt"的循环调好几轮。

→ 详见 [[调教 evaluator 的代价]]

就算调到位，仍有两类**性质相反**的天花板：天花板一是"没走到那个地方"（覆盖广度不够，多跑能补）；天花板二是"走到了却判不出"（判断力深度不够，多跑没用，得换更强 evaluator 或交人）。误判类型 = 用错力气。

→ 详见 [[两类 evaluator 天花板]]

那"什么时候该停止调教"？Prithvi 在预算无限的 Labs 没回答这个。用户 补上工程盲区：**停损 = 人主动画线（如≤3 轮），不等 AI 撞极限**——因为 AI 的极限你测不到，它也永远不会承认到顶。停损画圈，圈内 AI 做，圈外人接手。

→ 详见 [[停损是主动设界不是被动撞墙]]

### 四、拍板层：最危险的 sycophancy 不在 evaluator，在拍板者

调教解决的是 evaluator 这一层的漂移。但还有更隐蔽的一层：当主 agent 有权推翻 evaluator 时，主 agent 自己也会偏袒用户、找理由放水。谁来管拍板层？答案是人类兜底 + 推翻权配证据义务（推翻必须给指向具体证据的理由 + 明示 + 接受监督）。

→ 详见 [[拍板层也会 sycophancy]]

### 五、骨架层：6 个学术框架是同一条评估流水线的 6 个工位

退一步看全景：GQM、MECE、Rubric、Bloom、Prithvi planner、Prithvi evaluator 这 6 个看似无关的框架，其实是**装修验房流水线上前后相连的 6 个工位**——从"业主写期望书"到"监理签字"，缺一个工位漏一类病。它们全是"评估必须独立于被评估"这一条原则的同构表达。真案例：Agent 编排平台-deliverable-contract 只用了 4/6，POC 真摔出 3 个漏点，和缺的工位一一对应。

→ 详见 [[6 理论框架是评估流水线的 6 个工位]] + 出处速查 [[6 个评估框架的学术出处]]

### 六、维护层：方法论作者的认知上限 = 方法论的质量上限

最后一个元教训。我 2026-06-03 建 harness-design 方法论时，自己没系统学过 GQM/MECE/Rubric/Bloom，所以方法论缺了一整层学术骨架——直到真案例 stress test 才暴露。教训：任何方法论都是"作者认知的快照"，必须定期用真案例压测、主动回灌，不等下次踩坑。

→ 详见 [[方法论作者的认知上限决定方法论质量]]

---

## 串起来一句话

> **评估这一环，先有契约（4 槽位 + 目标隐藏）→ 再有尺子（4 维 + 一票否决）→ 认清代价（烂 QA 要调教、两类天花板、停损主动设界）→ 防住拍板层 sycophancy → 退一步看 6 框架是一条流水线 → 再退一步：方法论本身也会因作者认知上限而漏，得定期回灌。**

第 4 段从"GAN 骨架"钻进"评估内部机制"——每一层都对应一个具体的失效模式和它的工程对策。

---

## 卡片索引

| 卡片 | 在故事里的角色 | 层 |
|---|---|---|
| [[Sprint Contract 的 4 个必备槽位]] | 评估的契约前提 | 契约 |
| [[Negotiation Trace 是抗 Goodhart 的钢印]] | 第 4 槽位的真价值（目标隐藏） | 契约 |
| [[evaluator 4 维评分尺与一票否决]] | 打分的尺子 + 短板决定下限 | 尺子 |
| [[调教 evaluator 的代价]] | 开箱即用是烂 QA，要调好几轮 | 代价 |
| [[两类 evaluator 天花板]] | 覆盖广度 vs 判断深度，处方相反 | 代价 |
| [[停损是主动设界不是被动撞墙]] | 何时停调教（用户 补盲区） | 代价 |
| [[拍板层也会 sycophancy]] | 推翻 evaluator 的拍板者也会放水 | 拍板 |
| [[6 理论框架是评估流水线的 6 个工位]] | 6 框架同构于一条流水线 | 骨架 |
| [[6 个评估框架的学术出处]] | 上一卡的出处速查附录 | 骨架 |
| [[方法论作者的认知上限决定方法论质量]] | 方法论要定期回灌的元教训 | 维护 |

---

## 与第 3 段的承接关系

| 第 3 段建立 | 第 4 段深化 |
|---|---|
| GAN 三角（generator/evaluator/planner） | 评估这一环的内部机制怎么做 |
| Sprint Contract 是 criteria 颗粒度细化（定性） | 4 槽位 + 4 维评分尺（定到具体形态） |
| evaluator 用 Playwright 交互式测试 | 调教代价 + 两类天花板（evaluator 的极限） |
| 模型升级后 harness 可简化 | 停损 / 拍板层 / 方法论回灌（更细的工程实践） |

第 3 段是**架构 WHAT**，第 4 段是**评估 HOW + 代价 + 边界**。

---

# References

源材料：
- 🟦 Anthropic Prithvi《Harness design for long-running application development》§78-§148
- 🟧 用户 工程实战：Agent 编排平台-deliverable-contract workflow + learning-gate-eval gate

前序：
- [[第 2 段 MOC]] —— 五组件的工程哲学
- 第 3 段 MOC —— 尚未单独成文（GAN 三角 + 7 案例，内容在学习日志 Section 3）

横向：
- [[学习编排工作流全景]] —— 本段大量实战来自这套学习 harness
