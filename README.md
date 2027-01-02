# dev-starter-kit（纯净脱敏开发习惯、Skills 与方法论仓）

> **这是什么**：完全脱敏、零前司信息、零求职隐私的**通用工程配置与知识包**。新电脑 / 新公司开荒时直接克隆本仓，配合下方 1 句口令即可配齐开发习惯、工程护栏、UI 设计库、AI 工程方法论、Obsidian 纯净工作库与 MemPalace 记忆系统。

## 目录总览

| 目录 / 文件 | 内容说明 |
| --- | --- |
| `rules/GLOBAL_RULES.md` | 核心全局规则（可直接作为 `GEMINI.md` / `CLAUDE.md` / `AGENTS.md`） |
| `rules/*.md` | 8 份按需专项规则（`dev-lifecycle.md`、`anti-patterns.md`、`frontend-security-coding.md`、`long-session-hygiene.md`、`decision-making.md`、`learning-workflow.md`、`learning-teaching.md`、`ui-design.md`） |
| `skills/` | 12 个纯净通用 Skills（新增 4 个研发闭环：`repo-onboard`、`feature-plan`、`feature-qa-pr`、`dev-retro`，配套模板已内嵌至各自 `SKILL.md` / `references/` 自包含；原有 8 个：`agent-team-translator`、`build-with-agent-team`、`create-team-skill`、`daily`、`learn-orchestrate`、`memory-doctor`、`remember`、`ui-design`） |
| `hooks/` | 跨平台 Python 3 标准库 Hook。`inject-pitfalls.py` 在 `SessionStart` 注入本地防坑索引。`guard-delegate.py` 在 `PreToolUse` 执行防绕过门禁，默认拦截新建源码文件或单次修改超过 30 行源码的请求 |
| `scripts/` | 零依赖纯 Python 3 跨模型隔离派单引擎（`dispatch.py` + `harness_dispatch/`：Antigravity 总控调度隔离 Codex Build + DeepSeek 物理只读 L3 盲审 + 渐进 Worktree + 报销台账月度导出） |
| `docs/` | 给人看的速查文档（`dev-lifecycle-cheatsheet.md`：7 阶段流程、三模型分工、三档路由与过渡口令一屏速查卡，可直接放进 Obsidian `02-learning/` 随时翻） |
| `knowledge/` | 脱敏公开方法论库（`software-engineering-principles.md`、`harness-engineering-kb`、`hermes-agent-kb`、`ui-design-kb`） |
| `templates/` | Windows 开荒提示词、Obsidian + MemPalace 3.3.1 安装 SOP、纯净工作 Vault 骨架、`project-harness/` 4 份研发档案模板、`hooks/` 双平台 Hook 模板、`local-config.example.json`、`obsidian-appearance/` 纯外观样式包、`verify-setup.ps1` 与 `VERIFICATION_RUBRIC.md` |

## 新电脑一键交给 AI 的启用口令

```text
请先读取当前仓库的 README.md、rules/GLOBAL_RULES.md 和 templates/ 下的 SOP，按以下顺序帮我初始化：
1. 先按 `templates/windows-dev-setup-prompt.md` 做阶段 0 只读体检，汇报后再装环境；
2. 安装规则与 Skills（先备份旧文件）：
   - 将 `rules/GLOBAL_RULES.md` 写入全局入口文件（如 `~/.gemini/GEMINI.md` 或 `~/.gemini/config/GEMINI.md`）；
   - 将 `rules/` 下其余 8 份专项规则（不含 `GLOBAL_RULES.md`，避免双份加载）复制到 `~/.gemini/config/rules/`；
   - 将 `skills/` 下全部 12 个子目录（含各自 `references/`）完整复制到 `~/.gemini/config/skills/`；
3. 按 `templates/obsidian-and-mempalace-setup.md` 安装 Obsidian、复制 `work-vault-skeleton/`、部署全新空 MemPalace 3.3.1；
4. 配置防坑注入和派单门禁 Hook（Windows 写 JSON 必须使用**无 BOM UTF-8**，如用 Python 或 `[IO.File]::WriteAllText(..., [Text.UTF8Encoding]::new($false))`）：
   - 参照 `templates/local-config.example.json` 写入 `~/.dev-harness/local-config.json`（指向本机 `work-vault\01-projects`）；
   - Windows 上检查 `%USERPROFILE%\.codex\config.toml`，缺失时创建，已有时先备份。按下方「Windows 派单配置」合并模型和沙箱设置，以无 BOM UTF-8 保存。
   - 备份原有 `~/.gemini/config/hooks.json`（如有），按 `templates/hooks/hooks.windows.json` 合并注册 `dev-harness-pitfalls`（SessionStart）和 `dev-harness-delegate-guard`（PreToolUse）。两条命令都要替换为本机真实的 `python.exe` 与 `dev-starter-kit` 绝对路径（避开 `WindowsApps` 假别名）。
5. 完成后严格按 `templates/VERIFICATION_RUBRIC.md` 运行 `templates/verify-setup.ps1` 并贴出全部原始输出 + MemPalace 5 步重启闭环原始 JSON（不要自己打 PASS，也不要在当前对话自答盲测题）。
```

## 已有公司电脑增量同步与升级口令（单向只读拉取）

> 适用于已按上述流程初始化好的公司 Windows 电脑（单向 `git pull`，**严禁**从公司电脑反向 push 任何内容）。

```text
请帮我增量同步 `D:\workspace\dev-starter-kit` 的最新工程研发方法论与 Hook，只读拉取不向远端推送：
1. 在 `D:\workspace\dev-starter-kit` 执行 `git status`（确认干净）与 `git pull --ff-only origin main`；
2. 先备份原有全局规则文件和 `~/.gemini/config/hooks.json`（如有，保留 `.bak`），再精准更新：
   - 用 `rules/GLOBAL_RULES.md` 更新当前生效的全局 `GEMINI.md`（先核实本机生效路径是 `~/.gemini/GEMINI.md` 还是 `~/.gemini/config/GEMINI.md`）；
   - 将 `rules/dev-lifecycle.md` 复制到 `~/.gemini/config/rules/dev-lifecycle.md`（不要把 `GLOBAL_RULES.md` 复制进 `rules/`）；
   - 将 4 个新增研发 Skill（`repo-onboard`、`feature-plan`、`feature-qa-pr`、`dev-retro`，含各自 `references/`）完整复制到 `~/.gemini/config/skills/`，并同步更新 `remember/SKILL.md`（确保已部署总数为 12）；
3. 用**无 BOM UTF-8**（建议直接用本机真实 Python 写盘，禁止 PowerShell 5.1 `Set-Content -Encoding UTF8`）配置 Hook：
   - 核对 `~/.dev-harness/local-config.json` 的项目目录和 `codex.binary`。找不到 Codex CLI 时门禁自动放行，按无账号流程执行。
   - 检查并备份已有的 `%USERPROFILE%\.codex\config.toml`，按下方「Windows 派单配置」补齐模型和沙箱设置，缺失时创建。保留其他配置，以无 BOM UTF-8 保存。
   - 按 `templates/hooks/hooks.windows.json` 合并更新 `~/.gemini/config/hooks.json`。保留 `dev-harness-pitfalls`（SessionStart），新增 `dev-harness-delegate-guard`（PreToolUse 防绕过门禁）。核对两条命令中的 `python.exe` 和脚本实际路径，保留其他已注册 Hook。
   - 在仓库根目录用真实 Python 运行 `python -W error -B hooks/guard-delegate.py --self-test`，确认 `ok` 为 true、4 项通过。下一步自检报告应显示 `has_delegate_guard=True`。
4. 运行 `powershell -NoProfile -ExecutionPolicy Bypass -File "D:\workspace\dev-starter-kit\templates\verify-setup.ps1"`，并直接用本机真实 `python.exe` 干跑一次 `D:\workspace\tools\mempalace-env\Scripts\python.exe -B D:\workspace\dev-starter-kit\hooks\inject-pitfalls.py --dry-run` 与 `D:\workspace\tools\mempalace-env\Scripts\python.exe -B D:\workspace\dev-starter-kit\scripts\dispatch.py doctor`，贴出全部原始输出给我终审（如需启用 DeepSeek 报销计量，按 `templates/local-config.example.json` 补齐 `billingDir` 并设置本机环境变量 `DEEPSEEK_API_KEY`）。
```

## Windows 派单配置

新电脑初始化和增量同步都要核对 `%USERPROFILE%\.codex\config.toml`。将模型字段放在第一个表头之前，已有 `[windows]` 时在原表内更新 `sandbox`，避免重复定义。

```toml
model = "gpt-6.3-astra"
model_reasoning_effort = "high"

[windows]
sandbox = "mxc"
```

用无 BOM UTF-8 保存后运行 `templates/verify-setup.ps1`。若遇到 `powershell.exe blocked by policy`，先检查第 8 节的编码和沙箱结果。自检也识别 `unelevated` 和 `elevated`。

- Windows 实测 `--sandbox` 与 `--approve-for-me` 互斥，派单已传 `--sandbox` 时不要再追加另一项。
- `--l1-cmd` 优先调用独立脚本，避免 `cmd.exe` 把裸 `<`、`>` 当成重定向。命令自身报错时先修正命令再派单。
- DeepSeek QA 默认使用 `high` 和 128K（131072 tokens）防截断。可用 `--reasoning-effort low|high|max|none` 选择一档，用 `--max-tokens` 覆盖预算。疑似推理截断且正文为空时，非 `low` 档自动降至 `low` 重试一次。

## 安全边界

- 本仓**不含**任何公司代码、内部域名、求职资料、个人隐私或真实项目密钥；
- 如在公司电脑使用，严禁把公司代码或内部受控文档提交回本仓库。
