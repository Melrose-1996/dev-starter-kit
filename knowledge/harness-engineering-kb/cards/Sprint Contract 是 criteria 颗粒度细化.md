---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「Sprint Contract negotiation」段 + 🟧 用户在第 2 子段总结中提出的同源洞察
type: permanent
---

**Sprint Contract 不是新概念——它是 criteria 思想（[[criteria 的双重身份]]）在 sprint 颗粒度上的具体落地。同一套"事前结构性约束 > 事后微调"思想，作用对象从"整个实验"细化到"单个 sprint"。**

## 同源关系一图看清

| 层次 | criteria（第 1 子段）| Sprint Contract（第 2 子段）|
|---|---|---|
| 作用对象 | 整个 GAN 循环的总评分尺 | 单个 sprint 的具体验收标准 |
| 时间点 | 实验启动前 | 每个 sprint 启动前 |
| 颗粒度 | 4 条总原则（如 "Originality"）| 几十条具体行为标准（如"矩形填充必须支持 click-drag"）|
| 同源思想 | 事前结构性约束 > 事后微调 | 同上 |
| 一句中文 | 磨刀不误砍柴工 | 磨刀不误砍柴工 |

## 为什么需要这一层"颗粒度细化"

光有 criteria 不够——criteria 太抽象，evaluator 拿到一个具体 sprint 产出时**不知道"这个 sprint 的 Originality 标准具体长啥样"**。

🟦 Prithvi 原话：

> "I wanted **a step to bridge the gap between user stories and testable implementation**."
>
> **中译**：我需要**一个步骤来弥合用户故事和可测试实现之间的距离**。

——Sprint Contract 就是这个**桥**。它把 criteria 这个抽象框架在 sprint 颗粒度上**具体化**为可验证的行为标准。

## 工程化形态

🟦 原文：

> "The generator proposed what it would build and how success would be verified, and the evaluator reviewed that proposal to make sure the generator was building the right thing. **The two iterated until they agreed**."
>
> **中译**：Generator 提出"我要造什么、怎么验证成功"，evaluator review 这个提案确保 generator 在造对的东西。**两者来回迭代直到达成一致**。

注意 "**iterated until they agreed**"——**两个 AI 在写代码前要反复谈到达成共识**。这不是单向的，是真正的双向 negotiation（谈判）。

## 实证：Sprint 3 有 27 条标准

🟦 Prithvi 在 RetroForge（2D 复古游戏制作工具）实验中：

> "Sprint 3 alone had 27 criteria covering the level editor"
>
> **中译**：光 Sprint 3 一个 sprint 就有 27 条标准，覆盖关卡编辑器

——27 条都是**可验证的具体行为**，比如「矩形填充工具必须支持 click-drag 填充矩形区域」。

## 工程价值：避免"写完才发现方向错"

```
没有 Sprint Contract：
  Generator 写完 → evaluator 看到产出 → 「这不是我想要的」→ 全部推倒
  
有 Sprint Contract：
  Generator 提案"造 X、按 Y 验证" → evaluator 提前 check 
  → 双方达成共识 → Generator 才开始写代码 
  → 完成后 evaluator 按 Y 验收
  → 未达标时明确知道是哪条标准没过
```

**Sprint Contract 把"主观分歧"前置到了 sprint 开始之前**——这是它最大的工程价值。

# References

- [[criteria 的双重身份]] —— Sprint Contract 是这个思想的颗粒度细化
- [[Sprint Contract 是 agent 工作的验收合同]] —— 旧卡片，本卡补充"为什么是 criteria 的细化"视角
- [[三角架构 Planner-Generator-Evaluator]] —— Sprint Contract 是 generator/evaluator 衔接的 mechanism
- [[欠拟合和过拟合]] —— ML 同构概念：验证集
