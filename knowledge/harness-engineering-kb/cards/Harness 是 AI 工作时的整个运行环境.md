---
up:
related:
date: 2026-05-27
source: 🟩 花叔《Harness Engineering》§01 + 🟦 OpenAI 官方定义
type: permanent
---

Harness 不是单一规则、单一文件，是 AI agent 工作时所在的**整个运行环境**——包含给 AI 的规则（指令+约束）、给它的资料（记忆）、检查它产出的反馈机制、协调多 AI 协作的编排。

OpenAI 官方定义：harness 是 tool shell（工具壳），如果模型是大脑，harness 是手和脚。

它的目的不是让 AI 变聪明（大脑还是那个大脑），而是让 AI 这个"聪明大脑"能在真实环境里**靠谱地干活**——读文件、改代码、跑测试、部署生产。

差异关键：「让 AI 输出更好的内容」是 Prompt Engineering 的目标；「让 AI 能真实地操作世界」才是 Harness 的目标。

⚠️ 易错点：
- 不要把 Harness 等同于「规则」——规则只是其中一两层
- 不要把 Harness 等同于「某个具体流水线」（比如 Agent 编排平台 的 plan→sprint→report）——那只是一种工程形态

# References
- [[Prompt Context Harness 是包含关系不是平行]]
- [[Harness 五组件框架]]
