# Team Skill SKILL.md 模板

复制此模板，替换 `{占位符}` 为实际内容。

```markdown
---
name: {skill-name}
description: "{skill 描述，包含触发条件}"
---

# {Skill 标题}

{一句话描述这个 skill 做什么}

## Step 1: 分析输入

{描述如何分析用户输入，确定工作范围}

{agent 分配策略表}：

| 规模 | agent 数 | 策略 |
|------|---------|------|
| {小} | {1} | {策略} |
| {中} | {2} | {策略} |
| {大} | {3+} | {策略} |

## Step 2: 设置 Agent Team

启用 tmux 分屏：

\```
teammateMode: "tmux"
\```

进入 **Delegate Mode**（Shift+Tab）。你是 Lead，不自己{做具体工作}——你的职责是协调。

## Step 3: 定义 Contracts

### {Contract 类型 A}（如：接口约定 / 术语表 / 输出格式）

{具体的 contract 内容，要精确到可以直接执行}

### {Contract 类型 B}（如：文件边界 / 质量标准）

{具体的 contract 内容}

### 文件分配 Contract

- {agent-A} 负责：{文件/目录列表}
- {agent-B} 负责：{文件/目录列表}
- 每个 agent 只写自己负责的文件，不碰其他 agent 的文件

## Step 4: 并行 Spawn Agent

所有 agent 同时启动，每个 agent 在独立 tmux 窗格中工作。

### {Agent-A} Spawn Prompt

\```
你是 [{ROLE-A}] agent。

## 你的职责
- 你负责：{文件/目录}
- 不要碰：{其他 agent 的文件}

## {工作内容}
{从 Step 1 分析得到的具体任务}

## Contracts
{插入完整 contracts 内容}

## 完成前的自检
1. {具体检查命令}
2. {具体检查命令}
不要在自检全部通过前报告完成。
\```

### {Agent-B} Spawn Prompt

{同上结构}

## Step 5: 协调与审校

{描述 Lead 在 agent 工作期间的协调职责}

{可选：审校 agent 的 spawn prompt}

## Step 6: Lead 验证

所有 agent 完成后，Lead 进行最终验证：

1. {具体验证项}
2. {具体验证项}
3. {具体验证项}

验证失败时：定位问题 → 重新 spawn 对应 agent → 再次验证。

## 常见陷阱

1. {陷阱 1} → {解决方式}
2. {陷阱 2} → {解决方式}

## 输出

{完成后汇报什么内容}
```

## 实际案例

参考 `agent-team-translator` skill，它是一个翻译类 team skill 的完整实现：
- 2 个翻译 agent 并行翻译不同文件组
- 架构师审校 + 测试员终审并行审校
- 术语 contracts 确保禁用词不出现
- 文件分配 contracts 防止冲突
- 每个 agent 有自检清单
