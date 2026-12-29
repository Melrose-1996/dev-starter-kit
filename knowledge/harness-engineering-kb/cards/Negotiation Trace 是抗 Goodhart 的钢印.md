---
type: permanent
date: 2026-06-03
gate: revised  # 2026-06-03 用户 修正核心推论
source: 🟧 claude 原推论（钢印） + 🟦 用户 修正（目标隐藏）
status: revised-hypothesis  # 原钢印推论已废止
related:
  - "[[Sprint Contract 的 4 个必备槽位]]"
  - "[[Goodhart 定律在 GAN 架构里的体现]]"
  - "[[GAN 只用在自评不可靠且后果严重的节点]]"
  - "[[Communication via files]]"
  - "[[AI 评 AI 不可靠所以必须独立 evaluator]]"
---

# Negotiation Trace 的真价值是目标隐藏 ≠ 钢印效应

## ⚠️ 重要更新（2026-06-03）

**用户 修正了 claude 的原推论**——卡片标题原为「Negotiation Trace 是抗 Goodhart 的钢印」，主推论已废止：

| claude 原推论（已废止）| 用户 修正版（采纳）|
|---|---|
| Negotiation Trace = 抗 Goodhart 的**钢印效应** | ❌ "事前 vs 事后"是伪问题 |
| 思路：trace 留底让 generator 不敢事后反悔 | ❌ 论证弱 |
| 真核心 | ✅ **目标必须有，但目标必须对 evaluator 隐藏** |

## 用户 修正版完整论证

### 论证 1：目标不能没有

**反方**：「不设目标 → 不会投机」——错。

- 例：你跟 LLM 说"帮我规划旅游"（无目标）→ 模型给的方案维度爆炸，成本极高
- 例：你跟 LLM 说"帮我规划武汉 3 天五星住宿旅游"→ 模型聚焦、低成本

→ **目标必须有**，否则搜索空间爆炸。

### 论证 2：目标公开必投机

Goodhart 的活样本：
- 你直接跟 LLM 说"我要五星酒店" → 它会**附议你**任意一家"是的，五星很好"
- 这就是 sycophancy + Goodhart 同源——模型针对你明示的目标投机

→ **目标对 evaluator 公开 = 灾难**。

### 论证 3：目标隐藏的工程实现

用户 提出的最佳实践：

```
主 agent (持目标)
    │
    ├──→ sub-agent 1（盲评酒店 A）→ 返回客观评价
    ├──→ sub-agent 2（盲评酒店 B）→ 返回客观评价
    ├──→ sub-agent 3（盲评酒店 C）→ 返回客观评价
    │
    ↓
主 agent 持目标对照评价 → 判断
```

**关键设计**：每个 sub-agent **不知道你的目标是"找五星"**，只是被问"这家酒店各方面怎么样"。
- sub-agent 没法 sycophant（不知道你想听什么）
- sub-agent 没法 Goodhart 投机（不知道考核指标）
- 评分尺**真正客观**

→ 这就是**目标隐藏原则**（Goal Hiding Principle）。

### 对应到今天本对话

主 claude → 评 Q1-Q5 答题时 → 派 N=3 sub-agent (pessimist/charitable/forensic)：
- 这 3 个 sub-agent **不读 SOUL/USER**（不知道用户是谁）
- 它们**不知道你想听什么**
- 所以评分能避开 sycophancy

✅ 我们今天建的 [[learning-gate-eval]] workflow **就在用目标隐藏原则**。

## Negotiation Trace 在新推论里是什么角色？

**不是钢印**——是 **"目标谈判过程的留底"**：

- 作用 1：让 evaluator 评审时可对照"目标怎么演化"
- 作用 2：让未来 evaluator 知道哪些"目标偏好"是 ad-hoc 加的（更易受 Goodhart 攻击）
- 作用 3：让 generator 复盘时知道哪些条款是"硬约束" vs "软偏好"

→ Negotiation Trace **依然有价值**，但**价值不在"钢印"**，在**"目标演化档案"**。

## 反论自我攻击

### 反论 1：目标完全隐藏，sub-agent 答非所问怎么办？

部分目标可隐藏 + 部分透明：
- **任务范围 / 输入约束**：透明（必须告诉 sub-agent "评什么"）
- **个人偏好 / 期望答案**：隐藏（不告诉 sub-agent "我想要什么"）

### 反论 2：sub-agent 没目标也会 sycophant 主 agent

——所以**多 sub-agent 平行盲评 + 不同视角 prompt**（pessimist 偏严 / charitable 偏宽 / forensic 找 bug），互相牵制。

## 关联

- 上层：[[Sprint Contract 的 4 个必备槽位]]
- 防的病：[[Goodhart 定律在 GAN 架构里的体现]]
- 同源思想：[[AI 评 AI 不可靠所以必须独立 evaluator]] + [[GAN 只用在自评不可靠且后果严重的节点]]
- 工程化案例：今天本对话的 [[learning-gate-eval]] workflow

## 元教训

claude 原推论"钢印效应"**用了拟人化术语包装弱论证**——"事后投机成本 > 事前老实做"听着像对，**但说不清"为什么 trace 留底就能拦住投机"**。

用户 修正用 **目标隐藏原则**——直接对应 Goodhart 定律的本质（指标公开必腐化），论证强度高得多。

**反路径依赖元规则**：claude 的推论**默认应被质疑**，能挺过用户多轮 push back 的才进 cards/ 正式区。本卡保留**修正版**而非删除，正是 [[反路径依赖只能是元规则不能是 rule]] 的活样本。

