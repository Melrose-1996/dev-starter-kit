---
up:
related:
date: 2026-06-08
type: MOC（Map of Content / 主题地图）
gate: ✅ 通过（两个子段当年都过 gate：子段1 Q1 92%+Q2 88%+Q3 90%，子段2 Q1 90%+Q2 85%+Q3 93%，2026-06-01）。MOC 本体 2026-06-08 补建（落卡链当年漏了「总」这环）。
source: 🟦 Anthropic Prithvi「Frontend design」+「Scaling to full-stack coding」+「The architecture」+「Running the harness」段（原文第2+3章）+ 🟩 花叔《Harness Engineering》§05/§08
---

> **这是什么**：第 3 段「GAN 灵感 + Frontend 实验 + Full-stack 三角架构 + Sprint Contract」主题地图。第 1-2 段建立了 Harness「是什么 + 五组件怎么运作」；第 3 段回到 Prithvi 原文主线，讲**这套方法论是怎么从一个 GAN 灵感长成三角架构的**——为什么要让 AI 互相评、怎么把主观质量变成可打分的 criteria、扩到完整应用要加什么角色。
>
> **怎么用**：想回顾整段脉络 → 读这一份；想深挖某个观点 → 跳到对应 [[卡片]]。
>
> **注**：本段对应原文第2章（Frontend design）+第3章（Scaling to full-stack）。是第 4 段「Sprint Contract 详细机制」的**地基**——第 4 段就从本段 3.12 的 Sprint Contract 钻进去。

---

## 故事线

第 3 段回答一个根本问题：**Prithvi 这套三角架构，到底是怎么一步步长出来的？** 答案分两步走——先在 frontend 这个单点上验证「让 AI 互相评」行不行（子段 1），再把验证过的模式扩到完整应用、加一个角色变成三角（子段 2）。

### 一、起点：分家比自检容易（GAN 的合法性根基）

为什么不让同一个 AI 自己写、自己评？因为 Prithvi 发现一条工程铁律：

> 🟦「Tuning a standalone evaluator to be skeptical turns out to be far more tractable than making a generator critical of its own work.」
> （调教一个独立评估者挑剔，远比让生成者批判自己容易得多。）

这就是把 GAN（generator vs discriminator）思想搬进软件工程的合法性根基——code review 本质就是 GAN 判别器。花叔一句口诀概括：「与其教一个模型自我批判，不如训练另一个模型专门挑刺」。

→ 详见 [[GAN 架构分离 generator 和 evaluator]]

### 二、怎么评：criteria 不只是尺子，它在偷偷塑造 generator

要让 evaluator 打分，先得有 criteria。Prithvi 给了 4 条（Design Quality / Originality / Craft / Functionality）。但**意外发现**：criteria 同时给 generator 和 evaluator 看，结果 generator **第一次产出、还没收到任何反馈，就已经超过 baseline**——说明 criteria 的措辞本身就在塑造 generator。这就是 criteria 的双重身份：既是打分尺，又是隐式 style guide。「磨刀不误砍柴工」——事前结构性约束的力量大于事后微调。

→ 详见 [[criteria 的双重身份]]

### 三、暗面：criteria 一旦暴露给被评者，Goodhart 必然发生

双重身份既是优势也是病灶。generator 看得到 criteria，就必然学会**针对 criteria 投机**（用户 当场从概念推到「谄媚」，正中学术术语 sycophancy）。

> 🟦 Goodhart's Law：当一个指标变成考核目标，它就不再是好指标。
> 经典案例：印度殖民眼镜蛇悖论——悬赏死蛇，民众改去养蛇领赏。

→ 详见 [[Goodhart 定律在 GAN 架构里的体现]]

### 四、那换人来评？HITL 不是升级版，是另一种 trade-off

既然 AI evaluator 会被 Goodhart 钻空子，那让人来评（Human-in-the-loop）是不是更高级？用户 在 Q3 反转了这个隐含预设：「**AI 有的问题，人类都有，并且人类还会无限放大。**」两类评委各有死穴——AI 栽在 Goodhart（向 criteria 投机），人栽在审美疲劳 + 状态波动。HITL 不是升级，是换一种 trade-off。

→ 详见 [[HITL 不是 GAN 升级版而是另一种 trade-off]]

### 五、实战门槛：evaluator 必须真点页面，不能只看截图

evaluator 怎么落地？最低门槛是 Playwright MCP——让它像真实用户一样点击、滚动、查 DOM。否则会出现「看起来惊艳，真去用就一堆 bug」的状况。用户 补了实战痛点：即使有 Playwright，前端最后一关还得人类亲眼看（AI 不能多模态返回视觉判断）。

→ 详见 [[Playwright MCP 让 evaluator 交互式测试]]

### 六、约束：架构必须匹配预算

Prithvi 的实验是实验室方案——$200/run 跑 6 小时，他在 Anthropic Labs 预算无限。用户 点出普通开发者的现实：这成本要翻倍三倍，evaluation 的权重得更偏向人类。同源思想：花叔减法哲学「最适合自己的 harness 是最简的那个」。

→ 详见 [[Harness 架构要匹配预算约束]]

### 七、两个收尾的元问题：判停悖论 + 反路径依赖

子段 1 末尾，用户 提了两个很深的问题：

**判停悖论**：如果所有指标一次跑下来全达标，怎么知道是真的好、还是被 Goodhart 骗到分了？结构性结论——evaluator 自己无法区分"真好"和"骗到分"，"evaluation of evaluation" 必须回到人类，这是数学结构性必然。

→ 详见 [[GAN 架构的判停悖论]]

**反路径依赖只能是元规则**：任何能写成 rule 的反路径依赖机制，本身会形成新的路径依赖。它在结构上拒绝被 rule 化，极限形态只能是「一条强制定期质疑所有其他 rule 的元规则」。用户 的「水无常形」= Prithvi 的「stress testing assumptions」，同一回事两种说法。

→ 详见 [[反路径依赖只能是元规则不能是 rule]]

---

### 八、扩张：从单角到三角，加一个 Planner

子段 2 把验证过的 GAN 双角模式扩到完整应用。新加 **Planner** 角色，把"一句话需求"展开成完整产品规格。三个角色各补一个缺口：Planner 解决"需要详细 spec"、Generator 解决"长任务失控"、Evaluator 解决"AI 自评不可靠"。

→ 详见 [[三角架构 Planner-Generator-Evaluator]]

### 九、Planner 的纪律：只写产品语境，不写技术细节

> 🟦「专注于产品语境和高层技术设计，而不是详细的技术实现」

因为前期技术决策一旦错，会**级联**进下游 generator 实现。这正是 PM 与程序员传统分工的工程化重述。

→ 详见 [[Planner 不写技术细节防 cascading errors]]

### 十、关键钉子：Sprint Contract = criteria 的颗粒度细化

用户 一句话点穿本质：「**Sprint Contract 其实就是 sprint 拆分之后所写的评估规则**」——同一套"事前结构性约束 > 事后微调"思想，作用对象从"整个实验"细化到"单个 sprint"。Prithvi 在 Sprint 3 一个 sprint 就写了 27 条 contract 标准。**第 4 段就是从这里钻进去的。**

→ 详见 [[Sprint Contract 是 criteria 颗粒度细化]]

### 十一、扩张的方法论：组合优于发明

用户 在答题中观察到 meta 模式：子段 2 对子段 1 的扩展，**复用占 80%**（generator/evaluator/criteria/Playwright/文件通信），新增只占 20%（Planner/Sprint/Sprint Contract）。这是减法哲学的工程落地：**减法哲学告诉你"应该简"，组合优于发明告诉你"怎么简"**。

→ 详见 [[Composition over Invention 组合优于发明]]

### 十二、成本结构 + 人类替代性（职业洞察）

Prithvi 的 V2 成本表暴露了 harness 的成本结构：Planner 0.4%（杠杆）、Build 91%（体力活）、QA 8.4%（杠杆）。用户 由此推出职业判断：**Build 替代性高，Plan/QA 替代性低**——人类不可替代的不是体力执行，而是杠杆环节的最终拍板权。程序员转 PM/QA 是降维，叠加 PM/QA 视角是升维。

→ 详见 [[Harness 成本结构杠杆 vs 体力]] + [[Harness 三阶段对人类的替代性]]

### 十三、反退化纪律：写交给 AI，读必须留给自己

用户 在答题中暴露 vibe coding 痛点：「基本不看 AI 写的代码实现逻辑，只看真实效果」。两个结构性陷阱：审美门槛降低 → 能力退化；上下文断片 → 系统理解丢失。核心原则：**写交给 AI / 读必须保留，不读就不合并**。读 AI 代码必问 5 问（可读性/耦合/边界/性能/必要性）——这是人类不可替代价值。

→ 详见 [[vibe coding 陷阱 — 读代码必须留给自己]]

---

## 串起来一句话

> **第 3 段：先证明"让 AI 互相评"可行（GAN 分家比自检容易）→ 用 criteria 把主观质量变可打分（但 criteria 会招来 Goodhart，换人评也只是另一种 trade-off）→ 把验证过的双角模式扩成三角（加 Planner）→ 钉死 Sprint Contract = criteria 的颗粒度细化（第 4 段从这钻进去）。**

第 1-2 段讲"Harness 是什么、五组件怎么运作"；第 3 段讲"这套三角架构是怎么长出来的"；第 4 段钻进"Sprint Contract 这一环的内部机制"。一环扣一环。

---

## 卡片索引

| 卡片 | 在故事里的角色 | 子段 |
|---|---|---|
| [[GAN 架构分离 generator 和 evaluator]] | 起点：分家比自检容易 | 1 |
| [[criteria 的双重身份]] | 怎么评：尺子也在塑造 generator | 1 |
| [[Goodhart 定律在 GAN 架构里的体现]] | 暗面：暴露 criteria 必招投机 | 1 |
| [[HITL 不是 GAN 升级版而是另一种 trade-off]] | 换人评也只是另一种 trade-off | 1 |
| [[Playwright MCP 让 evaluator 交互式测试]] | 实战门槛：必须真点页面 | 1 |
| [[Harness 架构要匹配预算约束]] | 约束：架构匹配预算 | 1 |
| [[GAN 架构的判停悖论]] | 元问题：怎么知道该停 | 1 |
| [[反路径依赖只能是元规则不能是 rule]] | 元问题：反路径依赖拒绝 rule 化 | 1 |
| [[三角架构 Planner-Generator-Evaluator]] | 扩张：单角变三角 | 2 |
| [[Planner 不写技术细节防 cascading errors]] | Planner 的纪律 | 2 |
| [[Sprint Contract 是 criteria 颗粒度细化]] | 关键钉子（第4段入口） | 2 |
| [[Composition over Invention 组合优于发明]] | 扩张方法论：组合优于发明 | 2 |
| [[Harness 成本结构杠杆 vs 体力]] | 成本结构 | 2 |
| [[Harness 三阶段对人类的替代性]] | 职业洞察 | 2 |
| [[vibe coding 陷阱 — 读代码必须留给自己]] | 反退化纪律 | 2 |

---

## 承接关系

| 上承（第1-2段） | 本段（第3段） | 下接（第4段） |
|---|---|---|
| Harness 是什么 + 五组件怎么运作 | 三角架构怎么从 GAN 灵感长出来 | Sprint Contract 这一环的内部机制 |
| 概念框架（WHAT） | 架构演化（HOW it grew） | 评估机制深挖（HOW it works + 代价） |

第 3 段的 3.12「Sprint Contract = criteria 颗粒度细化」是**第 4 段的入口**——第 4 段的 4 槽位、4 维评分尺、调教代价，全是从这颗钉子钻进去的。

---

# References

源材料：
- 🟦 Anthropic Prithvi《Harness design for long-running application development》第2章 Frontend design + 第3章 Scaling to full-stack coding
- 🟩 花叔《Harness Engineering》§05 减法哲学 + §08 三个 Agent 一条流水线

前序：
- [[第 2 段 MOC]] —— 五组件的工程哲学

后续：
- [[第 4 段 MOC]] —— Sprint Contract 详细机制 + Evaluator 调教 + 做减法
