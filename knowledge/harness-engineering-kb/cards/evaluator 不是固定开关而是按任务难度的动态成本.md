---
up:
related:
  - "[[承重组件常常不是你以为的那个]]"
  - "[[调教 evaluator 的代价]]"
  - "[[两类 evaluator 天花板]]"
  - "[[harness 组件是模型短板的补丁]]"
date: 2026-06-09
gate: ✅ 通过（2026-06-09，card-quality-eval N=5 全过，run 9c2bf1fa）
source: 🟦 Prithvi §142-144（全章金句 §144）+ 🟧 用户 gate 数据实证
type: permanent
---

# evaluator 不是固定开关而是按任务难度的动态成本

## 一句话（全章金句）

> 🟦「the evaluator is **not a fixed yes-or-no decision**. It is worth the cost when the task sits **beyond what the current model does reliably solo**.」（§144）
> （evaluator 不是一个固定的"要/不要"决策。当任务落在**超出当前模型独立可靠完成的范围**时，它才值这个成本。）

evaluator 该不该要，**不是一劳永逸的开关**，而是**按"任务难度 vs 模型能力"的相对位置**动态决定的成本。

## 核心：一条会移动的"能力边界线"

```
   ← 模型自己能可靠搞定 →  │  ← 超出模型能力 →
任务A   任务B   任务C        │    任务D   任务E
                          ↑
                      能力边界
（边界左：evaluator 是多余开销 / 边界右：evaluator 真带提升）
```

- 任务在**边界左**（模型自己就做对）→ evaluator 是 `unnecessary overhead`（多余开销），该省
- 任务在**边界右**（模型独立做不可靠）→ evaluator `gives real lift`（真带提升），该留
- **模型升级 = 边界右移** → 原来需要 evaluator 的任务，可能滑到左边变得不再需要

## 两个必须分清的辨析（讨论中澄清）

### 辨析 1：两个"范围"别混
- **需求范围（scope）**：planner 定的"做哪些功能"
- **能力范围（capability boundary）**：模型能不能可靠做对

§144 说的"超出范围"指**能力范围**，不是需求范围。**需求定清楚 ≠ 模型能做对**（例：DAW 需求写了"片段可拖动"，模型做成"点了没反应的空壳"——scope 内，但在能力边界外）。这条能力边界**不是事先算的，是 evaluator 实测出来的**。

### 辨析 2：验收是目的，"测出边界"是副产品
evaluator 的**核心目的永远是"验收功能做对没"**（主要矛盾）。"测出能力边界"不是它的目的，是从一堆验收结果里**反推出来的规律**。第 5 章之所以反复提"边界"，是因为它在讨论"**要不要保留 evaluator**"——而这个做减法的决策拿"边界"当尺子：功能在边界内→evaluator 验它走过场可省；在边界外→验它能救命必留。**别把"决定要不要它的尺子"误当成"它的价值"。**

## Prithvi 的实操动作（§142）

删 sprint 后，evaluator 从"每 sprint 评"改成"最后单次评一次"。理由：模型变强改变了 evaluator 有多 load-bearing——4.5 时建的任务在能力边缘（evaluator 处处有用），4.6 后边界外移（很多任务 evaluator 成了多余）。但仍在边缘的部分，evaluator 继续给 real lift。

## 🟧 用户 实战对照

用户 自家 card-quality-eval 的 5 judge，value/fabrication 在 24 张次里 0 否决——正是 §144 的活体实证：**卡片质量这些维度落在了模型能力边界内**（卡能写到落卡这步，质量早够了，judge 没东西可拦，成 overhead）；而 hypothesis/granularity 偶有否决，因为它们盯的事（身份标错/该不该拆）正在能力边界附近。**哪个 judge 该留该省，看它盯的任务在边界内还是边界外。**

## 与"组件做减法"的关系

这是 [[harness 组件是模型短板的补丁]] 的一个特例——evaluator 也是个组件，它编码的假设"模型自评不准/做不可靠"会随模型变强而**部分**过期。但它特殊在：不是非黑即白地"删/留"，而是**按任务分层动态决定**。这也是 [[承重组件常常不是你以为的那个]] 的延伸——evaluator 的承重度不是固定的，得按任务实测。

# References

- 🟦 Prithvi §142-144（evaluator load-bearing 动态化 + 全章金句）
- [[承重组件常常不是你以为的那个]] —— 承重要实测，evaluator 是动态承重的典型
- [[调教 evaluator 的代价]] / [[两类 evaluator 天花板]] —— evaluator 的其他面向
- [[harness 组件是模型短板的补丁]] —— evaluator 作为组件的做减法逻辑
