---
name: dev-retro
description: |
  Use when: 一个需求交付/提 PR 后做 5 分钟轻量复盘，或开发过程中踩到老代码坑、做出架构选型，需要按「记录在案」5 类分诊沉淀到公司本地 Vault 与 MemPalace。
  Triggers: "/dev-retro", "需求复盘", "记录在案", "记一下这个坑", "记录老代码坑", "复盘这次改动"
  Capability: 执行 5 类分诊 → 写 7 字段防坑卡片并更新开发前防坑速查表 → 同步项目档案与本机 MemPalace 索引 → 做元规则剪枝微检。
argument-hint: "[复盘对象或踩坑/改动摘要]"
---

# Dev Retro Skill（阶段 2 & 7：单需求复盘与防坑沉淀闭环）

> **核心原则**：**预防 > 定位 > 沉淀**。每次踩坑或交付后花 5 分钟沉淀进本地 Vault + MemPalace，让下一个会话的自己和 AI 零成本避开同一个坑。
> **与 `remember` Skill 的职责边界**：凡涉及**具体代码仓库的老代码坑、需求交付或架构选型**，强制走本 Skill 写入 `01-projects/<repo>/` 或 `03-decisions/`（确保被 `inject-pitfalls.py` 自动注入）；`remember` 仅用于跨项目通用个人偏好或非项目短备忘（`MEMORY.md`）。
> **路径解析**：`<VAULT_PROJECT_DIR>` 按环境变量 `DEV_HARNESS_VAULT_PROJECTS` / `DEV_HARNESS_VAULT_ROOT` → `~/.dev-harness/local-config.json` → 默认 `D:\workspace\work-vault\01-projects\<repo>`（macOS/Linux `~/work-vault/01-projects/<repo>`）解析。

---

## 第 0 步：先分诊并显式声明（必做）

每次触发时，先判断本次内容属于哪一类（可同时包含多类，逐类处理），并在回复开头显式写出：**「本次归档属于 X 类，走管线 Y」**。

| 类型 | 判断特征 | 对应落盘管线 |
| --- | --- | --- |
| **A. Bug / 老代码踩坑** | 排障根因、老代码潜规则、环境/构建/依赖暗坑 | **管线 A**：先搜同主题查重 → 追加 7 字段防坑卡片至 `<VAULT_PROJECT_DIR>/pitfalls.md` → 同步更新顶部 `## 开发前防坑速查` 表格 → 写本机 MemPalace 纯索引 + 报关键字 |
| **B. 功能 / 需求交付** | 完成了某个需求或重构 | **管线 B**：归档任务 `PLAN.md` 状态为 Done → 更新 `project-profile.md` 模块/命令变化 → 写本机 MemPalace 索引（**不混入防坑表**） |
| **C. 架构 / 技术决策** | 方案选型、为什么选 A 不选 B | **管线 C**：写入 `<WORK_VAULT>/03-decisions/YYYY-MM-DD-<topic>.md`（必含方案对比、选择理由与反转条件）→ 写本机 MemPalace 索引 |
| **D. 通用方法论 / 规则** | 跨项目通用的流程改进或 AI 行为规则 | **管线 D**：先过「评估三问」（解决真问题吗 / 冲突重复吗 / 最优吗）→ 记录为脱敏通用改进项（待回个人端 `dev-starter-kit` 统一维护，**严禁从公司机夹带业务词回推**） |
| **E. 通用技术概念学习** | 顺带学到了底层原理或新框架 | **管线 E**：**不直接落永久卡** → 转本机已加载的 `learning-workflow.md` 规则或 `/learn-orchestrate` 经讨论与 Gate 后再落 `02-learning/` |

---

## 管线 A 细则：7 字段防坑卡片与速查表契约

更新 `<VAULT_PROJECT_DIR>/pitfalls.md` 前，先用 `read_file` 读现有内容并查重（同主题合并增强，不重复堆条目）。

### 1. 顶部 `## 开发前防坑速查` 表格（Hook 抓取契约，禁止改表头）

在顶部表格新增 1 行（保持一行一件事）：

```markdown
| 你要改 | 症状/现象 | 根因一句话 | 解法/卡片锚点 |
| --- | --- | --- | --- |
| <触发场景，如：改订单状态流转> | <报错/异常表现> | <底层根因一句话> | <关键解法 + 见 #N> |
```

### 2. 正文 7 字段防坑卡片（缺一不可）

```markdown
### #N (YYYY-MM-DD) 一行标题
- **触发器**：改什么文件/模块/配置会踩中（让 AI 开工前一眼判别是否相关）
- **症状**：报错日志、界面现象或数据异常特征
- **根因**：底层原因一句话说清
- **修复**：最小有效修复步骤与关键代码/命令片段（脱敏，不贴密钥）
- **验证方式**：怎么机械确认已彻底修好
- **详档锚点**：关联任务目录或排障详档路径（如 `tasks/YYYY-MM-DD-<slug>/PLAN.md`）
- **状态与剪枝标记**：`active`（若未来老代码已重构根除，改为 `archived` 并从顶部速查表移出）
```

---

## 第 3 步：5 分钟单需求复盘、现场回收与成本留证（M / L 档交付后必跑）

> **跨模型现场自动串联**：复盘前先扫一眼 `<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>/progress.md` 与 `runs/` 目录下的 Codex 摘要/L1 报错日志和 DeepSeek QA 报告，确保 **Codex 在 Build 阶段踩过的老代码暗坑也一并走管线 A 沉淀进 `pitfalls.md`**，绝不因模型隔离而丢记忆。

按本 Skill 同目录 `references/retro-checklist.md`（源模板镜像位于仓库 `templates/project-harness/retro-checklist.md`）快速收口 5 件事（每项 1–2 句，不写流水账）：
1. **Plan 偏差**：实际改动与 `PLAN.md` 最大偏差是什么？是因为摸底遗漏还是需求变更？
2. **老代码新知**：本次（含 Codex 隔离构建期间）发现了哪些代码里没写明的潜规则/隐式耦合？（命中即走管线 A 写防坑卡，或更新 `project-profile.md`）
3. **QA 有效性**：本次问题是靠 L1 确定性命令、L2 真用一遍，还是 L3 异构 DeepSeek / Evaluator 拦下来的？有没有漏网之鱼？
4. **Before → After 价值成果沉淀**：用「价值翻译公式」（原痛点基线 → 攻克的真实难点 → 实测量化数据或协作方真实反馈）沉淀 2–3 行成果摘要写入 `project-profile.md` 迭代价值记录，供周报/月报/述职直接复用（严禁虚报）。
5. **元规则微检（Harness 核心五）**：现有规则或防坑表里，有没有哪条**已经不再阻止真实问题、只剩惯性**？有则当场标记归档或删减。

### 报销台账收口（每次 M/L 交付补记 Antigravity 审计条）
```bash
# 补记本次需求 Antigravity 参与的审计条目与实时配额快照
python <KIT_ROOT>/scripts/dispatch.py record-agy --repo "<repo>" --task-slug "YYYY-MM-DD-<slug>" --model "gemini-4-neon-high" --artifact "01-projects/<repo>/tasks/YYYY-MM-DD-<slug>/PLAN.md"
# 月底一键导出报销汇总 Markdown + Windows Excel 无乱码 CSV
python <KIT_ROOT>/scripts/dispatch.py billing --month YYYY-MM
```

---

## 第 4 步：本机 MemPalace 纯索引同步

若本机已启用 MemPalace：
- 统一命名约定：与 `/repo-onboard` 对齐，项目类条目写 `wing="work_projects"`、`room="<repo>"`（架构决策类可用 `room="decisions"`），`source_file` 填本地 Vault 真相源绝对路径；
- 仅存**精炼摘要 + 触发关键词 + `source_file` 真相源路径**（绝不复制整篇正文）；
- 写入后向用户明确列出 **5–10 个搜索唤起关键字**，便于后续会话「先搜后问」秒命中。

---

## 安全红线

- 所有公司项目排障与复盘只落本机 `<WORK_VAULT>` 与本机 MemPalace；
- 严禁粘贴真实密码、Token、生产客户数据；
- 严禁把公司代码或内部信息同步回任何外部个人仓库。
