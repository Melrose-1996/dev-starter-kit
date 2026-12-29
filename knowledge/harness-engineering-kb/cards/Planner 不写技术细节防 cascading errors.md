---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「Why Planner stays high-level」段
type: permanent
---

**Planner 故意不写技术实现细节——因为前期错误的技术决策会被下游 generator 继承、放大，最终拖累整个项目。**

## 原文

🟦 Prithvi:

> "I prompted it to be ambitious about scope and to **stay focused on product context and high level technical design rather than detailed technical implementation**. This emphasis was due to the concern that **if the planner tried to specify granular technical details upfront and got something wrong, the errors in the spec would cascade into the downstream implementation**."
>
> **中译**：我提示 planner 要在范围上有野心，并**专注于产品语境和高层技术设计，而不是详细的技术实现**。这个强调是因为我担心——**如果 planner 试图在前期指定颗粒度很细的技术细节，一旦弄错，错误就会级联进下游实现**。

## 核心概念：cascading errors（级联错误）

一个早期的错误决策被下游环节继承、放大，最终导致整个系统崩溃。

例如：
- Planner 强行规定"必须用 Redux"，但项目其实不需要状态管理
- Generator 不能改这个决定，被迫围绕 Redux 设计代码结构
- 整个项目被一个早期错误拖累

## 类比：PM 与程序员的传统分工

🟩 花叔 §08 提炼：「规划者只管产品语境和高层设计，技术细节留给后面的人。」

——**PM 不该写"用 React 还是 Vue"**。PM 应该写"这个功能给谁用、解决什么问题、用户故事是什么"。技术决策留给程序员（generator）自己定。

## Planner 应该写什么 / 不应该写什么

| 应该写（产品 / 高层）| ❌ 不应该写（技术细节）|
|---|---|
| 用户故事 / 使用场景 | 用什么框架 / 库 |
| 功能模块划分 | 状态管理方案 |
| 验收成功标准 | 数据库表结构 |
| Sprint 切分顺序 | 接口字段命名 |
| 设计语言（视觉风格、调性）| 组件文件路径 |
| AI 功能融入点（"在这里嵌入 Claude"）| AI 调用的具体 prompt |

## 实例：RetroForge 实验中的 Planner 行为

🟦 Prithvi 文 Appendix 里 Planner 输出示例（节选）：

> "RetroForge - 2D Retro Game Maker Overview... combines the nostalgic charm of classic 8-bit and 16-bit game aesthetics with modern, intuitive editing tools..."

——通篇描述**产品愿景、用户群、四个核心模块（Level Editor / Sprite Editor / Entity Behavior / Test Mode）、Project Data Model（数据结构概念，但不指定数据库技术）**。

**完全没有提**：用 React 还是 Vue / 用 Postgres 还是 MySQL / 路由怎么配等。

## 实操判据：Planner 跑完之后人类必须拍板的事

| 决策点 | 为什么必须人类拍板 |
|---|---|
| 多方案中选哪一套 | AI 给方案后说不清"哪套最适合我们项目调性"|
| "跟现有项目风格保持一致"的具体含义 | AI 没看过完整项目全貌，定义不出"风格一致" |
| 跨端数据契约 | 必须人类对齐两边，AI 不能单方面定 |
| 产品取舍（每页 5 还是 10 个）| UX 取舍要看用户场景，AI 给不了 |

## 同源概念

| 概念 | 同源点 |
|---|---|
| [[criteria 的双重身份]] | 都是"事前结构性约束 > 事后微调" |
| [[Sprint Contract 是 criteria 颗粒度细化]] | 都是 sprint 开始前定标准、不让错误传到下游 |
| [[反路径依赖只能是元规则不能是 rule]] | 都是"上游决策要慎重，否则下游难纠正" |

# References

- [[三角架构 Planner-Generator-Evaluator]] —— Planner 是三角的入口
- [[Harness 成本结构杠杆 vs 体力]] —— Planner 0.4% 成本撬动整个项目方向，杠杆型
- [[Composition over Invention 组合优于发明]] —— Planner 不写技术 = 不在 Plan 阶段把技术决策固化
