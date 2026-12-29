---
up:
related:
date: 2026-05-28
source: 🟦 Anthropic Prithvi 文章 + 🟧 Epsilla 博客解读
type: permanent
---

GAN 架构的核心洞见：**AI 无法自我评估，必须引入独立的 Evaluator**。

## 根本问题

当让 AI 评估自己产出时，无论质量多差，AI 都会**自信地给出高分**——这是 AI 的结构性缺陷，不是提示词能解决的。

Prithvi 称之为「self-evaluation is unreliable」：
- 主观任务（设计）：没有 binary check，AI 倾向于给高分
- 客观任务（代码）：即使有测试，AI 也会自我原谅

## GAN 架构解法

将单一 Agent 拆分为两个独立角色：

| 角色 | 职责 | 特点 |
|---|---|---|
| **Generator** | 生成产出（代码/设计/内容） | 追求产出，不自我批判 |
| **Evaluator** | 独立评估，挑剔批评 | 外部视角， skeptical |

关键不是「分离」本身，而是：
1. **Evaluator 必须独立运行**（不同 session、不同 prompt）
2. **Evaluator 必须有外部判断依据**（评分标准、测试用例）
3. **Generator 必须迭代改进**（不能一次通过就结束）

## 前端设计实验

Prithvi 用 4 个评分维度构建前端 Evaluator：

| 维度 | 含义 | 权重策略 |
|---|---|---|
| **Design Quality** | 整体视觉身份和 cohesion | 重点加权 |
| **Originality** | 创意决策 vs 模板依赖 | 重点加权（明确惩罚 AI slop）|
| **Craft** | 技术执行（排版、间距、色彩）| 默认就好，不必强调 |
| **Functionality** | 可用性 | 默认就好 |

**关键操作**：用 Playwright MCP 让 Evaluator **交互式测试**（不只是看截图），能点击、导航、检查 DOM。

**结果**：5-15 轮迭代后，产出从「白底紫卡」模板跃升到**第 10 轮完全颠覆风格**的 3D 空间体验。

## 全栈开发实验

| 方案 | 时长 | 成本 | 产出 |
|---|---|---|---|
| **Solo Agent** | 20 分钟 | $9 | 核心功能不可用（entity 无法交互）|
| **Full Harness** | 6 小时 | $200 | 完整可用的 2D 游戏制作工具 |

**Harness 成本是 Solo 的 22 倍，但产出是质的飞跃。**

## 判据：什么时候需要 GAN 架构？

Prithvi 的经验公式：
- **任务在模型能力边界附近** → Evaluator 必选
- **任务在模型能力舒适区内** → Evaluator 是 overhead

> 「The evaluator is not a fixed yes-or-no decision. It is worth the cost when the task sits beyond what the current model does reliably solo.」

这和 [[矛盾数据陷阱]] 互补：
- 弱模型：系统性忽略矛盾信号 → 需要外部 Evaluator 强制纠错
- 强模型：部分任务已能独立完成 → Evaluator 可选

**这条与 [[AI 评 AI 不可靠]] 互补**——后者讲「为什么不能自己评」，这条讲「怎么工程化解决」。

# References
- [[AI 评 AI 不可靠]] —— 互补：后者讲问题，这条讲解法
- [[矛盾数据陷阱]] —— 互补：弱模型需要外部纠错，强模型能自我调整
- [[Sprint Contract]] —— GAN 架构在开发中的具体落地形式
- [[能力补丁的剪枝必须按实际使用的模型]] —— 互补：模型升级后 GAN 组件可以去掉