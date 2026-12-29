---
up:
related:
  - "[[harness 组件是模型短板的补丁]]"
  - "[[承重组件常常不是你以为的那个]]"
  - "[[反路径依赖只能是元规则不能是 rule]]"
  - "[[evaluator 不是固定开关而是按任务难度的动态成本]]"
date: 2026-06-10
gate: ✅ 通过（2026-06-10，card-quality-eval N=5 全过，run 3a4b5e4351993599b20cb17d1b36466b）
source: 🟦 Prithvi 第7章 What comes next §191-197（全文收官论断）
type: permanent
---

# harness 空间不缩小只移动所以工程师不会被淘汰

## 一句话（全文题眼）

> 🟦「the space of interesting harness combinations **doesn't shrink as models improve. Instead, it moves**, and the interesting work for AI engineers is to **keep finding the next novel combination**.」（§197）

模型变强，harness **不会变没用**——有趣组合的空间**不缩小，只移动**。旧组合退役，新组合涌现，AI 工程师的价值不在"掌握某套固定 harness"，而在"持续找到下一个新组合"。这是一个**永不过时的元能力**。

## 核心张力：变强 = 淘汰 harness，还是解锁新 harness？

Prithvi 把张力摆出来，两个方向同时成立（§193）：
- **一方面**：模型变强 → 边界内的旧任务它自己能做 → 那部分脚手架越来越不重要（`scaffold matters less`，可以等新模型自己解决）
- **另一方面**：模型越强 → 越有空间去做"超出模型基线能力"的复杂任务 → 这些新任务又需要新 harness（`more space to develop harnesses`）

**这不是矛盾，是同一枚硬币**：能力边界右移 → 边界内旧 harness 退役（第5章做减法）+ 边界外露出以前够不着的新任务（需要新 harness）。**战场在移动，不是消失。**

## 为什么"不会过时"——空间"移动"vs"缩小"的本质区别

- 如果空间**缩小** → harness 是夕阳技能，模型够强就不需要 → 工程师会被淘汰
- 但它是**移动** → 永远有"下一个新组合"等着被发现 → 工程师的元技能（找新组合）永不过时

这正是 [[反路径依赖只能是元规则不能是 rule]] 的同构：**具体的 harness 组合会过期（像具体 rule 会过期），但"持续找下一个组合"这个元能力不会**（像"持续质疑 rule"这个元规则不会）。

## 3 条 carry-forward 教训（全文浓缩，§195）

| # | 原则 | 对应全文哪章 |
|---|---|---|
| ① | 拿真实问题跑你的模型、读 trace、调它 | 第4章 evaluator 调教 |
| ② | 复杂任务可分解 + 给每方面派专门 agent | 第3章 三角架构 |
| ③ | 新模型来了重审 harness：剥掉不承重的、加上新能做的 | 第5章 做减法 + load-bearing |

→ 全文骨架就是这 3 句：**实验调教 → 分解派 agent → 持续重审增删**。

## 🟧 用户 实战镜像

用户 这两个月搭的学习 harness（3 evaluator workflow + gate + 落卡链 + 灯塔），从最初版一路迭代到今天（backlink 改 grep / 加 retry / 修 yaml salvage / 加 MOC 防漏）——**这就是"持续找下一个新组合"的活样本**。而且把 Prithvi 的方法论用在"学习"这个全新场景本身，就是一个"新组合"。学 harness 的终极意义不是掌握某套固定架构，是获得"持续找下一个组合"这个元能力。

# References

- 🟦 Prithvi §191-197（What comes next，全文收官）
- [[harness 组件是模型短板的补丁]] / [[承重组件常常不是你以为的那个]] —— 第5章做减法（空间移动的"退役"侧）
- [[反路径依赖只能是元规则不能是 rule]] —— 同构：具体会过期，元能力不过时
- [[evaluator 不是固定开关而是按任务难度的动态成本]] —— 能力边界移动的直接体现
