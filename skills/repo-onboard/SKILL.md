---
name: repo-onboard
description: |
  Use when: 刚接手一个新项目或老代码仓库，需要系统摸底目录结构、技术栈、构建/测试命令、Git 规范与高危雷区，并沉淀为外置项目档案与防坑骨架。
  Triggers: "/repo-onboard", "了解这个项目", "摸底老代码", "冷启动项目", "上手新仓库", "onboard repo"
  Capability: 语言无关自动探测仓库事实，写入本地 work-vault 的 project-profile.md 与 pitfalls.md 骨架，并登记本机 MemPalace 索引。
argument-hint: "[项目仓库路径或项目名]"
---

# Repo Onboard Skill（阶段 1：老项目冷启动摸底）

> **核心原则**：**只写实测与读码确认过的事实，严禁猜测或编造命令/架构**；不确定的点一律记入 `❓ 待向团队确认` 清单。

---

## 前置确认

1. 确定目标代码仓根目录 `<REPO_ROOT>` 与项目名 `<repo>`（默认取 Git 根目录名）。
2. 确定公司本地工作 Vault 的项目目录 `<VAULT_PROJECT_DIR>`：
   - 优先读取环境变量 `DEV_HARNESS_VAULT_PROJECTS` / `DEV_HARNESS_VAULT_ROOT` 或本机 `~/.dev-harness/local-config.json`；
   - 默认路径：Windows 为 `D:\workspace\work-vault\01-projects\<repo>`，macOS/Linux 为 `~/work-vault/01-projects/<repo>`。
3. **安全边界**：本 Skill **绝不修改公司业务代码**，也**绝不向公司 Git 仓写入任何未忽略的个人笔记文件**。

---

## 执行步骤（语言无关 5 步只读探测）

> **省额度可选加速（大型老仓库推荐）**：若本机已配置 `DEEPSEEK_API_KEY`，可先运行 `python <KIT_ROOT>/scripts/dispatch.py scan --repo <REPO_ROOT>`，让 DeepSeek (`deepseek-chat`) 低成本扫描目录树与清单文件并产出 `<VAULT_PROJECT_DIR>/onboard-draft.md`（自动记入报销台账），再由 Antigravity 结合下方实测 Git 命令审校核实并定稿 `project-profile.md`。

### 第 1 步：基础形态与工具链探测（只读）
- 扫描顶层目录树（2–3 层）与 README / docs / CONTRIBUTING。
- 识别包管理与构建清单（按实际存在项检查：`package.json`、`pnpm-lock.yaml`、`pom.xml`、`build.gradle`、`pyproject.toml`、`requirements.txt`、`go.mod`、`Cargo.toml`、`CMakeLists.txt`、`Makefile`、`Dockerfile` 等）。
- 识别已有 AI/团队规范（`AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`.editorconfig`、lint/formatter 配置）。

### 第 2 步：确定性命令清单提取（以配置文件原文为准）
从脚本定义（如 `package.json` scripts、`Makefile`、`pom.xml`、CI YAML）提取并逐项标注「已实测 / 待验证」：
- 安装依赖命令
- 本地开发启动命令（及端口/前置中间件依赖）
- 静态检查命令（type-check / lint / format）
- 单元测试 / 集成测试 / 构建命令

### 第 3 步：架构主干与入口追踪
- 定位应用入口（如前端路由/入口页、后端 Controller/API 入口、CLI 入口、核心状态层与数据访问层）。
- 画出 1 张精简的**核心数据流/模块依赖图**（用 Mermaid 或简洁分层说明，不超过 15 行）。
- 列出环境变量模板（`.env.example` / `application*.yml` 键名，**严禁抄录真实密钥值**）。

### 第 4 步：Git 规范与「老代码暗坑热点」扫描
运行只读 Git 命令摸清历史脉络：
- 当前分支与默认主干、近期提交风格（`git log -n 15 --oneline`）
- 高频改动文件 Top 10（通常是业务核心或技术债高发区）：`git log -n 50 --name-only --pretty=format:` 统计频次
- CI/CD 配置（`.github/workflows/`、`.gitlab-ci.yml`、`Jenkinsfile` 等）：确认合入 PR 的真实门禁是什么
- 初步扫描明显的历史风险信号（大文件、缺失测试、多套并存模式、特殊构建脚本），作为首批观察点
- **提炼「痛点、核心难点与现状基线（Before）」**：客观记录当前最影响研发效率/稳定性/体验的 3–5 个真痛点、架构或历史债难点，以及可留存的现状基线数据（如构建耗时、测试缺失现状、高频出错模块、手动步骤），为后续改造提供前后对比依据（注意：仅作内部客观档案沉淀，刚接手时不急着在公开场合指点旧代码）

### 第 5 步：落盘本地 Vault + 索引登记
1. 参照本 Skill 同目录 `references/project-profile.md`（源模板镜像位于仓库 `templates/project-harness/project-profile.md`），生成或更新：
   - `<VAULT_PROJECT_DIR>/project-profile.md`
2. 若 `<VAULT_PROJECT_DIR>/pitfalls.md` 尚不存在，参照本 Skill 同目录 `references/pitfalls.md`（源模板镜像位于仓库 `templates/project-harness/pitfalls.md`）初始化防坑档案：
   - **硬契约（供 Hook 自动抓取，禁止改名）**：必须保留二级标题 `## 开发前防坑速查` 及含 `| 你要改 |` 表头的标准 Markdown 表格。
3. **可选（须先征得用户同意）**：如需兼容未来 Codex 开仓自动读上下文，可在 `<REPO_ROOT>/AGENTS.md` 生成精简无敏感信息的项目命令速查，并将 `AGENTS.md` 追加至本地 `<REPO_ROOT>/.git/info/exclude`（绝不污染团队 `.gitignore` 与 `git status`）。
4. 若本机已配置 MemPalace，调用 `mempalace_add_drawer` 写入 1 条纯索引摘要（`wing="work_projects"`, `room="<repo>"`, `source_file="<VAULT_PROJECT_DIR>/project-profile.md"`），并向用户汇报 5–10 个搜索关键字。

---

## 输出格式（结论先行）

向用户汇报时只给高信息密度干货：
1. **1 句话项目定性**（技术栈 + 形态 + 规模 + 工程成熟度）
2. **核心命令速查表**（标准 Markdown Table：用途 | 命令 | 验证状态）
3. **项目核心痛点、难点与现状基线（Before）Top 3–5**（便于先对齐改进优先级、保留前后对比证据）
4. **`❓ 待向团队/同事确认` 清单**（环境变量来源、联调环境、分支与发布流程等代码里查不到的信息）
5. **已落盘路径与 MemPalace 关键字**
