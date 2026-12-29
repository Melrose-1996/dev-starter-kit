# 自改进 Agent 的 GAN 模式与暗工厂

> 这是讨论中产生的核心洞察，不是橙皮书原文内容。Hermes 的学习循环是正反馈飞轮（RLHF 式），不是对抗博弈（GAN 式）。真正的 GAN 式 Agent 自改进需要判别器也进化——目前没有人做到。

## Hermes 学习循环的本质：RLHF 而非 GAN

Hermes 的五环节闭环（策划记忆 → 创建 Skill → Skill 自改进 → FTS5 召回 → 用户建模）是**正反馈飞轮**，不是对抗博弈：

| GAN | RLHF | Hermes 学习循环 |
|---|---|---|
| Generator 生成 → Discriminator 判别 → 对抗博弈 | 模型生成 → 人类反馈 → 奖励模型 → 策略优化 | Agent 执行 → 用户反馈 → Skill 更新 → 下次执行 |
| 两个网络同时训练，互相推动 | 人类反馈训练奖励模型，指导策略 | 人类反馈直接修改 Skill 文件 |
| 目标：生成器骗过判别器 | 目标：输出符合人类偏好 | 目标：Skill 越来越贴合用户习惯 |
| 判别器是**另一个模型** | 奖励信号来自**人类** | 反馈来自**人类** |

Hermes 更像"慢速 RLHF"——不是每个 token 都有反馈，而是每次任务完成后才有反馈，反馈的粒度是整个 Skill 文件的修改。

## GAN 模式的完整实现：判别器也必须进化

如果用 GAN 框架，完整的 Agent 自改进应该是：

```
Generator Agent（生成器）→ 按 MISSION.md 生成代码
    ↓
Discriminator Agent（判别器）→ 按 FACTORY_RULES.md 审查
    ↓ 产出两样东西：
    1. 通过/不通过的判断 + 评分
    2. 对 FACTORY_RULES.md 的修改建议（判别器也在学习）
    ↓
Generator 根据反馈改进代码
Discriminator 根据新案例改进规则
    ↓
两者对抗博弈，互相推动变强
```

Hermes 只做了上半部分（Generator 改进），没做下半部分（Discriminator 改进）。

## Dan Shapiro 的五级自动化模型

来源：https://www.danshapiro.com/blog/2026/01/the-five-levels-from-spicy-autocomplete-to-the-software-factory/

| Level | 类比 | 人做什么 | AI 做什么 | 判别器是谁 |
|---|---|---|---|---|
| L0 | 手动挡 | 写每一行代码 | 无 | 人 |
| L1 | 定速巡航 | 写关键代码，AI 做离散任务 | 补全、写单测 | 人 |
| L2 | 高速自动驾驶 | 结对编程，flow state | 按指令写大块代码 | 人（实时） |
| L3 | Waymo + 安全员 | review 代码，活在 diff 里 | 多 tab 并行写代码 | 人（review） |
| L4 | Robotaxi | 写 spec、review plan | 全自主编码 | 人（spec 级别） |
| **L5** | **暗工厂** | **只提供控制台指令** | **黑盒 spec → software** | **???** |

L5 的核心问题：人不在微观层面修正方向了，谁来判断"产出是不是对的"？

## 暗工厂架构（用户笔记）

来源：`~/+/暗工厂.md` + https://factory.strongdm.ai/ + https://github.com/strongdm/attractor

```
Governance Layer（控制台）
├── MISSION.md       → 明确代码使命，范围内/范围外
├── FACTORY_RULES.md → 实施、审查、合并的运营规则
└── CLAUDE.md        → 全局配置
    ↓
Workflow（使用 Agent 编排平台 工作流）
    ↓
运行的每一个实现、规划和验证工作流都加载这三个文件到上下文
```

暗工厂的关键：**没有机会再微观层面上修正方向，而是只提供某种控制台，输入自己的指令就可以完成目标。**

## 三层改进框架：当前状态与缺口

| 层次 | 现状 | 缺什么 | 对应暗工厂 |
|---|---|---|---|
| L3 生成器自改进 | Hermes 有（Skill 自动修改），Agent 编排平台 不需要 | Agent 编排平台 的 workflow 需要稳定可复现，不需要自改进 | — |
| L4 判别器打分 | Agent 编排平台 adversarial-dev 有（1-10 评分），ralph 有（passes 门控） | 评分过程对用户不够透明 | — |
| **L5 判别器自改进** | **没有人做** | **Evaluator 的反馈回流到 FACTORY_RULES.md / workflow 定义** | **暗工厂的核心** |

## Agent 编排平台 中已有的评分系统

### adversarial-dev（最完整的评分系统）

三角色 GAN 式开发：Contract Negotiator → Generator → Evaluator

- **1-10 分制**，每个 criterion 独立评分
- **passThreshold**: 默认 7，可配置
- 任何 criterion < 7 分 → 打回 Generator 重做（最多 3 次）
- 评分基于 AI prompt 而非代码逻辑，结果存为 artifact 文件，不持久化到数据库

### ralph-dag（二元门控）

- `passes: true/false` 二元评分
- `progress.txt` 记录 Codebase Patterns（后续迭代复用前次发现的代码模式）
- 验证失败最多 3 次后跳过

### PIV Loop（人工验证门控）

- code-review 节点：type-check + lint + test + format → PASS/FAIL
- fix-feedback 循环：用户说 "approved" 才通过

### 缺失的关键环节

**Evaluator 的评分反馈不回流到 workflow/skill 的定义本身**。现在的循环是：

```
Contract → Generator → Evaluator 打分 → 不通过 → Generator 修改代码 ✅（已有）
                                              → Evaluator 发现规则不足 → 修改规则 ❌（没有）
```

判别器只判断了"这次产出对不对"，没有反过来问"我的判断标准本身够不够好"。

## 花叔的判断 vs 暗工厂的方向

花叔（§17）："自改进让 Agent 在已知方向上越跑越快，但方向本身还是得人来定。"

暗工厂的方向挑战了这个判断——**方向本身也可以由 Agent 来定，只要你把"定方向的标准"也编码成 Agent**。MISSION.md + FACTORY_RULES.md 就是"最初设定"的锚点。GAN 模式提供解法：判别器 Agent 的存在恰恰是为了检测漂移。

**最终判断**：让 Agent 在"怎么做"上自改进，你只管"做什么"和"别做什么"——这不是偷懒，是另一种 on the loop。但"别做什么"的规则本身，也应该能从对抗中进化，这才是完整的 GAN 闭环。

## 参考

- Dan Shapiro 五级模型：https://www.danshapiro.com/blog/2026/01/the-five-levels-from-spicy-autocomplete-to-the-software-factory/
- 暗工厂笔记：`~/+/暗工厂.md`
- StrongDM Attractor：https://github.com/strongdm/attractor
- Spotify Background Coding Agent：https://engineering.atspotify.com/2025/11/spotifys-background-coding-agent-part-1
- Agent 编排平台 adversarial-dev 工作流：`.Agent 编排平台/workflows/defaults/Agent 编排平台-adversarial-dev.yaml`
- Agent 编排平台 ralph-dag 工作流：`.Agent 编排平台/workflows/defaults/Agent 编排平台-ralph-dag.yaml`