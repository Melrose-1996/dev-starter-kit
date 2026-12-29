# Harness Engineering：从手动缰绳到自改进 Agent

> **前端类比**：Harness Engineering 就像前端工程中的"配置化"理念——不是直接写代码控制行为，而是通过配置（规则、约束、反馈机制）来塑造 AI 的输出。Mitchell Hashimoto 的做法是手写 CLAUDE.md（手写配置），Hermes 的做法是让 AI 自动生成配置并迭代优化（自动生成配置）。

## 核心概念

2026 年初 AI 编程圈共识：**瓶颈不是模型，是环境**。LangChain 团队实验证明，同一模型（GPT-5.2-Codex）只调整"缰绳"配置，成绩从 52.8% → 66.5%，排名 Top 30 → Top 5。模型一行没改。

Mitchell Hashimoto（Terraform 创造者）第一个给这件事命名：**Harness Engineering**。他的做法：每次 AI 犯错就加一条规则到 CLAUDE.md，文件是活的，一直在长。

## 五组件映射

| Harness 组件 | 手动实现 | Hermes 内建 | Agent 编排平台 对应 |
|---|---|---|---|
| 指令层 | 手写 CLAUDE.md / AGENTS.md | Skill 系统（自动创建+自改进） | workflow yaml + commands |
| 约束层 | 配置 hooks / linter / CI | Tool permissions + sandbox + toolset | allowed_tools / denied_tools / sandbox |
| 反馈层 | 人工审查 / 评估者 | 自改进学习循环（任务后自动复盘） | adversarial-dev Evaluator 节点 |
| 记忆层 | 手动维护 knowledge base | 三层记忆 + Honcho 用户建模 | MemPalace + MEMORY.md + CLAUDE.md |
| 编排层 | 自己搭多 Agent pipeline | 子 Agent 委派 + cron 调度 | workflow DAG + depends_on |

## 关键洞察：Hermes 的 Harness 是"自动织缰绳"但只织了一半

Hermes 把 Harness Engineering 的五组件全部内建了，这是它的核心创新。但有一个关键缺陷：

**Hermes 的自改进只发生在"执行侧"（Generator），没有发生在"判别侧"（Discriminator）。**

- Skill 自改进：Agent 根据用户反馈修改自己的执行方式 → 这是生成器在改进
- 但评估标准本身（"什么算好"）是静态的，不会从对抗中进化

这就像 GAN 只有 Generator 在学习，Discriminator 是固定的——训练会收敛，但不会持续提升。

## Kief Morris 的三层次控制模型

来自 Harness Engineering 橙皮书：
- **In the loop**：逐行审查 Agent 的输出
- **On the loop**：不看输出，只管缰绳（规则）
- **Out of the loop**：你说要什么，Agent 全搞定

Hermes 的学习循环把讨论推到新位置：缰绳自己在长，你连缰绳都不用亲手调。但这引出根本矛盾：**自主 Agent 的价值在于你不用盯着，但安全需要你盯着。**

**知识来源**：Hermes Agent 橙皮书 §01, §03, §17 + 讨论