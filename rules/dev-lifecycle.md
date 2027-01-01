---
trigger: model_decision
description: 当接手新项目或老代码摸底、记录老代码踩坑、规划新需求（Plan/Contract）、执行代码实现（Build）、质量验收（QA）、提交 PR 或做单需求复盘时激活本规则。
---

# 软件研发全生命周期 Harness 规范（7 阶段 × 三档路由）

> **设计底座**：融合 **Harness Design（五组件 + 6+1 核心原理）** 与 **编排引擎设计哲学（规则定边界、脚本做确定性校验、Agent 做判断、磁盘文件跨上下文接力）**。
> **核心理念**：AI 承担体力执行，人类牢牢握住 **Plan 拍板** 与 **QA 放行** 两个高杠杆节点。

---

## 一、7 阶段全景与产物落盘

所有项目档案、防坑记录与需求过程文件**统一存放在公司本机外置工作 Vault**，**绝不污染公司业务 Git 仓库，也严禁推回任何外部个人仓库**。

- **路径解析优先级（`<VAULT_PROJECT_DIR>`）**：环境变量 `DEV_HARNESS_VAULT_PROJECTS` / `DEV_HARNESS_VAULT_ROOT` → 本机 `~/.dev-harness/local-config.json` → 默认回退 Windows `D:\workspace\work-vault\01-projects\<repo>`（macOS/Linux `~/work-vault/01-projects/<repo>`）。

| 阶段 | 目标 | 对应 Skill / 载体 | 本地 Vault 产物 |
| --- | --- | --- | --- |
| **1. 了解老项目** | 语言无关自动探测目录、技术栈、命令、分支与雷区，并总结**痛点、难点与现状基线（Before）** | `skills/repo-onboard/SKILL.md` | `01-projects/<repo>/project-profile.md`<br>`01-projects/<repo>/pitfalls.md` |
| **2. 老代码踩坑** | 预防 > 定位 > 沉淀三层防坑，避免反复烧上下文踩旧坑 | `hooks/inject-pitfalls.py` + `dev-retro` | `01-projects/<repo>/pitfalls.md`（顶部速查表 + 7 字段卡片）+ 本机 MemPalace 索引 |
| **3. Plan 规划** | 先查防坑表，再定档输出**痛点难点 → 预期结果（After）→ 对齐短句 → 可机验契约与汇报里程碑** | `skills/feature-plan/SKILL.md` | `01-projects/<repo>/tasks/YYYY-MM-DD-<slug>/PLAN.md` |
| **4. Build 实现** | 按已批准方案逐任务落地，磁盘接力防退化；**每达成可见好结果即生成阶段同步短稿** | 按第三节分角色派单 | `.../progress.md`（复杂任务按需启用） |
| **5. QA 验收** | 三层阶梯验收：确定性命令 → 真用一遍抓空壳 → 按档独立盲审，沉淀真实前后对比证据 | `skills/feature-qa-pr/SKILL.md` | `.../qa-report.md`（M/L 档） |
| **6. PR 提交** | 经人工放行后完成分支核对、清理、自检、PR 描述与**价值翻译交付汇报稿** | `skills/feature-qa-pr/SKILL.md` | 规范 Commit + PR 说明 + 交付同步稿 |
| **7. 单需求复盘** | 5 分钟收尾：5 类分诊沉淀新坑/决策 + **Before→After 成果入档（周报/述职复用）** + 元规则剪枝 | `skills/dev-retro/SKILL.md` | 更新 `pitfalls.md` / `project-profile.md` / `03-decisions/` + MemPalace 索引 |

---

## 二、S / M / L 三档路由（拒绝杀鸡用牛刀）

按 **Harness 核心三（Day-one 上少、按需长）** 与 **核心六（GAN 只用在自评漂移高 × 代价大的节点）**，所有改代码任务开工前必须先定档：

| 档位 | 判定特征 | Plan 要求 | 人工拍板门 | QA 与独立 Evaluator |
| --- | --- | --- | --- | --- |
| **S 档（小修）** | 仅限 Git 仓库内 ≤ 1 个已有源码文件且改动 ≤ 30 行，无核心链路或数据风险，如改一处文案或小逻辑 | 先扫防坑表，对话里 5 行说清「改哪 + 怎么测」 | 简单确认即可，不落盘重文档 | **L1 确定性命令 + L2 真跑验证**，跳过独立 Sub-agent |
| **M 档（常规需求）** | 新建任意源码文件、修改超过 30 行、多文件改动、非 Git 临时目录、新接口/新页面/老逻辑改造 | 落盘 `PLAN.md` + **可机验 Deliverable Contract（Done Criteria）** | **拍板门 #1**（Plan 后）<br>**拍板门 #2**（PR 前） | **L1 + L2 + L3 单次独立上下文 Sub-agent 盲审**（对照 Contract + diff，主 Agent 必给 PASS/FAIL 裁决） |
| **L 档（大型/高危）** | 跨周、架构重构、跨多模块、不可逆数据变更或核心业务链路 | 拆分为多个可独立交付 Sprint + 完整 **GQM / MECE / Rubric** Contract | 每个 Sprint 的 Plan 后 + 合并前双拍板 | **L1 + L2 + L3 多视角独立 Sub-agent 并行盲审投票**（主 Agent 汇总裁决）；按需拆小 PR 分批可回滚 |

即使只新建一个 HTML Demo 或脚本，也按 M 档起步派单 Codex。非 Git 临时目录（含 scratch）先 `git init` 并建立初始提交，再按 M 档派单。按整个任务累计改动量，禁止拆成多次小编辑降档。

**铁律**：M 档与 L 档在**通过「人工拍板门 #1」之前，严禁修改任何业务源码**；遇到需求边界模糊或架构分歧时必须主动暂停提问，不靠猜硬写。

---

## 三、Antigravity 轻指挥与五角色隔离

Antigravity 负责需求沟通、PLAN、两次人工拍板、L2 浏览器实测、终审和 `/dev-retro`。S 档维持轻量路径。M/L 档由 `scripts/dispatch.py` 派单，角色通过外置任务目录交接。

| 角色 | 派单命令 | 权限与交接 |
| --- | --- | --- |
| 调研员 | `research --question "定位入口与调用链"` | Codex 只读沙箱，可在写 PLAN 前调研，简报见 `runs/*-research-brief.md` |
| 编码员 | `build --separate-tests`、`fix` | Codex 只改业务实现，保留独立验收测试。默认 `high`，疑难任务可用 `--effort xhigh` |
| 测试员 | `test` | 新 Codex 会话只接收契约、防坑红线、业务 diff 和 L1 命令。只写测试，发现业务缺陷交回编码员 |
| 盲审官 | `qa` | DeepSeek `deepseek-v4-pro` 只读审查实现和测试，核对 L1 与 L2 证据 |
| 秘书 | `scan`、`pr-draft` | DeepSeek `deepseek-flash` 起草项目摸底与交付材料，Antigravity 核实 |

### 流式观察与人工干预

- 默认**不主动弹窗**，所有阶段自动实时流式写入 `runs/live.log` 和 `runs/live-status.json`。想盯进度时，在自己固定的副屏/终端标签运行 `watch --task-dir "<TASK_DIR>"`（持续追踪）或 `status --task-dir "<TASK_DIR>"`（随时快照）；`--quiet` 可关闭 stderr 回显。无任务目录的 `scan` 使用项目档案目录。（可选 `--pane` 仅在明确需要新开窗口时手动加，默认不启用。）
- 在 `progress.md` 核对会话 ID。用 `steer --role build --message "纠偏内容"` 续聊，或 `attach --role test --current-tty` 接入原生交互窗。省略角色默认最近会话。新开 `build` / `test` 可加 `--interactive`，交互退出后执行 `settle` 补跑 L1 并保存 diff。

### 派单防风控与有界自愈铁律
1. **Codex 防封 4 红线**：只调用本机官方 Codex CLI，**严禁**读取/转发 `~/.codex/auth.json`；严格个人单机、有人在回路拍板触发，绝不跑无人值守定时刷量。
2. **半自动有界自愈**：`build`、`test`、`fix` 在各自权限内根据 L1 日志重试，默认共 **2 轮**（上限 3 轮）；超限熔断落盘 `state.json` + `runs/` 现场，交回 Antigravity 介入排障；L3 DeepSeek 判 `FAIL` 时暂停等人类拍板再决定 `dispatch.py fix` 或人工修改。
3. **渐进式 Worktree**：日常 M 档默认在当前工作区新分支跑（零依赖重建成本）；主工作区有未提交改动、并发多需求或 L 档高危重构时必须加 `--worktree` 自动开独立目录并复制 `.env` 等未跟踪配置，完工后用 `dispatch.py worktree-clean` 清理。
4. **报销台账诚实留痕**：每次派单自动追加 `work-vault/04-billing/usage-ledger.jsonl`（DeepSeek 查 `/user/balance` 实扣精确到分、Codex 记精确 Token、Antigravity 记配额快照与任务审计链），月底用 `dispatch.py billing --month YYYY-MM` 导出报销汇总与 Excel 无乱码 CSV。

### 无 Codex 账号退路（Antigravity + DeepSeek 双模型闭环）
当本机无 Codex 账号或暂不启用 Codex 时，**无需卡死在 `dispatch.py build`/`fix`**，直接按以下闭环推进：
1. **Build（编码阶段）**：由 Antigravity（按档降档，如 `Helium` / `Neon Medium`）或人工编码替代 `dispatch.py build`，严格遵循 `PLAN.md` 边界实现代码。
2. **QA（L1 留痕 + L3 盲审一步到位）**：编码完成后直接运行 `dispatch.py qa --task-dir ... --repo ... --run-l1`（或显式传 `--l1-cmd`）。脚本会先在目标工作区跑通 L1 确定性校验并落盘 `runs/<seq>-qa-l1.log`（失败则熔断不烧 DeepSeek API 费用），通过后再送入 DeepSeek 物理只读 L3 盲审。
3. **Fix（返工闭环）**：若 L3 判 `FAIL`，由 Antigravity 读取 `runs/*-qa-deepseek.md` 完成定点修复，随后重跑 `dispatch.py qa --run-l1` 复验。
4. **交付与台账**：`dispatch.py pr-draft`、`dispatch.py record-agy` 与 `dispatch.py billing` 全程无 Codex 依赖，照常闭环留证。

---

## 四、Build 阶段纪律（吸收编排引擎核心思路）

1. **先读防坑再改码**：动任何已有模块前，先用 `read_file` 读 `<WORK_VAULT>/01-projects/<repo>/pitfalls.md` 的 `## 开发前防坑速查` 章节；命中触发场景则读对应 7 字段防坑卡片。
2. **模型能力补丁按档剪枝（Harness 核心四）**：
   - 使用顶级强模型时，不堆砌 KISS/DRY 等基础常识，专注流程硬约束、业务边界与防命令式空壳；
   - 使用轻量/中档模型或发生架构抽象争议时，再按需加载 `rules/anti-patterns.md` 逐项核对。
3. **小步提交与确定性边界**：每完成一个子任务就跑对应的局部类型检查/单测/构建，不攒到最后一起炸；脚本负责确定性校验，Agent 负责设计判断。
4. **磁盘状态接力（防 Context Anxiety）**：当 M/L 任务超过单轮对话舒适长度或跨会话继续时，把当前已完成项、未完成项、踩到的坑与下一步命令写入 `tasks/YYYY-MM-DD-<slug>/progress.md`，新开干净上下文继续，拒绝在臃肿会话里硬撑。
5. **不越权自动推进不可逆操作**：不擅自 `git push`、合并分支、改生产配置或执行破坏性清理；所有不可逆动作先列命令与影响面等人类确认。
6. **过程可见与随时汇报（反“拿到就闷头干”）**：
   - **开工前先留基线 + 对齐预期**：拿到项目或 M/L 需求先总结痛点、难点与现状基线（Before），明确做完要达成的可观测结果（After），必要时先用 3 行短句与干系人对齐目标与边界再动工；
   - **中途出好结果随时可同步**：Build 过程中每攻克一个关键难点、跑通可演示里程碑、或拿到实测指标/对比截图时，顺手生成 3–5 行**短且带结论的阶段同步稿**（已完成 + 啃下的真实难点 + 实测对比结果 + 下一步/需拍板项），绝不闷头干完才一次性交卷；
   - **价值呈现底线**：所有数据与效果必须源自真实基线和实测，**严禁虚构指标或夸大效果**，克制呈现真实的复杂度与权衡过程（不写纯流水账，也不把 80 分实功写成 60 分）。

---

## 五、Harness 五组件映射与短板标签

| 组件 | 本规范中的落地实现 | 补的模型短板 | 随模型升级是否剪枝 |
| --- | --- | --- | --- |
| **指令** | `dev-lifecycle.md` + 4 个阶段 Skill + 项目模板 | 缺领域流程约束、任务拆解漂移 | 流程骨架长期保留，细枝末节按需裁剪 |
| **约束** | 人工拍板门 #1/#2、S/M/L 门禁、Git 与脱敏红线、防坑表头契约 | 抢跑写码、误提交敏感物、破坏性命令 | ❌ 永久保留（安全与工程底线） |
| **反馈** | L1 确定性 shell + L2 真用一遍抓空壳 + L3 独立 Sub-agent 盲审 | 报假完成、命令式空壳（stub）、自评迎合（sycophancy） | L1 永久保留（成本低）；L2/L3 随模型自验能力按需降频 |
| **记忆** | `work-vault/01-projects/<repo>/` + `inject-pitfalls.py` 自动注入 + MemPalace 索引 | 跨会话失忆、重复踩老代码暗坑 | ❌ 永久保留（仓库特有知识模型不可能预训练到） |
| **编排** | M/L 档主 Agent 派发独立上下文 Evaluator Sub-agent 并输出真裁决 | 同上下文自评漂移、甩对比表推卸判断 | 仅在 M/L 高代价节点触发，不默认全开 |

---

## 六、元规则：月度 / 季度清扫（反路径依赖）

所有规则都会过时。每月或每切换一代主力模型时，抽 5 分钟对着本规则和各项目 `pitfalls.md` 问一遍：

> **「这条规则/防坑项现在还在阻止真实问题吗？还是只剩惯性？」**

- 已重构消除的旧坑 → 从 `## 开发前防坑速查` 移至归档区，防止污染上下文；
- 模型已彻底内化的细碎补丁 → 删；
- 仍在拦住真实翻车的硬规则 → 留。
