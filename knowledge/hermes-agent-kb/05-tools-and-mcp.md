# 40+ 工具与 MCP：连接一切

> **前端类比**：内置工具就像浏览器原生 API（DOM、Fetch、Canvas），MCP 就像 npm 生态的第三方库。Toolset 机制则是 Tree-shaking——只引入需要的，减少 bundle 大小（token 消耗）。

## 五大类工具

| 类别 | 核心工具 | 干什么用 |
|---|---|---|
| 执行类 | terminal、code_execution、file | 跑命令、执行代码（沙箱隔离）、读写文件 |
| 信息类 | web、browser、session_search | 搜索网页、浏览器自动化、检索历史对话 |
| 媒体类 | vision、image_gen、tts | 理解图片、生成图片、文字转语音 |
| 记忆类 | memory、skills、todo、cronjob | 操作记忆层、管理 Skill、任务规划、定时调度 |
| 协调类 | delegation、moa、clarify | 委派子 Agent、多模型推理、向用户请求澄清 |

**值得单独拎出来的**：
- **session_search**：FTS5 全文索引搜索历史对话，配合 LLM 摘要，让 Agent 能回忆"上周我们讨论过的那个方案"。大多数 Agent 没这个能力。
- **moa**（Multi-model Orchestrated Answering）：同时调用多个 LLM，综合回答。适合事实核查或技术判断等高可靠性场景。
- **cronjob**：自然语言定义定时任务。"每天早上9点帮我看 GitHub 通知"→ 自动创建定时触发。

## Toolset：按需启用

40+ 个工具全开不合理。Toolset 机制在 `config.yaml` 里按功能分组启用或禁用：

```yaml
toolsets:
  - web          # 网页搜索
  - terminal     # 终端命令
  - file         # 文件操作
  - skills       # Skill 管理
  - delegation   # 子 Agent 委派
  # - homeassistant  # 不需要就注释掉
```

启用工具越少 → Agent 注意力越集中 → 响应越快 → token 消耗越少。

Toolset 也是安全边界（约束层的落地）：精确控制 Agent 能碰什么、不能碰什么。

## MCP：6000+ 应用的统一接口

MCP（Model Context Protocol）：Anthropic 2024 年底提出的开放标准，AI 工具世界的 USB 接口。

Hermes 支持两种连接方式：

| 方式 | Server 位置 | 适用场景 | 性能 |
|---|---|---|---|
| stdio | 本机子进程 | 本地工具、文件系统、数据库 | 快，无网络开销 |
| HTTP (SSE) | 远程服务器 | 云服务、团队共享的 Server | 取决于网络 |

**per-server 工具过滤**：一个 MCP Server 可能暴露 20 个工具，但你可以只让 Agent 用其中 3 个。最小权限原则在 Agent 时代比以往任何时候都重要。

## 工具权限与沙箱：三重约束

1. **Toolset 控制**：config.yaml 里启用的工具才能被调用，最粗粒度的开关
2. **code_execution 沙箱**：代码在隔离环境中运行，和系统环境分开
3. **子 Agent 受限工具集**：委派子 Agent 时可指定它能用的工具子集

安全敏感场景建议：只启用必要 Toolset，并通过 MCP per-server 过滤进一步限制。宁可 Agent 来问"我需要 XX 权限"，也不要默认全开。

## 原生工具 vs MCP 怎么选

- **用原生工具**：终端命令、文件操作、Web 搜索、图像生成、记忆管理、子 Agent 委派。内建工具经过深度优化，响应快，行为可预测。
- **用 MCP**：GitHub、数据库、Slack、Jira、Google Drive 等外部服务。需要特定 API 协议才能访问。

判断标准：Hermes 已内置的能力用内置的；需要和外部服务交互的用 MCP。

## MCP + Skill 的组合威力

MCP 解决"能连什么"，Skill 解决"怎么用"。

示例：GitHub MCP + 代码审查 Skill → Hermes 按你的标准自动审查代码。数据库 MCP + 周报生成 Skill + cron 定时任务 → 每周五自动查数据、生成周报、发到 Slack。

**知识来源**：Hermes Agent 橙皮书 §06, §11