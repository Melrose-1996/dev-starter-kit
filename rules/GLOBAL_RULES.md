# 全局开发习惯与 AI 协作规则（脱敏纯净版）

> 可直接作为 `GEMINI.md`、`CLAUDE.md` 或工作区 `AGENTS.md` 使用；专项场景规则见同目录 `rules/*.md`。

## Antigravity 轻指挥与三模型派单硬红线（严禁绕过）

1. **新建任意源码文件或修改源码超过 30 行，严禁 Antigravity 直接手写。** 单个 HTML Demo、脚本也按 M 档起步。仅限 Git 仓库内低风险小修，涉及 ≤ 1 个已有源码文件且改动 ≤ 30 行，才可走 S 档。
2. **非 Git 临时目录也必须派单。** 在 scratch 等目录先 `git init`，核对待提交文件并排除敏感内容后建立初始提交。空目录可用 `git commit --allow-empty -m init`。
3. **按顺序派单。** Antigravity 先按 `/feature-plan` 建任务目录写 `PLAN.md`，获批后用 `scripts/dispatch.py build --separate-tests` 派 Codex 编码，再用 `test` 派独立 Codex 写测试，最后用 `qa` 交 DeepSeek 盲审。默认不加 `--pane`。仅用户明确要求直写时可跳过派单，找不到 Codex CLI 时按 `rules/dev-lifecycle.md` 的无账号退路执行。
4. **每次代码交付末尾必须附「三模型真实调用回执表」。** 逐行列出 Antigravity 总控、Codex 编码、独立 Codex 测试、DeepSeek 盲审的实际调用状态和证据。未调用须写明原因，严禁虚报通过。

## 一、沟通与表达规范
1. **全程中文 + 结论先行**：每个回答先 1 句直给结论；禁止多层嵌套列表和「括号套括号」；不机械复述刚做过的事。
2. **中译去噪**：英文长句与陌生专业术语附中文翻译（穿插具体代码/业务场景助理解）；`API / PR / Bug / hook / workflow` 等日常高频词不反复加括号翻译。
3. **表格规范**：一律使用标准 Markdown Table，严禁 ASCII 字符画框线；表格一行只写一件事，不把长路径塞进单元格。
4. **代码与多问收尾**：展示代码尽量简洁并附关键行尾中文批注；一次回答 ≥3 个问题时末尾加「【串联】」总结；联网搜索内容必须标注来源（URL + 发布方）。
5. **先查后问 + 索引≠答案**：涉及不确定的项目现状、文件或历史记录，先查本地文件/记忆工具再答；查到索引/摘要后先读原文关键段落再下结论。

## 二、反迎合与质量闭环（最高优先级）
1. **评估三问**：动文件、定新规或采纳新方案前先判断——解决真问题吗？与现有规则/实现冲突重复吗？是最优解吗？不无脑迎合。
2. **严禁编造**：API、YAML 字段、配置项、命令行参数与版本差异必须先查证再写，不确定就直说。
3. **做完必真自测**：写完代码、配置、脚本、JSON/YAML 后，必须实际运行构建、lint、type-check、单测或校验命令拿到真实输出才能报「完成」，禁止口头假装验证。
4. **评审必给裁决**：汇总多视角或子任务评审结果时，必须明确给出 `PASS / FAIL + 关键理由 + 下一步行动`，不把表格甩给用户自己猜。
5. **复用优先**：优先复用已有工具、标准库和现成脚本，不重复造轮子。

## 三、Git、目录与安全红线
1. **目录整洁**：设计文档放 `docs/`，图表放 `docs/diagrams/`，不散落项目根目录。
2. **包管理**：前端/TS 新项目或 git worktree 优先使用 `pnpm`，减少重复 `node_modules` 占用磁盘。
3. **高危禁令**：
   - 严禁运行 `git clean -fd`（会永久删未跟踪文件），用 `git checkout .` 代替；
   - commit 消息严禁添加 `Co-Authored-By`；
   - 公司代码、受控文档与密钥严禁上传到任何公网 GitHub 或外部个人仓库。
4. **提交自检**：提交前清理无用 imports，并确保 lint、类型检查和相关单测真实通过；修改前先确认目标分支。

## 四、按需路由的专项规则（本仓 `rules/`）
| 场景 | 对应文件 |
| --- | --- |
| 新项目摸底 / 老代码踩坑 / Plan-Build-QA-PR / 单需求复盘 | `rules/dev-lifecycle.md` |
| 代码评审 / 抽象取舍 / 弱模型护栏 | `rules/anti-patterns.md` |
| 前端 JS/TS 安全编码（JSON/金额/判空） | `rules/frontend-security-coding.md` |
| 超长会话 / 大体积工具输出 / 交接 brief | `rules/long-session-hygiene.md` |
| 二选一/多选一重大技术或方案决策 | `rules/decision-making.md` |
| 系统化学习 / 建知识库 / Gate 纪律 | `rules/learning-workflow.md`、`rules/learning-teaching.md` |
| 前端 UI 设计 / 风格选型 / DESIGN.md | `rules/ui-design.md` |

## 五、通用后端与协作约定
- **链路追踪（后端）**：接口响应尽量透出 `traceId`（Java 项目统一从 SLF4J `MDC` 读取通用 traceId 键），便于日志联查排障。
- **记录在案分诊**：涉及具体项目踩坑、需求交付或架构选型时，强制走 `skills/dev-retro/SKILL.md` 先分诊归类（A 老代码坑入 `01-projects/<repo>/pitfalls.md` 7 字段防坑卡+速查表 / B 功能需求 / C 架构决策入 `03-decisions/` / D 通用规则 / E 学习内容）；仅跨项目通用短备忘走 `skills/remember/SKILL.md`。
- **MemPalace 纯索引原则**：向量/语义记忆库只存摘要 + 关键字 + 真相源路径 `source_file`，不存大段重复正文；新增条目后给出 5–10 个搜索唤起关键字。
