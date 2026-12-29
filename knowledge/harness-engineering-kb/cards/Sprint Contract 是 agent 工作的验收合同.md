---
up:
related:
date: 2026-05-27
source: 🟦 Anthropic Prithvi（具体段落位置待补）
type: permanent
---

**Sprint Contract（冲刺合同）**：写代码之前先**协商出验收条件**——明文化什么文件被改、什么测试要通过、什么 API 不能破坏、用户体验的验收条件。它是 generator 和 evaluator 之间的**契约**。

**核心精神**：**先把"做对了"的标准固定下来，再开始干**。

**和 ML 验证集同构**（参见 SB [[欠拟合和过拟合]]）：

| | ML 验证集 | Sprint Contract |
|---|---|---|
| 形态 | 静态的标注数据集 | 结构化的契约文档 |
| 作用 | 训练过程中持续监控、触发早停 / 调参 | agent 执行过程中 evaluator 反复对照检查 |
| 类比 | 模拟考 | 验收合同 |
| 同构精神 | "先固化标准，再向标准收敛" | 同上 |

**Sprint Contract 不是 ML 测试集**——后者是"训练完才用"的最终验收，前者是"过程中持续监控"。

**为什么这个 mechanism 是 Harness 核心**：没有 Sprint Contract，evaluator 不知道"对错"是什么，无法做出有意义的判断。**Sprint Contract 是 evaluator 能干活的前提**——没合同就没法验收。

**实操形态**：
- Agent 编排平台 adversarial-dev.yaml 的 `adversarial-sprint` 节点开头是 `CONTRACT NEGOTIATOR` 角色——三角色架构的**第一步就是协商 Sprint Contract**
- Prithvi 文章描述：generator 写代码前，evaluator 和 generator 先就 contract 达成一致

# References
- [[欠拟合和过拟合]] —— ML 同构概念：验证集
- [[AI 评 AI 不可靠所以必须独立 evaluator]] —— Sprint Contract 是让独立 evaluator 能干活的前提
- [[GAN 只用在自评不可靠且后果严重的节点]] —— Sprint Contract 是 GAN 循环的契约基础
