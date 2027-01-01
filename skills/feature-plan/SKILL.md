---
name: feature-plan
description: |
  Use when: 准备开始开发新功能、改老代码逻辑或修复杂 Bug，需要先查项目防坑表、做 S/M/L 分档并产出可机械验证的 PLAN 与 Deliverable Contract，等待人工拍板。
  Triggers: "/feature-plan", "规划需求", "写 plan", "建 contract", "开始做这个需求", "评估一下怎么改"
  Capability: 执行先查防坑 → S/M/L 分档 → 编写 PLAN.md 与可机验 Done Criteria → 触发人工拍板门 #1（批准前不改业务代码）。
argument-hint: "[需求描述或任务链接/摘要]"
---

# Feature Plan Skill（阶段 3：需求分档、Plan 与可机验 Contract）

> **核心原则**：**没有经过防坑检查和方案拍板，不急着动手写代码。**
> **铁律**：M 档与 L 档在用户明确批准「人工拍板门 #1」之前，**严禁修改任何业务源码**。

---

## 第 0 步：先查防坑与项目画像（必做，不可跳过）

1. 按 `DEV_HARNESS_VAULT_PROJECTS` / `DEV_HARNESS_VAULT_ROOT` → `~/.dev-harness/local-config.json` → 默认 `D:\workspace\work-vault\01-projects\<repo>`（macOS/Linux `~/work-vault/01-projects/<repo>`）定位 `<VAULT_PROJECT_DIR>`，读取 `<VAULT_PROJECT_DIR>/project-profile.md`（若还没摸底，提示先跑 `/repo-onboard` 或当场补轻量只读探测）。
2. 读取 `<VAULT_PROJECT_DIR>/pitfalls.md` 的 **`## 开发前防坑速查`** 全表；若本次任务命中任意「你要改」触发场景，继续读取对应 7 字段防坑卡片，在方案中显式列出避坑动作。
3. 若本机有 MemPalace，用 1–2 个关键词搜索该项目相关历史决策或老坑（`mempalace_search`）。
4. 大仓可先用 `python "<KIT_ROOT>/scripts/dispatch.py" research --repo "<REPO_ROOT>" --task-dir "<TASK_DIR>" --question "定位入口与风险"` 获取只读简报 `runs/*-research-brief.md`。对目标改动区域做轻量只读代码定位（找到真实入口、类型定义、调用方与已有测试，禁止凭记忆猜文件结构）。

---

## 第 1 步：S / M / L 三档判定

先显式宣布本次任务的判定档位和理由：

| 档位 | 判定条件 | 后续路径 |
| --- | --- | --- |
| **S 档** | 仅限 Git 仓库内 ≤ 1 个已有源码文件且改动 ≤ 30 行，低风险，如改一处文案或小逻辑 | 对话输出 **5 行精简方案**（改哪 / 怎么改 / 命中防坑点 / 怎么验证 / 风险），用户点头即可直接 Build |
| **M 档** | 新建任意源码文件、修改超过 30 行、多文件改动、非 Git 临时目录、常规功能开发或复杂 Bug 修复 | 落盘 `<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>/PLAN.md`（含 Deliverable Contract）→ **触发人工拍板门 #1** |
| **L 档** | 跨周、架构重构、核心高危链路、数据库迁移或大范围老代码重写 | 在 M 档基础上拆分为多个可独立验收 Sprint + 完整 **GQM 5 元素 + MECE 双检 + Rubric（A/B/C/F）** → **触发人工拍板门 #1** |

即使只新建一个 HTML Demo 或脚本，也按 M 档起步派单 Codex。非 Git 临时目录（含 scratch）先 `git init` 并建立初始提交，再按 M 档派单。

若需求本身存在关键歧义（如产品边界不清、老接口兼容性不明、两种实现代价差很多），**先提 2–3 个高杠杆决策问题（附推荐选项）收敛意图**，再落盘 Plan。

---

## 第 2 步：编写 M / L 档 `PLAN.md`（含 Deliverable Contract）

参照本 Skill 同目录 `references/plan-and-contract.md`（源模板镜像位于仓库 `templates/project-harness/plan-and-contract.md`），落盘至 `<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>/PLAN.md`。

编写时强制过两道质量检查：

### 检查 A：痛点基线、预期结果与 Prithvi Planner 4 条（反“拿到就干”与范围失控）
1. **痛点难点与基线（Before）**：先写清这个需求/项目要解决的核心痛点、技术/业务难点以及改之前的现状基线（耗时/错误率/人工成本/现状现象，先留证据）；
2. **预期达成结果（After）与对齐短句**：写清做完后期望达成的可量化或可演示结果，并附 1 段 **3 行预期对齐短句**（目标 A / 本次范围 B / 排除 C / 首个可见节点时间），方便开工前先与负责人或协作方确认，防返工；
3. **业务语境与契约解耦**：明确 **In Scope / Out of Scope**；Done Criteria 用可观测行为描述（HTTP/UI/状态/返回值语义），不绑死易碎的本机临时细节；
4. **高层结构、非功能约束与可汇报里程碑**：交代改动模块、回滚策略、空态/异常/兼容/历史防坑约束，并为 M/L 档拆出 **1–3 个可随时对外同步的阶段里程碑**（跑通即汇报，不当哑巴）。

### 检查 B：Done Criteria 集合自闭合 + 可机验（防空壳验收）
- M 档给出 **4–10 条** Done Criteria（L 档按 Sprint 分组）；每条必须包含：**动词开头 + 输入条件 + 期望可观测输出 + 机械验证方法**（命令 / 单测 / curl / SQL / 浏览器实操）。
- **集合自闭合自检（MECE CE）**：凡是在某条 DC 中被引用的状态、字段、配置或前置数据，Contract 中必须明确其写入/初始化路径，不允许出现“测到一半发现没人能造出该状态”的死角。
- **Rubric 分级**：对关键验收项统一按 4 级 Rubric 标定：`A`（全自动或端到端真用实测通过）/ `B`（依赖桩数据或半自动验证通过）/ `C`（仅代码目检，不满足主路径放行）/ `F`（未达标或发现空壳 stub），消除模糊的“看起来正常”。

---

## 第 3 步：人工拍板门 #1（阻塞等待人类确认）

向用户呈现简洁摘要（不复述模板套话）：
1. **档位判定** + **命中的历史防坑项**（若无则写「未命中已知坑」）
2. **痛点难点基线（Before）→ 预期达成结果（After）** + 3 行对外预期对齐短句（按需直接发负责人）
3. **核心方案、改动文件清单与可汇报里程碑**（含回滚方式）
4. **Done Criteria 速览表**（标准 Markdown Table）
5. **已落盘 `PLAN.md` 路径**
6. **明确停下等待拍板**：请用户确认「批准开工 Build / 微调某处 / 降档或升档」。

---

## 批准后的 Build 阶段接力与过程同步提醒

- **S 档**由 Antigravity 完成小修与局部验证。若需新建源码文件、修改多个源码文件或累计改动超过 30 行，立即停下，按 M 档重新规划并派单。
- **M / L 档**由 Antigravity 轻指挥，拍板后依次派发编码员和独立测试员。写明各自允许修改的文件和 L1 命令，配置 `projects.<repo>.l1Commands` 或逐次传 `--l1-cmd`。主工作区有未提交改动或并发开发时必须用 `--worktree`。Codex 默认 `high`，复杂任务可加 `--effort xhigh`。
  ```bash
  python "<KIT_ROOT>/scripts/dispatch.py" build --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --worktree --separate-tests
  python "<KIT_ROOT>/scripts/dispatch.py" test --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>"
  ```
- 测试员从空白会话读取契约、防坑项、diff 与 L1 命令，业务缺陷交回编码员。默认不弹系统窗口（实时流写入 `runs/live.log`），可在固定副屏终端手动运行 `watch --task-dir "<TASK_DIR>"` 盯进度或用 `status` 查快照；需要纠偏时运行 `steer --role build --message "纠偏内容"` 续聊。用 `attach` 或 `--interactive` 时，退出后执行 `settle`。
- **无 Codex 账号退路**：若当前无 Codex 账号，跳过 `dispatch.py build`，直接由 Antigravity（按档降档，如 `Helium` / `Neon Medium`）或人工完成编码，随后在 `/feature-qa-pr` 中运行 `dispatch.py qa --run-l1`（或 `--l1-cmd`）一次完成确定性 L1 留痕与 DeepSeek 物理只读盲审；若盲审打回则由 Antigravity 读 `runs/*-qa-deepseek.md` 修复并重跑 `dispatch.py qa --run-l1`。`pr-draft` / `record-agy` / `billing` 全程无 Codex 依赖。
- **熔断与接管**：若 `build` 或 `test` 达到 L1 尝试上限（默认 2 轮）触发熔断，Antigravity 直接读取任务目录 `progress.md` 与 `runs/` 最新 L1 日志和 diff 介入排障；
- **过程好结果随时可汇报**：每当跑通一个可演示里程碑、攻克关键难点或测出明显前后对比收益时，顺手生成一段 3–5 行的阶段进度同步短稿（已完成 + 攻克难点 + 实测现象/数据 + 下一步），方便用户随时同步负责人；
- 独立测试完成且 L1 确定性校验全绿后，进入 `/feature-qa-pr`。
