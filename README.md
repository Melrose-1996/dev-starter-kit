# dev-starter-kit（纯净脱敏开发习惯、Skills 与方法论仓）

> **这是什么**：完全脱敏、零前司信息、零求职隐私的**通用工程配置与知识包**。新电脑 / 新公司开荒时直接克隆本仓，配合下方 1 句口令即可配齐开发习惯、工程护栏、UI 设计库、AI 工程方法论、Obsidian 纯净工作库与 MemPalace 记忆系统。

## 目录总览

| 目录 / 文件 | 内容说明 |
| --- | --- |
| `rules/GLOBAL_RULES.md` | 核心全局规则（可直接作为 `GEMINI.md` / `CLAUDE.md` / `AGENTS.md`） |
| `rules/*.md` | 6 份按需专项规则（8 条工程原则反例、前端安全编码、长会话卫生、富兰克林决策法、学习工作流、UI 设计规范） |
| `skills/` | 8 个纯净通用 Skills（`agent-team-translator`、`build-with-agent-team`、`create-team-skill`、`daily`、`learn-orchestrate`、`memory-doctor`、`remember`、`ui-design`） |
| `knowledge/` | 脱敏公开方法论库（`software-engineering-principles.md`、`harness-engineering-kb`、`hermes-agent-kb`、`ui-design-kb`） |
| `templates/` | Windows 开荒提示词、Obsidian + MemPalace 3.3.1 安装 SOP、纯净工作 Vault 骨架、`obsidian-appearance/` 纯外观样式包、`verify-setup.ps1` 只读验收脚本、`VERIFICATION_RUBRIC.md` 终审打分标准 |

## 新电脑一键交给 AI 的启用口令

```text
请先读取当前仓库的 README.md、rules/GLOBAL_RULES.md 和 templates/ 下的 SOP，按以下顺序帮我初始化：
1. 先按 `templates/windows-dev-setup-prompt.md` 做阶段 0 只读体检，汇报后再装环境；
2. 将 `rules/GLOBAL_RULES.md` 安装到本机 AI 工具全局规则（先备份旧文件），并按需复制/挂载本仓 `rules/` 与 `skills/` 到工具实际加载目录；
3. 按 `templates/obsidian-and-mempalace-setup.md` 安装 Obsidian、复制 `work-vault-skeleton/`、部署全新空 MemPalace 3.3.1；
4. 完成后严格按 `templates/VERIFICATION_RUBRIC.md` 运行 `templates/verify-setup.ps1` 并贴出全部原始输出 + MemPalace 5 步重启闭环原始 JSON（不要自己打 PASS，也不要在当前对话自答 Q1–Q5，盲测题由我另开空白会话执行）。
```

## 安全边界

- 本仓**不含**任何公司代码、内部域名、求职资料、个人隐私或真实项目密钥；
- 如在公司电脑使用，严禁把公司代码或内部受控文档提交回本仓库。
