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
| **3. Plan 规划** | 先查防坑表，定档 S/M/L，写 `PLAN.md` 与可机验契约 | `/feature-plan`（S 用 `Helium`，M 用 `Neon High`，L 才 `XHigh`） | `01-projects/<repo>/tasks/YYYY-MM-DD-<slug>/PLAN.md` | **人工拍板门 #1**（批准前禁改业务源码） |
| **4. Build 实现** | S 档主对话 `Helium` 直做；M/L 档编码和测试分离，L1 默认共 2 轮 | `build --separate-tests` → `test` | `.../state.json` + `progress.md` + `runs/` | 不烧 Gemini 额度，现场全落盘 |
| **5. QA 验收** | L1 确定性命令 → L2 真用一遍抓空壳 → L3 DeepSeek 物理只读异构盲审 | `/feature-qa-pr`（调 `dispatch.py qa` / `fix`） | `.../qa-report.md` + `runs/*-qa-deepseek.md` | 主 Agent 必给 `PASS / FAIL` + **拍板门 #2** |
| **6. PR 提交** | 人工放行后核分支、清理 worktree、生成 PR 说明与交付汇报稿 | `/feature-qa-pr`（可选 `dispatch.py pr-draft`） | Commit + PR 说明 + 同步短稿 | 严禁 `git clean -fd`、禁 `Co-Authored-By`、禁推公网 |
| **7. 单需求复盘** | 回收 Codex 现场 + 5 类分诊 + 成果入档 + 补记报销台账 | `/dev-retro`（+ `dispatch.py record-agy` / `billing`） | `pitfalls.md` / `03-decisions/` / `04-billing/` | 5 分钟收口，月底一键导 Excel 报销明细 |

## 二、S / M / L 三档路由速查

| 档位 | 适用场景 | Plan 要求 | QA 与盲审 |
| --- | --- | --- | --- |
| **S 档（小修）** | ≤ 2 小时、≤ 3 文件、无核心链路或数据风险 | 对话 5 行说清「改哪 + 怎么测」 | L1 + L2，**跳过 L3 独立盲审** |
| **M 档（常规需求）** | 半天–3 天、多文件改动、新接口/新页面/老逻辑改造 | 落盘 `PLAN.md` + 4–10 条可机验 Done Criteria | L1 + L2 + **L3 单次独立 Sub-agent 盲审** |
| **L 档（大型/高危）** | 跨周、架构重构、跨多模块、不可逆数据变更 | 拆多 Sprint + 完整 GQM / MECE / Rubric | L1 + L2 + **L3 多视角并行盲审投票** |

## 三、常用过渡口令（直接复制）

### M/L 档五角色派单

Antigravity 轻指挥，负责 PLAN、人工拍板、L2 真跑、终审和复盘。以下示例从工具仓根目录执行，替换引号内路径。先配置项目 L1 命令，或每次校验传 `--l1-cmd`。

```bash
# 写 PLAN 前可先调研，拍板门 #1 通过后再执行 build（默认不弹系统窗，流式写 runs/live.log）
python scripts/dispatch.py research --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --question "梳理调用链和风险"
python scripts/dispatch.py build --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --worktree --separate-tests
python scripts/dispatch.py test --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>"
# L1 通过后由 Antigravity 在同一 worktree 真跑，记录 L2 证据
python scripts/dispatch.py qa --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --l2-log "<L2_FILE>"
```

调研只读，编码员和独立测试员各开空白会话。盲审官同时核验实现与测试。秘书用 `scan` / `pr-draft` 起草材料。主工作区有未提交改动时必须加 `--worktree`。Codex 默认 `high`，可传 `--effort xhigh`。

### 观察与干预

- 默认**不弹系统窗口**，任务目录内自动实时流式写入 `runs/live.log` 与 `runs/live-status.json`；在自己固定副屏/终端标签跑 1 次 `watch --task-dir "<TASK_DIR>"` 即可连续看全部阶段实时流（`--quiet` 可关闭 stderr 回显）。
- 以下子命令均传 `--task-dir "<TASK_DIR>"`，干预和收尾同时传 `--repo "<REPO_ROOT>"`。

| 用途 | 子命令 |
| --- | --- |
| 追踪 / 快照 | `watch --until-idle` / `status` |
| 续聊纠偏 | `steer --role build --message "按原契约修正边界"`，可选 build、test、research、fix |
| 交互接管 | `attach --role test`，当前终端加 `--current-tty` |
| 交互收尾 | `build --interactive`、`test --interactive` 或 `attach` 退出后运行 `settle` 保存 L1 和 diff |

### 无 Codex 账号退路（Antigravity Build + `qa --run-l1` 闭环）
- **Build**：无 Codex 时改由 Antigravity（`Helium` / `Neon Medium`）或人工编码替代 `dispatch.py build`。
- **QA**：跑 `dispatch.py qa --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --run-l1`（或 `--l1-cmd`），一次完成 L1 留痕（失败即熔断省费用）+ DeepSeek L3 盲审。
- **Fix 与交付**：L3 判 `FAIL` 时由 Antigravity 读 `runs/*-qa-deepseek.md` 修复后重跑 `dispatch.py qa --run-l1`；`pr-draft` / `record-agy` / `billing` 全程无 Codex 依赖。

### Build 完成、L1 全绿后进入 QA & PR（阶段 5–6）
```text
/feature-qa-pr
```

### PR 提交完成后 5 分钟复盘 + 补记报销审计（阶段 7）
```text
/dev-retro
```

### 月底一键导出 AI 报销汇总与 Excel 明细
```bash
python scripts/dispatch.py billing --month YYYY-MM
```

### 开发中途顺手记一个老代码坑（阶段 2）
```text
/dev-retro 记一下这个老代码坑：<症状、根因、修复一句话>
```

## 四、只记这两条铁律就够用

1. **人类只守两个高杠杆拍板门**：**Plan 后拍板门 #1**（同意方案再写业务码）+ **PR 前拍板门 #2**（看完 `PASS` 裁决和 `diff --stat` 再提交推送）。
2. **`/dev-retro` vs `/remember`**：涉及具体仓库的坑、需求或架构选型走 `/dev-retro`（确保被 Hook 自动注入）；跨项目通用备忘走 `/remember`。
