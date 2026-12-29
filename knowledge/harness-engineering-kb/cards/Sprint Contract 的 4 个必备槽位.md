---
type: permanent
date: 2026-06-02
gate: pending  # 待 Section 4.1 gate 通过后改 ✅
source: 🟦 Prithvi §84 + §119（原文锚） + 🟧 claude 反推拆分（4 槽位框架）
related:
  - "[[Sprint Contract 是 agent 工作的验收合同]]"
  - "[[Sprint Contract 是 criteria 颗粒度细化]]"
  - "[[Negotiation Trace 是抗 Goodhart 的钢印]]"
  - "[[criteria 的双重身份]]"
  - "[[Communication via files]]"
  - "[[Playwright MCP 让 evaluator 交互式测试]]"
---

# Sprint Contract 的 4 个必备槽位

## 一句话

任何一份合格的 Sprint Contract 都包含 4 个槽位：**Scope（做什么/不做什么）+ Done Criteria（验收标准）+ Verification Method（验证手段）+ Negotiation Trace（协商痕迹）**——前 3 件是给 evaluator 用的尺，第 4 件是抗 generator 投机的钢印。

## 来源

🟦 Prithvi 文 §84 字面提供了**协商行为**和**done 标准**两个要素：

> "Before each sprint, the generator and evaluator negotiated a sprint contract: agreeing on what 'done' looked like for that chunk of work before any code was written. The generator proposed what it would build and how success would be verified, and the evaluator reviewed that proposal..."

🟦 §119 提供了**颗粒度证据**：

> "The contracts were granular—Sprint 3 alone had 27 criteria covering the level editor"

🟧 4 槽位**结构本身**是 claude 反推：把 §84 里的 "what to build / how 'done' looks / how verified / iterated until they agreed" 4 句话各自抽成独立槽位。Prithvi 原文没明确这样分类。

## 4 槽位详解

### ① Scope（边界）

| 项 | 内容 |
|---|---|
| 防什么 | scope creep（generator 顺手做沾边事，QA 失焦）|
| Prithvi 原文锚 | "what it would build" + "for that chunk of work" |
| 缺了会怎样 | sprint 失焦 |
| 保护强度 | 弱（scope 描述总能被绕回去）|

### ② Done Criteria（验收标准）

| 项 | 内容 |
|---|---|
| 防什么 | self-eval 漂移（即 §126 "Claude 自欺欺人 approve" 的根源）|
| Prithvi 原文锚 | "what 'done' looked like" + "27 criteria" |
| 颗粒度 | 必须**可逐条 Playwright 验证**，不能写"要好用"这种 |
| 保护强度 | 中（criteria 文字本身仍可被 generator 投机优化 → Goodhart 病）|

### ③ Verification Method（验证手段）

| 项 | 内容 |
|---|---|
| 防什么 | 含糊验证（evaluator "知道要验什么但不知道怎么验"）|
| Prithvi 原文锚 | "how success would be verified" + §82 "the evaluator used the Playwright MCP" |
| 形态 | 每条 Done Criterion 必须配套"用什么方式验"——点击/API 调用/SQL 查询/Playwright 脚本 |
| 保护强度 | 中 |

### ④ Negotiation Trace（协商痕迹）

| 项 | 内容 |
|---|---|
| 防什么 | **Goodhart 投机**（generator 针对 criteria 措辞投机优化）|
| Prithvi 原文锚 | "The two iterated until they agreed"（仅暗示存在迭代）|
| 形态 | generator 和 evaluator 的**谈判过程**——哪条 criterion 被改过/为什么 |
| 保护强度 | **强**——见 [[Negotiation Trace 是抗 Goodhart 的钢印]] |

## Composition over Invention 验证

4 槽位**完全复用**已有概念，0 发明：

| 槽位 | 复用了 |
|---|---|
| ② | [[Sprint Contract 是 criteria 颗粒度细化]]（3.12 子段）|
| ③ | [[Playwright MCP 让 evaluator 交互式测试]] |
| ④ | [[Communication via files]]（落到具体协商记录文件）|
| 整框架形态 | [[Sprint Contract 是 agent 工作的验收合同]]（这张卡片是 contract 的"是什么"，本卡是 contract 的"结构") |


## 与第 3 段衔接

| 第 3 段 3.12 | 本卡 |
|---|---|
| 定性：Sprint Contract = criteria 颗粒度细化 | 细化：定到 4 槽位 |
| 颗粒度从"整个实验"细化到"单个 sprint" | 形态从"一段文字"细化到"4 件套"|

## 关联

- 上层：[[Sprint Contract 是 agent 工作的验收合同]]
- 颗粒度逻辑：[[Sprint Contract 是 criteria 颗粒度细化]]
- 槽位 ④ 独立卡：[[Negotiation Trace 是抗 Goodhart 的钢印]]
- 防的病：[[AI 评 AI 不可靠所以必须独立 evaluator]] + [[Goodhart 定律在 GAN 架构里的体现]]
- 验证手段：[[Playwright MCP 让 evaluator 交互式测试]]
- 协商载体：[[Communication via files]]
