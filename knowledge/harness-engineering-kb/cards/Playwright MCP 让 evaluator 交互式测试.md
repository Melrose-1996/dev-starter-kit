---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「Frontend design」段
type: permanent
---

**让 evaluator 像真实用户一样操作产品（点击、滚动、查 DOM），而不是被动看一张静态截图打分。这是 GAN 架构在前端场景能 work 的关键。**

## 静态评估 vs 交互式评估

| | 静态评估（看截图）| 交互式评估（用 Playwright MCP）|
|---|---|---|
| 评估方式 | 看一张定格图 | 启动浏览器、点击、hover、缩放、查 DOM |
| 能发现 | 排版/对比度/AI 套娃风格 | 实际可用性 / 交互态完整性 / 边界 bug |
| 漏检场景 | 按钮不能点、悬停态错误、跳转死链 | （这些都能查出来）|
| 速度 | 秒级 | 真实 wall-clock 时间（一个 full run 可达 4 小时）|
| 成本 | 低 | 高 |

## 为什么必须交互式

🟦 Prithvi 原话：

> "I gave the evaluator the **Playwright MCP**, which let it interact with the live page directly... **In practice, the evaluator would navigate the page on its own, screenshotting and carefully studying the implementation before producing its assessment.**"
>
> **中译**：我给评估者配了 Playwright MCP，让它在打分前直接和实时页面交互。实际上，评估者会自己导航页面、截图、仔细研究实现，然后才给出评估。

类比工程实践：

| 反例 | 正例 |
|---|---|
| 你做完组件，丢截图到群里："看上去挺好看的，赞 👍" | 你做完组件，丢给 QA：QA 真去点击、hover、缩放、查 DOM，挑出真实交互问题 |

## 这是 evaluator 实战中"够格干活"的最低门槛

代码层 evaluator（看 diff）+ 静态截图层 evaluator 加起来，**仍漏掉**真实用户场景里 50% 以上的 bug——按钮位置反人类、交互态缺失、加载顺序错位等。

🟦 Prithvi 在 full-stack 实验里把同一个 mechanism 搬到代码层 evaluator：让它**真去用**生成的应用——点击界面、调 API、查 DB。否则会出现 "**applications looked impressive but still had real bugs when you actually tried to use them**"（看起来惊艳但真去用就有 bug）的状况。

## 副作用：不能多模态返回视觉 → HITL 在前端场景必有人类介入

🟧 用户在 Q3 讨论中点出的实战痛点：

> 「ai 并不能用多模态的形式返回告诉你它实现的会是什么样子的视觉效果，只会通过文字告诉你大概是什么样子，你要验证只能通过实现了之后去网页看，这样其实会增加开发的成本。」

即使有 Playwright MCP，evaluator 反馈仍是**文字**——视觉评估的最终关必须人类亲眼看。这是前端 evaluator 闭环不可消除的人类介入点（HITL 的结构性必然，参见 [[HITL 不是 GAN 升级版而是另一种 trade-off]]）。

## 工程实践

- 后端代码场景：evaluator 跑测试就够了
- 前端代码场景：evaluator 必须 + Playwright，且最后一关必须人类
- 设计场景：Playwright + 人类双关，不能省略任何一个

# References

- [[GAN 架构分离 generator 和 evaluator]] —— Playwright 是让 evaluator "干活时手脚够长"的工具
- [[Sprint Contract 是 agent 工作的验收合同]] —— Sprint Contract 给 Playwright 测试目标
- [[HITL 不是 GAN 升级版而是另一种 trade-off]] —— 前端的最后一关必须人类
- [[Communication via files]] —— Playwright 测试结果通过文件回传给 generator
