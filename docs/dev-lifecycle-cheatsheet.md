---
date: 2026-12-30
source: rules/dev-lifecycle.md
category: 研发流程速查卡
tags:
  - dev-lifecycle
  - cheatsheet
  - harness
related:
  - "[[MEMORY]]"
---

# 7 阶段研发流程与指令速查卡

> **用途**：一屏看清从接手项目到需求复盘的全部阶段、对应指令、人工拍板门和常用过渡口令。详细规则见 `rules/dev-lifecycle.md`。

## 一、全流程总览（先过表，再动手）

| 阶段 | 目标 | 指令 / 载体 | 产物位置（本地 Vault） | 关键卡点 |
| --- | --- | --- | --- | --- |
| **1. 了解老项目** | 探测目录、技术栈、命令、分支与现状基线（Before） | `/repo-onboard` | `01-projects/<repo>/project-profile.md` + `pitfalls.md` | 不凭记忆猜项目结构 |
| **2. 老代码踩坑** | 开工前自动注入旧坑索引 + 事后沉淀 7 字段防坑卡 | `inject-pitfalls.py` Hook + `/dev-retro` | `01-projects/<repo>/pitfalls.md` | 预防 > 定位 > 沉淀 |
| **3. Plan 规划** | 先查防坑表，定档 S/M/L，写 `PLAN.md` 与可机验契约 | `/feature-plan` | `01-projects/<repo>/tasks/YYYY-MM-DD-<slug>/PLAN.md` | **人工拍板门 #1**（批准前禁改业务源码） |
| **4. Build 实现** | 按 `PLAN.md` 小步写码 + 局部校验 + 磁盘接力 | 主对话直接执行（无专属指令） | `.../progress.md`（复杂任务按需） | 每达成可见里程碑出 3–5 行阶段同步短稿 |
| **5. QA 验收** | L1 确定性命令 → L2 真用一遍抓空壳 → L3 独立盲审 | `/feature-qa-pr` | `.../qa-report.md`（M/L 档） | 主 Agent 必给 `PASS / FAIL` + **拍板门 #2** |
| **6. PR 提交** | 人工放行后核分支、清理、生成 PR 说明与交付汇报稿 | `/feature-qa-pr`（第 4 步） | Commit + PR 说明 + 同步短稿 | 严禁 `git clean -fd`、禁 `Co-Authored-By`、禁推公网 |
| **7. 单需求复盘** | 5 类分诊写防坑卡 / 决策 + Before→After 成果入档 + 索引 MemPalace | `/dev-retro` | `pitfalls.md` / `project-profile.md` / `03-decisions/` | 5 分钟收口（区别于 `/remember` 通用备忘） |

## 二、S / M / L 三档路由速查

| 档位 | 适用场景 | Plan 要求 | QA 与盲审 |
| --- | --- | --- | --- |
| **S 档（小修）** | ≤ 2 小时、≤ 3 文件、无核心链路或数据风险 | 对话 5 行说清「改哪 + 怎么测」 | L1 + L2，**跳过 L3 独立盲审** |
| **M 档（常规需求）** | 半天–3 天、多文件改动、新接口/新页面/老逻辑改造 | 落盘 `PLAN.md` + 4–10 条可机验 Done Criteria | L1 + L2 + **L3 单次独立 Sub-agent 盲审** |
| **L 档（大型/高危）** | 跨周、架构重构、跨多模块、不可逆数据变更 | 拆多 Sprint + 完整 GQM / MECE / Rubric | L1 + L2 + **L3 多视角并行盲审投票** |

## 三、常用过渡口令（直接复制）

### 跑完 `/feature-plan` 后启动 Build（阶段 4）
```text
批准开工 Build，按 PLAN.md 逐项落地，每完成一个子任务跑对应局部校验；复杂时维护 progress.md，每达成可见里程碑给我一段 3–5 行阶段同步短稿。
```

### Build 完成、局部校验全绿后（阶段 5–6）
```text
/feature-qa-pr
```

### PR 提交完成后 5 分钟复盘（阶段 7）
```text
/dev-retro
```

### 开发中途顺手记一个老代码坑（阶段 2）
```text
/dev-retro 记一下这个老代码坑：<症状、根因、修复一句话>
```

## 四、只记这两条铁律就够用

1. **人类只守两个高杠杆拍板门**：**Plan 后拍板门 #1**（同意方案再写业务码）+ **PR 前拍板门 #2**（看完 `PASS` 裁决和 `diff --stat` 再提交推送）。
2. **`/dev-retro` vs `/remember`**：涉及具体仓库的坑、需求或架构选型走 `/dev-retro`（确保被 Hook 自动注入）；跨项目通用备忘走 `/remember`。
