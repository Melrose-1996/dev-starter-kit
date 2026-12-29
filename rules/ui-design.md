---
trigger: model_decision
description: 当进行前端 UI 设计、组件样式调整、交互状态补全、视觉层级优化、或提取/应用 DESIGN.md 风格规范时激活。
---

> 来源同步自 `rules/ui-design.md`

# UI 设计知识库路由

## 知识库位置

- 完整内容：`knowledge/ui-design-kb/`
- 语义索引：MemPalace `ui-design-kb` wing
- 大厂 DESIGN.md 原文：`design-refs/public/`
- 公司内部项目：`design-refs/internal/`

## 核心入口：`/ui-design` Skill

所有 UI 设计工作流已整合到 `/ui-design` skill 中。当遇到 UI 设计需求时，优先调用该 skill。

**核心原则：先选后做** — 在任何 UI 代码生成之前，必须先让用户选定风格。禁止跳过选择步骤直接生成代码。

## 路由规则

| 场景 | 动作 |
|---|---|
| 新项目 UI 设计 | 调用 `/ui-design` skill，走"先选后做"流程 |
| 老项目 UI 开发 | 先问用户是否已提取风格 → 如有则加载 `design-refs/internal/{project}/DESIGN.md` |
| 交互状态补全 | 读 `principles/interaction-states.md` |
| 视觉层级问题 | 读 `principles/visual-hierarchy.md` |
| 认知负荷/布局问题 | 读 `principles/cognitive-load.md` |
| 防错与容错 | 读 `principles/error-prevention.md` |
| 页面模板参考 | 读 `templates/{场景}/` 对应模板（tob-admin 为 Ant Design 版，general 为 shadcn/Tailwind 版） |
| 交互模式参考 | 读 `patterns/` 对应模式（empty-state, error-boundary, loading-skeleton, confirmation-dialog） |
| 精确模仿某公司风格 | 读 `design-refs/public/{company}/DESIGN.md` 完整 Token |

## To C 项目精度要求

当项目类型为 To C 时，必须加载 `design-refs/` 完整 Token（而非 `style-maps/` 浓缩版），确保像素级精确（1-2px 级别）。

## 逆向提取（仅用户要求时执行）

当用户说"提取这个项目的风格"或类似指令时：

1. 读取项目样式配置（Ant Design theme / Tailwind config / CSS 变量）
2. 生成标准 DESIGN.md 格式（YAML frontmatter + `cluster` 字段）
3. 存入 `design-refs/internal/{project-name}/DESIGN.md`
4. 索引到 MemPalace `ui-design-kb` wing → `design-refs` room
5. 重新运行 `scripts/generate-preview.py`
