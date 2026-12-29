# Hermes Skill 自改进的局限与 Agent 编排平台 的实践

> 核心洞察：Hermes 的 Skill 自改进解决的是个人偏好适配问题，不解决工程质量保障问题。对于 workflow 驱动的开发自动化，可复现性比自改进更重要。

## 问题：Hermes 的 Skill 自改进用在哪里？

Hermes 强调的"Skill 自改进"是**运行时自动闭环**：

```
用户给反馈 → Agent 自动修改 Skill markdown 文件 → 下次执行用新版本
```

适用场景：个人偏好适配——"你连续三次把'进行优化'改成'优化一下'，Skill 自动加一条规则"。

## 不适用的场景：Workflow 驱动的开发自动化

Agent 编排平台 的 workflow 创建是**设计时手动编写**：

```
你写好 workflow yaml → 跑一次 → 人看结果 → 手动改 yaml → 再跑
```

这里**不需要自改进，需要可复现性**。Agent 编排平台-adversarial-dev 的评估标准不能在你不知情的情况下变了。如果 Evaluator 的打分标准自己漂移了，整个对抗循环就失去意义——Generator 在追一个移动的靶子。

## 两种"改进"的区别

| | Hermes Skill 自改进 | 需要的判别器自改进 |
|---|---|---|
| **改进什么** | 执行方式（"怎么做"） | 判断标准（"什么算好"） |
| **谁在改** | Generator 根据用户反馈 | Discriminator 根据对抗经验 |
| **漂移风险** | 高（用户偏好可能不一致） | 低（标准只会越来越精确） |
| **当前实现** | Hermes 有 | 没有人做 |
| **Agent 编排平台 对应** | 不需要 | 需要但缺失 |

## "用 ralph-loop 优化 skill"的真正含义

这意味着：

```
你写好一个 skill/workflow → ralph 跑它 → 验证结果 → 
发现不足 → 自动提议修改 workflow 定义 → 人审批 → 再跑 → 再验证 → 循环
```

目前 Agent 编排平台 的 adversarial-dev 只做到了"Generator 改代码"，没做到"Evaluator 改规则"。判别器发现了问题，只说"这里不对"，没说"我的规则需要加一条"。

## 实现方向：判别器反馈回流到规则

完整闭环应该是：

```
MISSION.md + FACTORY_RULES.md 
    ↓
Generator Agent → 生成代码
    ↓
Discriminator Agent → 按 FACTORY_RULES.md 审查
    ↓ 产出：
    1. 评分 + 通过/不通过（已有）
    2. 对 FACTORY_RULES.md 的修改建议（缺失）
    ↓
人审批规则修改 → 更新 FACTORY_RULES.md
    ↓
Generator 和 Discriminator 都用新规则继续
```

关键设计决策：
- **规则修改必须经过人审批**（on the loop，不是 out of the loop）
- **判别器只提议，不直接修改**（防止规则漂移失控）
- **修改建议要有理由**（"因为 XX 案例中现有规则无法判断，建议新增 YY 规则"）

这样就把花叔的"方向由人定"和暗工厂的"Agent 定方向"统一了——Agent 发现规则不足并提议修改，人审批后生效。人是 on the loop 的，但不需要自己发现规则不足。

**知识来源**：讨论洞察 + Agent 编排平台 工作流分析