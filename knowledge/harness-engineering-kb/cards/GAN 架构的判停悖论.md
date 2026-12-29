---
up:
related:
date: 2026-06-01
source: 🟧 用户在 Q1 讨论中提出 + 🟦 Prithvi 文 plateau 段
type: permanent
---

**GAN 架构在数学上无法自动判停——分数到顶不等于产品完美，evaluator 自己说"满分"只意味着按 criteria 看是满分。"evaluation of evaluation"必须回到人类。**

## 用户提出的悖论

🟧 用户原话：

> 「我们不断通过 GAN 就是为了找到一条最完美的链路，但是真正有一天我们构建出来最完美的链路了，一次跑下来所有指标都达标，而且分数也到达天花板了，**此时却不知道是不是可以直接停止了**（明显循环轮次和预算在这种情况下是无法评估的）。」

——这个问题不是"我没听懂"，是"**行业还没解决**"。

## 第一层：evaluator 天花板 = criteria 设计天花板

**evaluator 是被 criteria prompt 出来的 AI judge。它说"满分"只意味着按 criteria 看是满分，不意味着产品真的完美。** 4 条标准只能覆盖**事先想到的 4 个维度**，产品的真实质量是无穷多个维度的合成。

类比：用一个**只懂 8px 网格 + 字号层级 + 对比度**的 QA 工具。它说"100 分通过"。但用户真打开页面，发现按钮位置反人类——QA 工具没检查这个。

## 第二层：plateau（高原期）现象

🟦 Prithvi 实测观察：

> "the evaluator's assessments improved over iterations **before plateauing, with headroom still remaining**."
>
> **中译**：评估者的打分**在达到平台期之前**会持续改善，但**还有提升空间**（headroom 即"未挖掘余量"还在）。

evaluator 知道**还能更好**，但分数就是不再上升。这时候**停还是不停**？Prithvi 没给答案。

## 第三层：Goodhart 让"分数到顶"双义

evaluator 自己**无法区分**：
1. generator 真的好了（criteria 写得足够全面）
2. generator 学会骗 evaluator 了（参见 [[Goodhart 定律在 GAN 架构里的体现]]）

——**靠 evaluator 自己判停在数学上不可能**。

## 第四层：Prithvi 的实际做法是多信号妥协

```
判停决策 = 综合
├── evaluator 分数（量化但有 Goodhart 风险）
├── 分数趋势（plateau 检测）
├── generator 自评（不可靠但有探索本能）
├── 时间/成本预算（外部硬约束）
└── 人类抽查（最后一道防线）
```

**没有一个信号能单独定输赢**。Prithvi 在 DAW 实验里就是综合判断了 3 轮 Build+QA 后停的——不是因为指标全满，是因为"整体可用 + 预算耗尽 + 人类主观觉得够了"。

## 工程哲学结论："evaluation of evaluation" 必须回到人类

**任何自动化系统都需要一个最终的人类裁判来定义"什么算成功"**。完全去掉人类介入的 GAN 架构在**数学上不可能完美**——你永远需要一个"上帝视角"判断 evaluator 自己是否在做对的事。

🟦 这呼应 Prithvi 文标题用 "**Harness design**" 而不是 "**Harness theory**"——他承认 harness 还在 design 阶段，理论不完整。**判停问题正是当前理论空白的一部分**。

## 实操含义：把判停权握在自己手里

设计 mini harness 时**显式预留判停权**：
- 不要让 evaluator 自己说"我满意了"——它没这个权力
- 设置硬性预算上限（时间/钱/轮次）作为兜底
- 关键决策点强制 HITL 介入

参见 [[HITL 不是 GAN 升级版而是另一种 trade-off]] 和 [[Harness 架构要匹配预算约束]]。

# References

- [[Goodhart 定律在 GAN 架构里的体现]] —— 判停困难的根本原因
- [[criteria 的双重身份]] —— evaluator 天花板 = criteria 设计天花板
- [[HITL 不是 GAN 升级版而是另一种 trade-off]] —— 判停最终回到人类
- [[反路径依赖只能是元规则不能是 rule]] —— 同源思想：自动化不能解决最高层的判断
