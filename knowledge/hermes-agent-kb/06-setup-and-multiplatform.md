# 安装配置与多平台接入

> **前端类比**：Hermes 的部署就像前端项目的部署选项——本地开发（local）、Docker 容器化（隔离干净）、VPS 部署（生产环境 24/7 在线）。Gateway 则像是 BFF 层，统一处理来自不同客户端（Telegram/Discord/Slack）的请求。

## 三种安装方式

### 方式一：本地安装（5 分钟上手）

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
# 编辑 ~/.hermes/config.yaml 填入模型 API Key
hermes
```

### 方式二：Docker（隔离干净）

```bash
docker pull nousresearch/hermes-agent:latest
docker run -v ~/.hermes:/opt/data nousresearch/hermes-agent:latest
```

关键：`-v ~/.hermes:/opt/data` 映射数据卷。所有状态（记忆、Skill、配置）都在 `/opt/data`。

### 方式三：$5 VPS 24/7 运行

| VPS 提供商 | 月费 | 说明 |
|---|---|---|
| Hetzner CX22 | ~$4/月 | 性价比最高，欧洲节点 |
| DigitalOcean Droplet | $5/月 | 新加坡/美西节点 |
| Vultr | $5/月 | 东京节点延迟低 |

不跑本地 LLM 内存占用 <500MB。Serverless 方案（Daytona/Modal）空闲时休眠，成本趋近于零。

## config.yaml 核心配置

```yaml
model:
  provider: openrouter
  api_key: sk-or-xxxxx
  model: anthropic/claude-sonnet-4
terminal: local  # local/docker/ssh/daytona/modal/singularity
gateway:
  telegram:
    token: YOUR_BOT_TOKEN
  discord:
    token: YOUR_BOT_TOKEN
```

### 模型选择

| Provider | 推荐模型 | 适用场景 |
|---|---|---|
| OpenRouter | Claude Sonnet 4 / GPT-4o | 200+ 模型可选，灵活切换 |
| Nous Portal | Hermes 3 系列 | 官方推荐，深度适配 |
| OpenAI | GPT-4o / o3 | 直连 OpenAI API |
| z.ai / 智谱 | GLM-5 | 国内用户友好 |
| Ollama | Hermes 3 8B/70B | 完全离线，隐私优先 |

⚠️ 2026 年 4 月起，Anthropic 封禁了第三方工具通过 Claude 订阅访问 Claude。仍可通过 API key 按量付费使用，但成本更高。建议优先考虑 OpenRouter 或 Nous Portal 的 Hermes 3 系列。

## 多平台 Gateway

一个网关进程同时监听所有已配置平台，共享同一个 Agent 实例、同一套记忆、同一组 Skill。

### Telegram（最推荐的入口）

配置最简单、体验最好的移动端入口。创建 Bot 不需要审核，Token 即开即用。支持语音消息，通勤路上直接说。

### 跨平台对话连续性

Telegram 上说的话，CLI 里能接着聊。Discord 频道里讨论的内容，Slack 里也能引用。Hermes 只有一个大脑，不管从哪个入口进来。

### 自动化调度

Gateway 支持 cron 调度，用自然语言定义定时任务。结果通过 Gateway 推送到指定平台。不只是被动响应，可以主动干活。

## 典型部署方案

```
$5 VPS (Ubuntu 22.04)
├── Hermes Agent 核心
├── Messaging Gateway
│   ├── Telegram Bot（手机随时可达）
│   ├── Discord Bot（团队协作）
│   └── Slack App（企业场景）
├── ~/.hermes/
│   ├── state.db（所有对话历史）
│   ├── skills/（自动积累的能力）
│   └── config.yaml（一个文件搞定）
└── 模型调用 → OpenRouter API
```

**知识来源**：Hermes Agent 橙皮书 §07, §08, §09