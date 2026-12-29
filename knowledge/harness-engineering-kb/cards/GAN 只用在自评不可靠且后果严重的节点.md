---
up:
related:
date: 2026-05-27
source: 🟧 个人推断（基于 🟨 Agent 编排平台 adversarial-dev.yaml 实际结构）
type: permanent
---

GAN-inspired 的对抗循环（generator vs evaluator）**不是越多越好**——每个 GAN 循环都是巨大的工程成本（多 agent + 多轮迭代 + token 消耗）。

判据：**这一步的产出，如果 AI 自我表扬过关了，会不会造成不可逆的伤害？**

| 后果 | 是否需要 GAN |
|---|---|
| 会造成不可逆伤害（如代码 bug 进生产）| ✅ 必须 GAN |
| 不会（如总结报告写得稍差）| ❌ 单 agent 跑即可 |

Agent 编排平台 adversarial-dev.yaml 印证：
- `plan`（产出 spec 文档）→ 文档稍差下游能修，**不用 GAN**
- `init-workspace`（创建目录）→ 纯机械，**不用 GAN**
- `adversarial-sprint`（产出可运行代码）→ 代码 bug 会进生产，**必须 GAN**
- `report`（总结报告）→ 写得差不影响事实，**不用 GAN**

Prithvi 原文印证：「Applications from earlier harnesses often looked impressive but still had real bugs when you actually tried to use them」——代码"看起来对"和"真的能跑"差异巨大，AI 自评只能判前者，必须有 evaluator 真去点击、真去 curl、真去测才能判后者。

# References
- [[AI 评 AI 不可靠所以必须独立 evaluator]] —— 根因
- [[Harness 五组件框架]] —— GAN 是"反馈层"的一种实现形态
