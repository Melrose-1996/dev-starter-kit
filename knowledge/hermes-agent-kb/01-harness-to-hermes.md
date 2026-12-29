# 从 Harness Engineering 到 Hermes Agent

> **前端类比**：如果把 AI Agent 比作一个前端应用，Harness Engineering 相当于「配置化开发」的理念（通过配置而非硬编码来控制行为），Hermes 则是把这套理念做成了开箱即用的框架——就像从手写 webpack 配置进化到了 Vite 零配置。

## Harness Engineering 五组件

2026 年初 AI 编程圈共识：**瓶颈不是模型，是环境**。LangChain 团队实验证明，同一模型只调整"缰绳"配置，成绩从 52.8% 涨到 66.5%，排名 Top 30 → Top 5。Mitchell Hashimoto（Terraform 创造者）第一个给这件事命名：**Harness Engineering**——每次 AI 犯错就加一条规则，文件是活的，一直在长。

五组件映射表：

| Harness 组件 | 手动实现方式 | Hermes 内建系统 |
|---|---|---|
| 指令层 | 手写 CLAUDE.md / AGENTS.md | Skill 系统（markdown 文件，自动创建 + 自改进） |
| 约束层 | 配置 hooks / linter / CI | Tool permissions + sandbox + toolset 按需启用 |
| 反馈层 | 人工审查 / 评估者 | 自改进学习循环（完成任务后自动复盘优化） |
| 记忆层 | 手动维护 knowledge base | 三层记忆（会话/持久/Skill）+ Honcho 用户建模 |
| 编排层 | 自己搭多 Agent pipeline | 子 Agent 委派 + cron 调度 |

**核心差异**：左边全是手动操作，右边开箱即用。Hermes 把"你给 AI 造缰绳"变成了"AI 自己给自己造缰绳"。

## 三者定位（不是替代，是递进）

- **Claude Code**：交互式编码，你坐在终端前和它结对编程——你的"白天团队"
- **OpenClaw**：配置即行为，写 SOUL.md 定义 Agent 人格——透明可控，适合企业合规
- **Hermes Agent**：自主后台 + 自改进，部署后 24/7 运行——你的"夜班团队"

三者都采用 agentskills.io 标准，Skill 可以互通。

## Nous Research 背景

- 开源 AI 研究实验室，非大公司
- 核心人物 Teknium，靠后训练（非预训练）达到前沿水平
- Hermes 模型家族：8B → 14B/70B/405B
- MIT 许可证，完全开源
- 核心原则：用户控制优先、模型可控（steerable）、不做审查

## 关键数据（v0.7.0，2026-04-03）

| 指标 | 数据 |
|---|---|
| GitHub stars | 27,000+（发布两个月） |
| 内置工具 | 40+ |
| 支持平台 | 12+ |
| MCP 可接入 | 6,000+ 应用 |
| 子 Agent 并发 | 最多 3 个 |
| 最低部署成本 | $5/月 VPS |
| 内存占用 | <500MB（不跑本地 LLM） |

**知识来源**：Hermes Agent 橙皮书 §01-02，基于 v0.7.0