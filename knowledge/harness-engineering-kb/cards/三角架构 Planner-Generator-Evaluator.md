---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「The architecture」段
type: permanent
---

**三角架构 = Planner（规划者）+ Generator（生成者）+ Evaluator（评估者）。每个角色解决一个 GAN 双角架构在长任务上暴露的具体缺口。**

## 三个角色 + 各自要解决的缺口

| 角色 | 中文 | 干啥 | 解决什么具体缺口 |
|---|---|---|---|
| **Planner** | 规划者 | 把 1-4 句话**展开成完整产品规格** | GAN 双角架构需要用户提供详细 spec，太费人工 |
| **Generator** | 生成者 | 按 sprint 增量实现功能，每次只做一个 feature | 长任务里 AI 会失控、漏细节 |
| **Evaluator** | 评估者 | 用 Playwright 真去点击应用、按 criteria 打分 | AI 自评不可靠（[[GAN 架构分离 generator 和 evaluator]]）|

## 为什么必须有 Planner

🟦 Prithvi 原文核心：

> "I prompted it to be **ambitious about scope** and to **stay focused on product context and high level technical design rather than detailed technical implementation**."
>
> **中译**：我提示 planner 要在范围上有野心，并专注于产品语境和高层技术设计，而不是详细的技术实现。

**关键设计**：Planner 故意**不写技术细节**——防 cascading errors（参见 [[Planner 不写技术细节防 cascading errors]]）。

## 三角架构的工作流

```
"做一个 X" 一句话需求
    ↓
Planner 展开成完整 spec（含 N 个 features × M 个 sprints）
    ↓
进入每个 sprint：
    ├── Generator 提案"我要造 X、按 Y 验证"
    ├── Evaluator review 提案、双方迭代到一致 ← Sprint Contract
    ├── Generator 按合同写代码 + 自检初筛
    ├── Evaluator 用 Playwright 真去用、按合同验收
    │   失败 → bug 报告（带函数名）写文件
    │   通过 → 进入下一 sprint
    └── 全程：通过文件通信，不直接对话（[[Communication via files]]）
```

## 这套架构的本质：分工 + 制衡

- **Planner**：负责"上游方向"（产品语境）
- **Generator**：负责"中游执行"（写代码）
- **Evaluator**：负责"下游把关"（QA）

三者都是 AI，但**通过 prompt 设计赋予不同立场**——Planner 想得宽、Generator 干得细、Evaluator 挑得严。同一个底层模型在不同角色下的行为差异，是这套架构的工程基础。

## 与 GAN 的关系

GAN 双角（Generator vs Evaluator）已经能在**短任务**（前端设计）work。三角架构是 GAN 在**长任务**（全栈应用）上的扩展形态——**新加 Planner 是为了把"一句话需求"展开成"GAN 能处理的具体合同"**。

# References

- [[GAN 架构分离 generator 和 evaluator]] —— 双角基础架构
- [[Planner 不写技术细节防 cascading errors]] —— Planner 的核心设计
- [[Sprint Contract 是 criteria 颗粒度细化]] —— 三角架构的衔接 mechanism
- [[Communication via files]] —— 三角通信的底层载体
- [[Harness 成本结构杠杆 vs 体力]] —— 三角架构的成本分布
