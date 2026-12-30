---
name: remember
description: |
  Use when: User wants to save a decision, lesson, or important fact to Second Brain MEMORY.md.
  Triggers: "/remember", "记住这个", "记下来", "以后注意", "save to memory", "写入记忆"
  Capability: Appends a categorized entry to MEMORY.md in the correct section.
argument-hint: "[内容]"
---

# Remember Skill

将**跨项目通用偏好、非项目短备忘**直接写入 Second Brain `MEMORY.md` 对应分类。

> **职责边界（避免漏出防坑 Hook）**：若内容属于**具体代码仓库的老代码踩坑、Bug 根因、需求交付或架构选型**，请改走 `dev-retro`（`/dev-retro`）写入 `01-projects/<repo>/pitfalls.md` 或 `03-decisions/`，确保被 `SessionStart` 防坑 Hook 自动注入。

## 文件位置

`<WORK_VAULT>/MEMORY.md`

## 执行逻辑

1. 读取 MEMORY.md 当前内容
2. 分析用户输入，判断属于哪个分类：
   - **架构决策** — 技术架构、系统设计、工具选型
   - **工程规范** — 编码规范、流程规范、命名约定
   - **教训与踩坑** — 出过的问题、修复方式、避坑经验
   - **知识地图** — 外部资源位置、索引信息
   - **项目状态** — 里程碑、阻塞项、进行中的工作
3. 搜索该分类下是否已有类似条目（避免重复）
4. 在对应 `##` 标题下追加：`- [YYYY-MM-DD] 标题 — 摘要`
5. 确保条目 actionable（"以后做 X" 而非 "今天做了 Y"）
6. 如果内容超过 3 行，在 `memory-detail/` 下创建详细文件并在条目中链接

## 分类判断规则

| 关键词 | 分类 |
|--------|------|
| 选型/架构/方案/决定用/改为 | 架构决策 |
| 规范/必须/禁止/提交前/格式 | 工程规范 |
| 踩坑/bug/教训/下次注意/别再 | 教训与踩坑 |
| 位置/路径/在哪里/索引/wing/room | 知识地图 |
| 进度/开始做/完成了/阻塞 | 项目状态 |

## 示例

用户输入: `/remember MemPalace 不再存原创内容，只做索引层，所有新知识先写 Second Brain .md 再索引`

执行:
1. 判断为"架构决策"
2. 检查是否已存在 → MEMORY.md 已有此条目
3. 输出: "已存在相同条目，跳过写入"

用户输入: `/remember 上次 worktree 里忘了 pnpm install 导致构建失败半小时`

执行:
1. 判断为"教训与踩坑"
2. 追加: `- [2026-04-30] worktree 必须先 pnpm install — 忘记安装依赖会导致构建失败，浪费排查时间`
