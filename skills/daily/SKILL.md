---
name: daily
description: |
  Use when: User wants to write a daily dev log entry, record what they worked on,
  or mark decisions/lessons from today's work.
  Triggers: "/daily", "记录今天", "daily log", "今日记录", "写日志"
  Capability: Creates or appends to today's daily file in Second Brain.
argument-hint: "[内容]"
---

# Daily Log Skill

快速写入 Second Brain 每日记录。

## 文件位置

`<WORK_VAULT>/daily/YYYY-MM-DD.md`

## 执行逻辑

1. 获取今天日期，格式 YYYY-MM-DD
2. 检查 `daily/` 下是否已有今天的文件
3. 如果不存在，创建新文件，frontmatter:
   ```markdown
   ---
   date: YYYY-MM-DD
   ---
   # YYYY-MM-DD
   ```
4. 将用户输入的内容追加到文件末尾
5. 如果用户内容包含决策性质（技术选型、架构决定等），自动包裹在 callout 中：
   ```markdown
   > [!decision] 标题
   > 内容
   ```
6. 如果用户内容包含踩坑/教训性质，自动包裹：
   ```markdown
   > [!lesson] 标题
   > 内容
   ```
7. 普通记录不加 callout，直接作为列表项追加

## 格式规范

- 每条记录一行：`- HH:MM 内容`
- 决策和教训用 callout 标记，方便心跳提取
- 不要加多余的分隔线或标题层级

## 示例

用户输入: `/daily 今天把 backend-kb 迁移到了 Second Brain，用反向 symlink 保证 Agent 编排平台 可读`

输出文件内容:
```markdown
---
date: 2026-04-30
---
# 2026-04-30

- 13:45 今天把 backend-kb 迁移到了 Second Brain，用反向 symlink 保证 Agent 编排平台 可读

> [!decision] 文档迁移策略
> backend-kb 物理移动到 Second Brain learning/，Agent 编排平台 docs/ 通过 symlink 回指
```
