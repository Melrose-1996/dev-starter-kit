---
type: SOP（信息 intake 流程）
created: 2026-06-10
updated: 2026-12-06
purpose: AI 工程与前端前沿信息的「渠道地图 + 分诊判据 + 定时雷达 + 被动深扫」双轨方案。
source: 🟦 deep-research 验证（2026-06-10）+ 🟧 Prithvi §144/§197 分诊思想 + 2026-12-06 每日早 8 点定时雷达升级与双盲评审复盘
trigger: 轨道 A（定时推送）：每日 08:00 自动推送 Top 5（Daily AI & Frontend Tech Digest）；轨道 B（被动深扫）：用户 说"扫一下最新 / 看看有什么新动态 / intake"
---

# AI & 前端工程信息流 intake SOP

> **触发方式（2026-12-06 升级为双轨制）**：
> - **轨道 A（每日早 8 点轻量定时雷达）**：通过 Antigravity 定时自动化 `Daily AI & Frontend Tech Digest`（`CRON_TZ=Asia/Shanghai 0 8 * * *`）与 Muse 同步标准，每天 08:00 从 10 个一手信源（AI 6 + 前端 4）筛选最近 24~72h 的 Top 5，靠「最多 5 条 + 宁缺毋滥」控制阅读负担在 2 分钟内。
> - **轨道 B（被动按需深扫）**：用户 想系统扫一遍时说"扫一下最新 AI 工程动态"，按原核心层/跟进层/备查层深扫。
> **前提已验证**：核心渠道可正常检索/抓取（2026-12-06 已通过双盲独立 sub-agent 实测验证）。

## 一、渠道地图（按扫描频率分三层）

### 核心层（每次必扫）

| 渠道 | URL | 默认分诊档 | 备注 |
|---|---|---|---|
| Anthropic 工程博客 ⭐ | `anthropic.com/engineering` | 🟦 深啃 | harness 设计第一源头（Prithvi 那篇就在这）。周更 |
| Claude release notes | `support.claude.com/en/articles/12138966-release-notes` | 极速扫 | 看模型能力变化（影响做减法判断）。无原生 RSS，需 fetch |
| Claude Code CHANGELOG | `github.com/anthropics/claude-code/blob/main/CHANGELOG.md` | 深啃 | 用户 在用的工具。RSS: `raw.githubusercontent.com/anthropics/claude-code/main/feed.xml` |

### 跟进层（双周扫）

| 渠道 | URL | 默认档 |
|---|---|---|
| Latent Space (swyx) | `latent.space` | 扫读（实践聚合，周2更，年度 AI Engineer Reading List）|
| Simon Willison | `simonwillison.net` | 扫读（⚠️ deep-research 未独立验证 feed，但 fetch 实测可访问）|
| Sebastian Raschka | `magazine.sebastianraschka.com` | 扫读（同上，未验证 feed）|

### 备查层（按需，用到才扫）

| 渠道 | URL |
|---|---|
| OpenAI 模型/Codex | `help.openai.com/en/articles/9624314-model-release-notes` + `developers.openai.com/api/docs/changelog` |
| Google Gemini | `ai.google.dev/gemini-api/docs/changelog` |
| Cursor | `cursor.com/changelog`（有"Improved Agent Harness"专节）|
| Aider | `aider.chat/HISTORY.html` |
| LangChain/LangGraph | `changelog.langchain.com` |
| 中文实践者 | `baoyu.io` / `ihower.tw/blog` |

## 二、分诊判据（两道筛）

### 第一道：相关性筛
> **"这材料能帮我手上/接下来的事吗?"**
- ❌ 无关 → **归档**（列清单，不读，不愧疚——§197 追不完是常态）
- ✅ 有关 → 进第二道

### 第二道：深度筛（3 维 → 四档处理）

| 维度 | 问什么 |
|---|---|
| 来源等级 | 🟦一手 / 🟩实践解读 / 🟨工具 / 🟧个人? |
| 信息密度 | 新范式/新方法论 vs 增量更新/changelog? |
| 可复用性 | 能落进卡片网/工程实践，还是只是 know-of? |

```
深啃   ← 🟦一手 + 新范式 + 高可复用  → 开 kb / 穿插主线 + 走完整 learn-orchestrate 落卡链
扫读   ← 🟩实践解读 + 有亮点非范式   → 落 1-3 张精华卡，跳过 gate
极速扫 ← changelog + 只是能力更新    → 不落卡，只记"变了什么"，更新已有卡
归档   ← 不确定价值 / 暂时无关       → 存 literature/，灯塔"待评估"区登记一行
```

## 三、执行流程（Claude 收到"扫一下"后怎么做）

1. fetch 核心层 3 个渠道（必），按需补跟进/备查层
2. 对每条新内容跑两道筛，自动分档
3. **只把【深啃/扫读】级的拿给 用户**，【归档】级的列一个清单（标题+一句话+URL）供他扫一眼
4. 用户 挑要深入的 → 深啃的走 learn-orchestrate（开 kb 或穿插主线），扫读的当场落 1-3 卡
5. 归档的存 literature/ + 灯塔登记

## 四、本 SOP 是什么（元说明）

这 = 给 用户 的学习 harness 加一个**自动 intake 入口阀**。本质是把"处理 Hermes 2.0 那次"（归档→sub-agent 评估→决定穿插/新开→登记灯塔）标准化成可复用流程。**渠道地图告诉去哪找，分诊判据告诉找到后怎么处理，Claude 能 fetch 让"找"这步自动化。**

## 五、轨道 A：每日早 8 点 AI / 前端 Top 5 定时雷达规范（2026-12-06 新增）

### 1. 10 个官方/一手信源（AI 6 + 前端 4）

| 序号 | 领域 | 来源名称 | 抓取入口 | 备注 |
| --- | --- | --- | --- | --- |
| 1 | AI 工程 | Anthropic Engineering & Research | `anthropic.com/engineering` / `research` | Harness / Agent 第一源头 |
| 2 | AI 模型 | OpenAI Research & Engineering | `openai.com/news/research/` / `engineering/` | 基础模型、推理与系统工程 |
| 3 | AI 前沿 | Google DeepMind Blog | `deepmind.google/discover/blog/` | 底层科学、长记忆、多模态 |
| 4 | AI 论文 | Hugging Face Daily Papers | `huggingface.co/papers` | 社区高热共识论文兜底 |
| 5 | AI 论文 | arXiv `cs.CL` & `cs.AI` 最新论文 | `arxiv.org/list/cs.CL/recent` / `cs.AI/recent` | **防漏定向直采**（命中 `Agent Memory`/`Long-Term Memory`/`Context Engineering`/`Harness`/`Agent Evaluation`/`Multi-Agent`/`Reasoning`/`Tool Use`），解决非大厂硬核论文（如 *We Are What We Remember* `arXiv:2611.16223`）不上 HF 榜单的盲区 |
| 6 | AI 实践 | Simon Willison's Weblog | `simonwillison.net` | 高信噪比一线实测与拆解 |
| 7 | 前端框架 | React Official Blog | `react.dev/blog` | 渲染、并发与编译器范式源头 |
| 8 | Web 平台 | Chrome for Developers | `developer.chrome.com/blog` | 浏览器底层、Web API 与 DevTools MCP |
| 9 | 前端语言 | TypeScript Official Blog | `devblogs.microsoft.com/typescript/` | 原生 Go 编译器、类型与标准演进 |
| 10 | 前端基建 | Vite / VoidZero Blog | `vite.dev/blog` / `voidzero.dev/blog` | 下一代前端构建工具链（Rolldown/Oxc） |

### 2. 四道硬门禁（来自 2026-12-06 独立双盲评审复盘）

2026-12-06 对 Muse（38.0/50）与 Antigravity 首版试跑（34.0/50）做独立双盲联网核验后，沉淀出 4 条防翻车硬门禁：
1. **72h 时效硬红线**：必须核验真实发布日期，严格落在最近 24~72 小时内；严禁为凑“高相关性”拉入超期旧文，宁缺毋滥。
2. **版本与 URL 零拼接门禁**：版本号（Beta / RC / 正式版）与 URL 必须直接复制自原文标题与最终 canonical URL（避免把 `7.1 RC` 误报为正式版并拼出死链）；arXiv 论文优先 `https://arxiv.org/html/<id>` 并提取核心框架图（Figure 1 / teaser）。
3. **信源配额平衡**：单次 Top 5 中 arXiv 论文最多占 2~3 条，每次必查 Anthropic / OpenAI / DeepMind 顶级官方动态与前端官方更新。
4. **格式与配图发前自检**：三档标签（`【适合深度学习】` / `【稍微了解】` / `【熟悉】`）严禁留空反引号；图片必须用标准 `![配图](真实URL)` 独立成行（无真图则省略，严禁编造图床）；正文用 3~4 句阮一峰周刊风（痛点冲击 → 核心机制与硬核数据 → 对 AI 工程/TS 项目/SQLite/TS 的长期价值）。

### 3. 定时自动化落地
- Antigravity 定时自动化：`Daily AI & Frontend Tech Digest`（`daily-ai-frontend-digest`，`CRON_TZ=Asia/Shanghai 0 8 * * *`）。
- Muse 端共用同一套升级版 Prompt，保持跨端信息流标准一致。

## 关联

- 分诊思想根：[[evaluator 不是固定开关而是按任务难度的动态成本]]（§144 按价值动态决定）+ [[harness 空间不缩小只移动所以工程师不会被淘汰]]（§197 追不完不必追）
- 深啃走的流程：`~/.claude/skills/learn-orchestrate/skill.md`
- caveat：版本号/"最新模型"会几周过期（渠道持久，例子会变）；只有 Claude Code feed.xml 是确认的一手 RSS，其他需 fetch 轮询
