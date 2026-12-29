---
up:
related:
date: 2026-05-27
source: 🟦 Anthropic Prithvi《Harness design for long-running application development》
type: permanent
---

让 generator agent 自评自己的产出**不可靠**——因为 AI 没有羞耻观（[[AI 没有羞耻观所以无法自举]]），会自信地给好评。

Prithvi 的工程解法：把"做事的 AI"和"评价的 AI"**分成两个独立 agent**，让它们对抗。

关键洞察（原话）：
> Tuning a standalone evaluator to be skeptical turns out to be far more tractable than making a generator critical of its own work.

翻译：**调教一个独立的 evaluator 让它变挑剔，比让 generator 自我批判容易得多**。

这就是 GAN-inspired 架构的工程价值——分离了"作者"和"评审"两个角色，evaluator 不再背负为自己产出辩护的心理负担，能更冷静地挑刺。

# References
- [[AI 没有羞耻观所以无法自举]] —— 根因
- [[GAN 只用在自评不可靠且后果严重的节点]] —— 推论：什么时候值得付出独立 evaluator 的成本
