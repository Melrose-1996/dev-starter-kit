---
name: create-team-skill
description: "创建基于 Agent Team tmux 分屏模式的 skill。当用户要求创建一个多 agent 协作的 skill、team skill、分屏 skill，或者要把现有 skill 改造为 agent team 模式时触发。输出符合 build-with-agent-team 规范的 SKILL.md，确保 spawn 的 agent 在 tmux 独立窗格中并行工作。"
---

# Create Team Skill

创建基于 Agent Team tmux 分屏模式的 skill。确保生成的 skill 遵循 `build-with-agent-team` 的核心模式：tmux 分屏、Delegate Mode、contracts 先行、并行 spawn。

## 与普通 skill 的区别

| | 普通 skill | Team skill |
|---|---|---|
| 执行者 | Claude 自己做 | Lead 协调，agent 做 |
| 显示 | 单终端 | tmux 多窗格 |
| 并行 | 无 | agent 并行工作 |
| 协调 | 不需要 | contracts + 消息传递 |

## Team Skill 必备结构

每个 team skill 的 SKILL.md 必须包含以下 6 个 step：

### Step 1: 分析输入

分析用户输入，确定工作范围和 agent 分配策略。

必须输出：
- 工作项清单（文件列表 / 组件列表 / 任务列表）
- agent 数量和分组策略
- 每个 agent 的职责范围

### Step 2: 设置 Agent Team

启用 tmux 分屏 + Delegate Mode：

```
teammateMode: "tmux"
```

进入 **Delegate Mode**（Shift+Tab）。Lead 不自己干活，只负责协调。

### Step 3: 定义 Contracts

spawn agent 之前，Lead 必须定义所有 agent 共同遵守的 contracts。这是防止 agent 各自为战的关键。

contracts 包含：
- **接口约定**：agent 之间的数据交换格式、API 形状、文件路径约定
- **职责边界**：每个 agent 负责什么文件/目录，不碰什么
- **质量标准**：统一的规范、术语、风格要求
- **交付格式**：输出文件的格式要求

### Step 4: 并行 Spawn Agent

所有 agent 同时启动，每个 agent 在独立 tmux 窗格中工作。

每个 agent 的 spawn prompt 必须包含：
1. 角色和职责
2. 负责的文件/目录（明确边界）
3. 完整的 contracts（不是链接，是内容本身）
4. 自检清单（"Before Reporting Done" 模式）

```
你是 [{ROLE}] agent。

## 你的职责
- 你负责：[文件/目录列表]
- 不要碰：[其他 agent 的文件]

## Contracts
[插入完整 contracts 内容]

## 完成前的自检
1. [具体检查命令]
2. [具体检查命令]
不要在自
检全部通过前报告完成。
```

### Step 5: 协调与审校

Lead 在 agent 工作期间：
- 转发 agent 之间的消息
- 如果 agent 需要偏离 contract，评估变更并通知所有受影响的 agent
- 解除阻塞

所有 agent 完成后，可以 spawn 审校 agent（可选，取决于任务复杂度）。

### Step 6: Lead 验证

所有 agent 完成后，Lead 进行最终验证：
- 检查 contracts 是否被遵守
- 检查 agent 之间的交付是否衔接
- 运行端到端验证

验证失败时：定位问题 → 重新 spawn 对应 agent 修正 → 再次验证。

## 创建流程

### 1. 理解需求

向用户确认：
- 这个 skill 要做什么？（翻译、构建、测试、分析……）
- 需要几类 agent？（翻译 + 审校、前端 + 后端 + 数据库……）
- agent 之间有什么依赖？（全并行 / 部分串行）

### 2. 设计 Contracts

根据 agent 类型设计 contracts：

**构建类 skill**（前端 + 后端 + 数据库）：
- API contracts：URL、请求/响应 JSON 形状、状态码
- 数据 contracts：表结构、类型定义、函数签名
- 跨切面关注点：错误格式、URL 约定、流式数据存储

**翻译类 skill**（多个翻译 + 审校）：
- 术语 contracts：保留英文的术语、禁用词映射
- 格式 contracts：保持不变的结构（YAML、代码块、标签）
- 文件分配 contracts：每个 agent 负责哪些文件

**分析类 skill**（多个分析 + 汇总）：
- 输出格式 contracts：每个 agent 的报告结构
- 评分标准 contracts：统一的评判维度和权重
- 汇总 contracts：最终报告的合并规则

### 3. 编写 SKILL.md

按 6 step 结构编写，参考 `${CLAUDE_SKILL_DIR}/references/team-skill-template.md` 的模板。

关键原则：
- **Contracts 内容要具体**：不是"注意代码风格"，而是"使用 2 空格缩进，双引号，命名导出"
- **自检清单要可执行**：不是"确认质量"，而是"运行 `grep -r '禁用词' output/`"
- **文件边界要明确**：不是"负责前端"，而是"负责 src/components/ 和 src/app/ 目录"

### 4. 添加参考资料（可选）

如果 skill 需要领域知识，放到 `references/` 目录：
- 术语表、风格指南、架构参考等
- 在 SKILL.md 中说明何时读取

## 常见反模式

1. **没有 contracts 就 spawn**：agent 各自假设，集成时冲突 -> 先定义 contracts
2. **Lead 自己干活**：Lead 开始写代码/翻译 -> 留在 Delegate Mode
3. **串行 spawn**：等 A 完成再 spawn B -> 失去并行优势，用 contracts 解耦
4. **contracts 太模糊**："API 返回用户数据" -> 要给出精确的 JSON 形状
5. **没有自检清单**：agent 报告完成但实际有问题 -> "Before Reporting Done" 模式
6. **文件边界不清**：两个 agent 改同一个文件 -> contracts 明确文件归属
