# Skill 系统：会自我进化的能力

> **前端类比**：Skill 就像前端的可复用组件——Bundled Skills 是 UI 库的预置组件，Agent 自创建的 Skill 是你项目里自己封装的业务组件，Skills Hub 是 npm 生态。关键区别是 Hermes 的组件会根据用户反馈自动迭代，就像组件能自己修 bug 一样。

## Skill 是什么

每个 Skill 是一个独立的 markdown 文件，存在 `~/.hermes/skills/` 目录下。记录的是 Agent 怎么做某件事的程序性记忆。

## agentskills.io 标准

Hermes 采用 agentskills.io 标准，已有 30+ 工具支持（Claude Code、Cursor、Copilot、Gemini CLI）。为 Claude Code 写的 Skill 可以直接在 Hermes 里用，反过来也一样。**Skill 不再绑定某个特定工具，变成可移植的能力单元。**

## 自改进机制

```
1. 执行 Skill → Agent 按照 Skill 中记录的步骤完成任务
2. 收集反馈 → 用户的反应（满意/不满意/修正）被记录到会话记忆
3. 更新 Skill → Agent 分析反馈，自动修改 Skill 文件中的相关步骤
4. 下次执行时使用新版本 → 改进后的 Skill 在后续任务中自动生效
```

**效果取决于 LLM 能力和反馈质量**。好的反馈 = 好的进化方向。如果只觉得"不太对"但不说具体哪里不对，Agent 很难准确改进。

## 与 OpenClaw Skill 的关键区别

| 维度 | OpenClaw Skill | Hermes Skill |
|---|---|---|
| 创建方式 | 人工编写 SOUL.md | Agent 自主创建 + 人工编写 |
| 维护方式 | 人工更新 | 自动进化 + 人工干预 |
| 个性化 | 通用模板，用户 fork 后自定义 | 从使用习惯中自然生长 |
| 互通性 | agentskills.io 标准 | agentskills.io 标准（互通） |
| 生态规模 | 44,000+（大） | 40+ 预置 + 社区（成长中） |

**OpenClaw 优势**：规模和透明度。一眼 SOUL.md 就知道 Skill 干了什么。**Hermes 优势**：适应性。同一个写代码的 Skill，Python 开发者和 Rust 开发者用三周后会演化出两个截然不同的版本。

两者不是替代关系。可以从 ClawHub 装 Skill 到 Hermes 里，然后让 Hermes 在使用中持续改进它。

## Skill 文件结构最佳实践

| 部分 | 作用 | 必须？ |
|---|---|---|
| 标题 | 让 Hermes 快速识别用途 | 是 |
| 触发条件 | 什么时候激活这个 Skill | 强烈建议 |
| 行为规则 | 具体怎么做，步骤、约束、格式 | 是 |
| 示例 | 完整的输入→输出示例 | 强烈建议 |
| 不要做什么 | 明确的边界，防止漂移 | 可选 |

**触发条件写得越具体，命中率越高**。"当用户提到代码"太模糊；"当用户让我提交代码、写 commit message、或 review 提交历史时"就很好。

## Skill 调试技巧

1. **直接问**：对 Hermes 说"你现在加载了哪些 Skill？"
2. **看日志**：`~/.hermes/logs/` 记录了每次请求匹配了哪些 Skill
3. **渐进式测试**：先简单请求确认触发和基本行为，再试边界情况
4. **注意冲突**：两个 Skill 触发条件重叠时，Hermes 优先选择匹配度更高的

## 从 Claude Code 移植 Skill

agentskills.io 标准让迁移成本极低。核心逻辑、触发条件、行为规则都是通用的 markdown。只需把 Claude Code 特有的工具引用调整成 Hermes 对应的工具名。

**知识来源**：Hermes Agent 橙皮书 §05, §10