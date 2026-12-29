---
date: 2026-05-27
source: Harness Engineering 学习对话中遇到，作为通用工程原则速查
type: reference
tags: [软件工程, 原则, 行话, 通用知识]
---

# 软件工程基础原则速查

> **出现场景**：Harness Engineering 学习对话中（2026-05-27），讨论 Agent 编排平台 CLAUDE.md 里 "Engineering Principles" 一节时，发现这些原则对前端工程师转后端时是"行话"——需要单独记录方便日后查阅。
>
> **谁懂这些**：训练在亿万行代码上的强模型（Claude Opus 4.7、Sonnet 4.6）默认懂；但弱模型（DeepSeek、GLM、本地小模型）不一定，所以这份速查在选型/团队协作时仍然有用。

## 通用工程原则（8 条）

| 原则 | 全称 | 一句话含义 | 实操举例 |
|---|---|---|---|
| **KISS** | Keep It Simple, Stupid | 越简单越好，别炫技 | 用直接的 if/else 而不是元编程动态生成函数 |
| **YAGNI** | You Aren't Gonna Need It | 不要写"以后可能用得到"的代码 | 不要凭空加 feature flag、不要凭空加 config 项 |
| **DRY + Rule of Three** | Don't Repeat Yourself + 三遍法则 | 同样的逻辑重复 **3 次以上**才抽象成函数，2 次直接复制就行 | 两处都做 trim 不抽函数；第三处出现时再抽 |
| **SRP** | Single Responsibility Principle | 一个模块/类只做一件事 | 不要让一个类既负责"读取配置"又负责"发送 HTTP 请求" |
| **ISP** | Interface Segregation Principle | 接口要"窄"，别在一个接口里塞 20 个方法 | 不要写一个 `IUserService` 塞所有方法，拆成 `IUserReader` / `IUserWriter` |
| **Fail Fast** | 快速失败 | 出错立刻抛异常，不要悄悄返回 null 让 bug 后面才炸 | 参数不合法立刻 `throw new Error()`，不要返回 `null` |
| **Determinism + Reproducibility** | 确定性 + 可复现 | 测试和构建每次跑结果一样，不要因为时间/网络偶尔挂掉 | 测试不依赖 `new Date()` 当前时间、不依赖外网请求 |
| **Reversibility / Rollback-First** | 可逆性优先 | 每个改动要想好"怎么回滚"，避免做一锤子买卖 | 大改动拆成小 commit 方便回滚；不做不可逆的破坏操作 |

## Agent 编排平台 特有的延伸原则（非通用，项目特有）

| 原则 | 含义 | 项目特有原因 |
|---|---|---|
| **No Autonomous Lifecycle Mutation Across Process Boundaries** | AI 不要因为"看起来超时了"就擅自把一个非终止状态的任务标记为失败/取消——它可能在别的进程跑得好好的 | Agent 编排平台 是多进程架构（CLI / Web / Slack / GitHub），状态可能被任意一个进程持有；具体案例见 #1216 和 `packages/cli/src/cli.ts:256-258` |

## 这份速查和 Harness Engineering 学习的关系

这些原则在 Agent 编排平台 的 CLAUDE.md 里被列为 "Engineering Principles"——按 [[约束分能力补丁和领域知识两类]] 的判据，**这些是"能力补丁类约束"**：

- 强模型（Opus 4.7、Sonnet 4.6）默认懂 → 写在 CLAUDE.md 是浪费 context
- 弱模型（DeepSeek、GLM、本地模型）不一定懂 → 写在 CLAUDE.md 是必要护栏

所以**这份速查的存在恰好印证了** [[能力补丁的剪枝必须按实际使用的模型]] 的论点——能力补丁删不删，不是绝对的，要看**你实际跑的模型**。

# References
- [[约束分能力补丁和领域知识两类]] —— Harness 学习中的对应判据
- [[能力补丁的剪枝必须按实际使用的模型]] —— 判据的精细化（按模型能力分层）
