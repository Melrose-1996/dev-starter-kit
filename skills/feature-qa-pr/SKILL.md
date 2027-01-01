---
name: feature-qa-pr
description: |
  Use when: 代码实现（Build）完成后，需要进行系统 QA 验收、防空壳实测、独立 Sub-agent 盲审裁决，并准备提交 Commit 与发起 PR。
  Triggers: "/feature-qa-pr", "开始 QA", "验收代码", "准备提 PR", "审一下改动", "提交前检查"
  Capability: 执行三层 QA 阶梯（L1 确定性命令 → L2 真用一遍抓空壳 → L3 按档独立 Evaluator 盲审与裁决）→ 触发人工拍板门 #2 → 规范提交与 PR 生成。
argument-hint: "[可选：任务 PLAN.md 路径或档位 S/M/L]"
---

# Feature QA & PR Skill（阶段 5–6：三层 QA 验收与规范 PR 交付）

> **核心原则**：
> 1. **CI / 确定性命令是底线，真用一遍抓空壳是关键，独立 Evaluator 防自评放水**；
> 2. **评审必给明确裁决**（`PASS / FAIL / NEEDS_REVIEW`），严禁只甩对比表让人类自己猜；
> 3. **M / L 档必须通过「人工拍板门 #2」才允许执行 `git commit` / `git push` / 提 PR**。

---

## 第 1 步：L1 确定性机械校验（所有档位必跑）

M/L 档先核对 `build --separate-tests` 之后的 `test` 记录。独立测试员覆盖正常、边界和反例，严禁改业务源码。交互式 `build` / `test` 或 `attach` 退出后，先用同一任务目录执行 `settle` 补跑 L1 并留存 diff。

按 `project-profile.md` 记录的真实命令逐项运行，**必须贴出真实命令与退出码，绝不口头宣称通过**：
1. 静态检查：type-check / lint / format check
2. 自动化测试：相关单测 / 回归测试
3. 构建校验：项目 build / compile（确认无新增编译警告或断链）
4. Diff 卫生扫描：
   - 检查 `git status` 与 `git diff --stat`，确认无调试残留（`console.log`、临时文件、误改无关文件）、无未清理的无用 imports；
   - 确认**没有**把个人笔记、`.env` 密钥或外置 Vault 内容混进业务仓工作区。

> L1 任一项失败 → 先修到全绿再进 L2。

---

## 第 2 步：L2「真用一遍」抓命令式空壳（所有档位必做）

大模型常见短板是**命令式执行**——照字面把按钮/接口壳子写出来，但未打通真实数据链路（stub 空壳）。因此必须围绕核心场景**真实跑通至少 1 条端到端路径 + 1 条异常/边界路径**：

- **后端 / CLI / 脚本**：用真实请求（`curl` / HTTP 测试脚本 / SQL 查落库 / 真实 CLI 执行含边界输入）验证输入→处理→持久化/输出全链路，检查 `traceId` 与错误返回是否符合规范。
- **前端 / 全栈 UI**：启动本地服务，用真实浏览器工具（如 Antigravity `browser` subagent 或 Playwright）实际操作主路径、刷新复核状态持久化、检查 Console / Network 零红错、确认空态/加载态/错误态不是空壳。
- **纯配置 / 文档 / Hook 改动**：执行真实解析与端到端干跑（如 JSON/YAML 解析 + 模拟 stdin 输入验证输出 schema 与幂等性）。

由 Antigravity 在任务对应的工作区实测，将命令、现象、截图位置与关键输出摘要写入 `<TASK_DIR>/l2-evidence.md`，`qa` 会自动读取。其他路径用 `--l2-log` 指定。

---

## 第 3 步：L3 独立上下文 Evaluator 盲审（按档位触发）

| 档位 | L3 策略 |
| --- | --- |
| **S 档** | 跳过 L3，直接做提交前自检并汇报 |
| **M 档** | **优先派发跨模型家族物理只读 DeepSeek 盲审**（`dispatch.py qa`）；若未配置 DeepSeek API，回退为 Antigravity 独立只读 Sub-agent 盲审 |
| **L 档** | **DeepSeek 异构盲审（`dispatch.py qa`）+ Antigravity 独立只读 Sub-agent 并行多视角盲审投票**（视角 1：契约与逻辑挑刺 / 视角 2：边界、安全与回滚风险 / 视角 3：代码简洁度与可维护性） |

### 跨模型物理只读盲审命令（推荐，自动记入报销台账）
```bash
# 独立测试的 L1 已通过，显式指定 L2 证据（默认静默流式写 live.log，不弹窗）
python "<KIT_ROOT>/scripts/dispatch.py" qa --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>" --l2-log "<L2_FILE>"

# 无 Codex（由 Antigravity 或人工编码）时，开启 --run-l1 / --l1-cmd 一次完成 L1 留痕 + DeepSeek 盲审：
python <KIT_ROOT>/scripts/dispatch.py qa --task-dir "<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>" --repo "<REPO_ROOT>" --run-l1
```
- DeepSeek 仅接收 `PLAN.md` + 命中防坑红线 + 实现与独立测试的 `git diff` + L1 真实日志 + L2 证据，物理无文件写入权限，输出 `VERDICT: PASS / FAIL / NEEDS_REVIEW` 并落盘 `runs/<seq>-qa-deepseek.md`。
- 需要盯实时流时，在固定副屏/终端运行 `watch --task-dir "<TASK_DIR>"`（默认不弹系统窗口）。需要纠偏时对原 Codex 角色使用 `steer --role build --message "纠偏内容"`，随后重新验证。
- 若开启 `--run-l1` / `--l1-cmd` 时 L1 校验失败，脚本会保存 `runs/<seq>-qa-l1.log` 并直接熔断中止，跳过调用 DeepSeek（零额外 API 费用）。
- 若判 `FAIL`，脚本自动暂停；人类拍板后：
  - **有 Codex**：执行定向返工（把 P0 清单喂给隔离 Codex 修复并重跑 L1）：
    ```bash
    python <KIT_ROOT>/scripts/dispatch.py fix --task-dir "<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>" --repo "<REPO_ROOT>"
    ```
  - **无 Codex 账号退路**：由 Antigravity 读取 `runs/*-qa-deepseek.md` 完成修复，然后重跑 `dispatch.py qa --task-dir ... --repo ... --run-l1`；后续 `pr-draft` / `record-agy` / `billing` 全程无 Codex 依赖。

### 独立 Evaluator 盲审隔离规则（防 sycophancy）
- **只喂证据，不喂开发过程辩解**：把 `PLAN.md`（Done Criteria）+ `git diff`（或变更文件清单）+ L1/L2 真实运行日志交给独立 Sub-agent；
- **Evaluator Prompt 必须包含 6 条硬约束**：
  1. **禁止复述 Generator 内容**：必须做 Bloom Evaluate 层独立评判，指出具体行号与证据；
  2. **逐条核验 Done Criteria**：按 Rubric（A 实测通过 / B 部分验证 / C 仅代码目检 / F 未达标或空壳）打分；
  3. **检查集合自闭合**：新增状态/字段/配置是否都有完整写入、读取与清理闭环；
  4. **检查环境耦合**：是否硬编码了特定本机路径、端口、单 OS 语法或脆弱假设；
  5. **检查回归与安全边界**：是否有静默吞错、未授权越界、金额/判空/并发隐患或无故改坏旧逻辑；
  6. **输出明确裁决**：`PASS` / `FAIL`（附必须修复的 P0/P1 清单）。

### 主 Agent 裁决汇总（Harness 核心七）
回收 Evaluator 结果后，主 Agent 必须在回复最顶部给出清晰真结论，并将完整报告写入 `<VAULT_PROJECT_DIR>/tasks/YYYY-MM-DD-<slug>/qa-report.md`（`<VAULT_PROJECT_DIR>` 按 `~/.dev-harness/local-config.json` 或环境变量解析，Windows 默认 `D:\workspace\work-vault\01-projects\<repo>`）：

```markdown
### QA 终审裁决
- **判定**：✅ PASS / ❌ FAIL / ⚠️ NEEDS_REVIEW
- **1 句话理由**：...
- **冲突裁定（如有多视角分歧）**：采信 X，理由 Y
- **下一步**：进入人工拍板门 #2 提 PR / 先修复 P0 项后复验
```

- 判定为 `FAIL` → 先修复 P0/P1 问题并重跑 L1/L2 与受影响项复审，直到 `PASS`。

---

## 第 4 步：人工拍板门 #2 → 规范提交与 PR 交付

1. **M / L 档停在拍板门 #2**：向用户展示 QA 终审裁决、变更文件范围、`git diff --stat` 与拟定提交信息，待人类明确拍板后再执行 Git 写操作。
2. **提交硬红线核对**：
   - 核对当前分支名符合项目约定（不误提主干 `main`/`master`）；
   - 严禁运行 `git clean -fd`；
   - Commit Message **严禁包含 `Co-Authored-By`**；
   - 公司代码严禁推送至任何公网 GitHub 或外部个人仓库。
3. **生成结构化 PR 说明与价值翻译汇报稿**（M/L 档可先跑 `python <KIT_ROOT>/scripts/dispatch.py pr-draft --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>"` 由 DeepSeek 低成本出初稿，再由 Antigravity 核对事实定稿）：
   - **PR 说明**：背景与变更目标 / 核心改动清单 / L1+L2+L3 验证证据 / 回滚与风险说明；
   - **阶段/交付对外同步短稿（3–5 行，可直接发群/负责人）**：按「针对什么痛点基线（Before）→ 啃下哪 1–2 个真实难点 → 实测达成什么结果/对比（After）→ 下一步计划」输出；**所有数据必须源自真实实测，严禁虚报或写成纯流水账**。
4. 若本次启用了 `--worktree`，合入确认后运行 `python <KIT_ROOT>/scripts/dispatch.py worktree-clean --task-dir "<TASK_DIR>" --repo "<REPO_ROOT>"` 安全清理派生目录（严禁 `git clean -fd`）。
5. PR 提交完成后，提醒进入 `/dev-retro` 做 5 分钟单需求复盘。
