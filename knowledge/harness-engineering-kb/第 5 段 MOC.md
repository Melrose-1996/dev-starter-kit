---
up:
related:
date: 2026-06-10
type: MOC（Map of Content / 主题地图）
gate: ✅ 第6章 gate Q4过/Q3实质对/Q1Q2补讲ack；第7章收官章。本段 2 张卡均 card-quality-eval N=5 真通过。
source: 🟦 Anthropic Prithvi 第6章 Results from the updated harness + 第7章 What comes next（§148-197）
---

> **这是什么**：第 5 段「更新后 harness 的实战结果 + 未来展望」主题地图，也是 **Prithvi 全文的收官段**。第 5 段（第6章）讲第5章瘦身后的 harness 真跑一个 DAW 的结果；第 7 章退一步问"模型一直变强，harness 这件事会不会过时"。
>
> **怎么用**：想回顾收官脉络 → 读这一份；想深挖某观点 → 跳到对应 [[卡片]]。
>
> **注**：本段对应原文第6章（L148）+第7章（L191）。是 Prithvi《Harness design》全文 7 章的终点。

---

## 故事线

第 5 章讲完"怎么给 harness 瘦身"（删 sprint/留 planner/evaluator 变动态），剩两个问题没答：**瘦身后真跑效果如何?**（第6章）和 **模型一直变强，这套东西会不会过时?**（第7章）。第 5 段把这两个收官问题答完。

### 一、实战验证：瘦身后的 harness 真跑一个 DAW（第6章）

Prithvi 用一句话 prompt 造了个 DAW（数字音频工作站），跑出一份精确账单：Planner $0.46（杠杆）/ Build $114（体力，逐轮腰斩 $71→$37→$6）/ QA 每轮 $3-4，总 $124.70。

两个验证：
1. **删 sprint 是对的**：builder 连贯跑 2 小时**不需要 sprint 拆分**——第5章"假设过期论"被真跑坐实（"模型 hold 不住长任务"对 Opus 4.6 过期）。
2. **build 边际递减的真根因**：不是"模型学会了"（模型侧），是"**产品骨架第一轮建好**"（产品侧）——后续只补 last-mile，task complexity 下降。（已被 [[Harness 成本结构杠杆 vs 体力]] 覆盖。）

### 二、QA 仍有价值：抓出"做成空壳"的功能（第6章核心）

瘦身后 QA（evaluator）还有用吗?有。QA 两轮抓出 spec 要求却被做成 **stub-only（空壳）** 的功能：录音按钮能切换但没真录、片段不能拖。

这暴露了模型的一个本质问题——**命令式执行**：让它做"按钮"，它做了按钮这个**手段**，没理解"按钮要能交互"这个**目的**，而且它自己不觉得没做完。用户 镜像案例：让注释接口，模型只注释，没想"目的是隐藏不可用功能"。

→ 详见 [[模型命令式执行不想目的所以会做出空壳]]（含优化三招：带意图/先复述/真用一遍，对应 harness 三角的三个角）

> 厘清：spec 写了没做到 = bug（QA 抓），不是"锦上添花"；锦上添花来自 planner 主动扩 scope，不是 QA。

### 三、收官论断：harness 空间不缩小只移动（第7章 = 全文题眼）

最后 Prithvi 回答"模型变强 harness 会不会过时"：

> 🟦「the space of interesting harness combinations doesn't shrink as models improve. Instead, it moves.」（§197）

模型变强 → 能力边界右移 → 边界内旧 harness 退役（第5章做减法）+ 边界外露出新任务（需要新 harness）。**战场在移动，不是消失。** AI 工程师的价值不在掌握某套固定 harness，在"持续找下一个新组合"——一个永不过时的元能力。

3 条 carry-forward 教训（全文浓缩）：① 实验调教模型 ② 复杂任务分解派 agent ③ 新模型来了重审 harness 增删组件。

→ 详见 [[harness 空间不缩小只移动所以工程师不会被淘汰]]

---

## 串起来一句话

> **瘦身后的 harness 真跑 DAW 验证了"删 sprint 对了"（builder 不拆也连贯跑 2 小时），QA 仍在抓"命令式执行造成的空壳"（模型只做手段不想目的）；退一步看，模型再强 harness 也不过时——空间不缩小只移动，"持续找下一个新组合"才是 AI 工程师永不过时的元能力。**

第 5 段是全文终点：第6章用真实账单+QA 反馈验证瘦身，第7章把整篇升华成一个不会过时的元判断。

---

## 卡片索引

| 卡片 | 在故事里的角色 | 章 |
|---|---|---|
| [[模型命令式执行不想目的所以会做出空壳]] | QA 抓空壳的根因 + 优化三招 | 第6章 |
| [[harness 空间不缩小只移动所以工程师不会被淘汰]] | 全文题眼：元能力不过时 | 第7章 |

（成本结构/杠杆-体力被第3段 [[Harness 成本结构杠杆 vs 体力]] 覆盖，本段未重落。）

---

## 与前序的承接关系

| 前序 | 第 5 段（收官） |
|---|---|
| 第4段：怎么搭 harness + 调教代价 + 做减法 | 瘦身后真跑结果 + 为什么这事不过时 |
| 第5章：删 sprint/evaluator 变动态（理论） | 第6章：DAW 真跑验证（实证） |
| 全文：怎么搭/调/拆 | 第7章：为什么值得一直做下去（升华） |

---

# References

源材料：
- 🟦 Anthropic Prithvi《Harness design for long-running application development》第6章 Results + 第7章 What comes next（§148-197）

前序：
- [[第 4 段 MOC]] —— Sprint Contract 详细机制 + 调教代价 + 做减法

全文 MOC 链：[[第 1 段 MOC]] → [[第 2 段 MOC]] → [[第 3 段 MOC]] → [[第 4 段 MOC]] → 第 5 段 MOC（本篇，收官）
