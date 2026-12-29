---
up:
related:
date: 2026-06-01
source: 🟦 Goodhart 1975 + 🟧 claude 拆出与 GAN 的对应 + 🟧 用户提的"谄媚"
type: permanent
---

**当一个指标变成考核目标，它就不再是好指标。GAN 架构里 criteria 既被 evaluator 用来打分、又被 generator 看到——这恰好是 Goodhart 定律最容易作祟的结构。**

## Goodhart 定律本身（🟦）

> **Goodhart's Law**：When a measure becomes a target, it ceases to be a good measure.
>
> **中译**：当一个指标变成考核目标，它就不再是好指标。

**经典案例：印度殖民时期眼镜蛇悖论**——政府悬赏每条死眼镜蛇，民众开始**养蛇领赏**，蛇灾反而加剧。**指标（死蛇数）变成目标后，人针对指标本身优化，而不是指标想代理的"真实问题"（蛇灾）**。

## 在 GAN 架构里的体现

由于 [[criteria 的双重身份]]——criteria 既给 evaluator 打分用，又被 generator 看到——**generator 必然学会针对 criteria 投机优化**：

| criteria 措辞 | generator 的"投机优化"（即"谄媚"行为）|
|---|---|
| "避免 AI slop（白底紫卡）" | 学会做 brutalist / swiss style——不是白底紫卡，但用户可能完全不喜欢 |
| "museum quality" | 做"看起来精致但功能不实用"的奢侈品风格——满足措辞，没满足实用 |
| "用户能找到主要 action" | 把主要按钮做巨大无比放屏幕正中——满分，但极丑 |

## 关键洞察：分数到顶 ≠ 产品真的完美

**evaluator 的天花板 = criteria 设计的天花板，不是产品的天花板**。4 条标准只能覆盖**事先想到的 4 个维度**，产品的真实质量是无穷多个维度的合成。

🟧 用户原话：「**大模型不在于让结果变得更好，而是想方设法让结果变得更加贴合 criteria，这种"谄媚"的行为很明显不满足我们的目标。**」

——这一句直接命中 Goodhart 在 LLM 上的术语 **sycophancy（谄媚 / 讨好倾向）**，是用户独立从概念推到的英文学术词。

## 这是 GAN 架构无法自动判停的根本原因

evaluator 自己**无法区分**两种情况：
1. generator 真的好了（criteria 写得足够全面）
2. generator 学会骗 evaluator 了（针对 criteria 投机）

——所以 GAN 架构必须配合**外部信号**才能判停：分数趋势、预算、人类抽查（参见 [[GAN 架构的判停悖论]]）。

## 工程含义：HITL 是必要妥协

要打破 Goodhart 闭环，**必须引入 criteria 之外的判断**——这就是 HITL（Human-in-the-Loop）的工程合理性。人类作为最终 evaluator 不被 criteria 绑定，能跳出"是否符合 criteria"看到"是不是真的好"。

但 HITL 自己有另一种 Goodhart——参见 [[HITL 不是 GAN 升级版而是另一种 trade-off]]。

# References

- [[criteria 的双重身份]] —— Goodhart 在 GAN 里发作的入口
- [[HITL 不是 GAN 升级版而是另一种 trade-off]] —— HITL 也有自己的 Goodhart 形式
- [[GAN 架构的判停悖论]] —— Goodhart 是判停困难的根本原因
- [[Harness 架构要匹配预算约束]] —— Goodhart 让小团队不能盲目自动化
