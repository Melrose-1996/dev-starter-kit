# Hermes Agent 知识库

> 来源：花叔《Hermes Agent 从入门到精通》橙皮书 v260407，基于 Hermes Agent v0.7.0
> 整理时间：2026-05-15

## 概述

Hermes Agent 是 Nous Research 开源的自改进 AI Agent 框架。核心差异：内建学习循环、三层记忆系统、Skill 自动创建和进化机制。不是"又一个 Agent 工具"，是 Harness Engineering 概念的第一次产品化实现。

## 文档索引

| 文件 | 主题 | 核心要点 |
|---|---|---|
| [01-harness-to-hermes.md](01-harness-to-hermes.md) | 从 Harness 到 Hermes | 五组件映射（指令/约束/反馈/记忆/编排）、三者定位（Claude Code=工匠/OpenClaw=配置/Hermes=管家）、Nous Research 背景 |
| [02-learning-loop.md](02-learning-loop.md) | 学习循环 | 五环节闭环（策划记忆→创建Skill→自改进→FTS5召回→用户建模）、飞轮加速效应、与手动 Harness 对比 |
| [03-three-layer-memory.md](03-three-layer-memory.md) | 三层记忆 | 会话记忆（FTS5按需检索）/持久记忆（偏好习惯）/Skill记忆（方法论）、Honcho用户建模、与Claude Code auto-memory对比、记忆局限 |
| [04-skill-system.md](04-skill-system.md) | Skill 系统 | agentskills.io标准互通、自改进机制、Skill文件结构最佳实践、与OpenClaw Skill对比、从Claude Code移植 |
| [05-tools-and-mcp.md](05-tools-and-mcp.md) | 工具与MCP | 五大类工具、Toolset按需启用、MCP stdio/HTTP两种连接、per-server工具过滤、三重约束（沙箱）、原生vs MCP选择 |
| [06-setup-and-multiplatform.md](06-setup-and-multiplatform.md) | 安装与多平台 | 三种安装方式（本地/Docker/VPS）、config.yaml配置、模型选择、Gateway多平台接入、跨平台对话连续性 |
| [07-practical-scenarios.md](07-practical-scenarios.md) | 实战场景 | 知识助手（跨会话记忆）、开发自动化（代码审查/测试/日报）、内容创作（Skill积累风格）、多Agent编排（delegate_task） |
| [08-self-improvement-boundaries.md](08-self-improvement-boundaries.md) | 自改进边界 | in/on/out of the loop、Skill自改进可控性分析、开源vs闭源信任、自改进天花板（反馈信号）、三者协作选择表 |
| [09-harness-engineering-deep.md](09-harness-engineering-deep.md) | Harness Engineering 深度 | 五组件映射（含Agent 编排平台对应）、Hermes只织了执行侧缰绳没织判别侧、Kief Morris三层次控制模型 |
| [10-gan-dark-factory-insight.md](10-gan-dark-factory-insight.md) | GAN模式与暗工厂 | 🔥讨论洞察：Hermes是RLHF非GAN、完整GAN需判别器也进化、Dan Shapiro五级模型、暗工厂架构、三层改进框架（L3生成器/L4判别器/L5判别器自改进）、Agent 编排平台评分系统分析、关键缺口：Evaluator反馈不回流到规则定义 |
| [11-skill-self-improve-vs-workflow.md](11-skill-self-improve-vs-workflow.md) | Skill自改进局限 | Hermes Skill自改进=偏好适配≠工程质量保障、workflow需要可复现性不需要自改进、判别器反馈回流到规则的设计方向 |

## 关键架构速览

```
学习循环 → 三层记忆 → Skill系统 → 40+工具 → 多平台Gateway
   ↑                                          |
   └─────────── 正反馈飞轮 ←──────────────────┘
```

## 核心数据

- GitHub stars: 27,000+（发布两个月）
- 内置工具: 40+ | 支持平台: 12+ | MCP可接入: 6,000+
- 子Agent并发: 最多3个
- 最低部署: $5/月VPS | 内存: <500MB
- 许可证: MIT（完全开源）