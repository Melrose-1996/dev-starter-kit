---
up:
related:
date: 2026-06-01
source: 🟧 用户在 Q3 讨论中提出的洞察
type: permanent
---

**HITL（Human-in-the-Loop）不是 GAN 架构的"升级版"，是另一种 trade-off——你换掉了 AI 的 Goodhart 风险，但引入了人类的状态波动风险。两者各有死穴。**

## 反转 GAN 架构的隐含预设

Prithvi 的 GAN 架构隐含一个假设：**「独立 evaluator（哪怕是人）会比 generator 更可靠」**。

但用户在 Q3 讨论中点穿了这个假设：

> 🟧 「**AI 有的问题，人类都有，并且人类还会无限放大。**」

人类作为 evaluator 不仅有同样的偏见，还多了 AI 没有的问题——**状态依赖**。状态好就仔细，状态差就放过——AI 不会"状态差"。

## 两种 evaluator 的死穴对比

| 维度 | AI Evaluator | Human Evaluator (HITL) |
|---|---|---|
| 主要风险 | Goodhart 定律（向 criteria 投机）| 审美疲劳 + 思维定势 + 状态波动 |
| 触发机制 | criteria 措辞被 generator 利用 | 见多了类似产出，标准悄悄下降 |
| 24/7 可用 | ✅ | ❌（看状态）|
| 受偏见影响 | 受训练数据偏见 | 受个人审美 + 项目经验偏见 |
| 成本结构 | 每次 token $$$ | 时间 + 注意力 |
| **不可消除的弱点** | **过拟合到 criteria** | **状态波动 + 审美疲劳** |

## 选哪个？取决于场景，不是哪个"更好"

| 场景 | 更适合的 evaluator |
|---|---|
| 大公司 R&D、产品规模化生产 | AI evaluator（成本可摊薄、24/7）|
| 个人开发者、小团队、原型阶段 | Human evaluator（成本低、能看到 AI 看不到的真用户痛点）|
| 关键决策节点 | **不论用哪种，最终必须人类拍板**——不能信任纯自动化 |

## 工程含义

设计 mini harness 时不要默认照搬 Prithvi 的 AI-as-evaluator 方案——**问自己**：

```
1. 我的 generator 产出，"自动化打分"成本 vs "我自己看一眼"成本，谁更高？
2. 我有能力写出足够 robust 的 criteria 来抵抗 Goodhart 吗？
3. 我自己的状态波动是不是会比 AI 投机更危险？
```

三问下来，多数个人开发者场景的合理答案是 **HITL + AI 辅助**，而不是 **纯 AI evaluator**。

参见 [[Harness 架构要匹配预算约束]] —— 同源思想。

## 反路径依赖只能在意识层

承认 HITL 有死穴之后，反路径依赖（反审美疲劳、反思维定势）就成了 HITL 流程的必备配套——但这件事**不能下沉为 rule**（参见 [[反路径依赖只能是元规则不能是 rule]]）。

# References

- [[Goodhart 定律在 GAN 架构里的体现]] —— AI evaluator 的死穴
- [[Harness 架构要匹配预算约束]] —— 选 HITL 的成本理由
- [[反路径依赖只能是元规则不能是 rule]] —— HITL 的配套保鲜机制
- [[AI 评 AI 不可靠所以必须独立 evaluator]] —— 这条卡片的"独立"在 HITL 视角下要重新理解：独立 ≠ AI
