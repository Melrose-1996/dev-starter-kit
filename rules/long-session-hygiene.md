---
trigger: model_decision
description: 当处理超长会话、大体积工具输出（>5KB 网页抓取或 >300 行文件读取）、或排查会话体积膨胀与交接 brief 时激活。
---

> 来源同步自 `rules/long-session-hygiene.md`

# 长会话健康度规则

防止单 session jsonl 体积失控（体积过大后上下文稀释、检索变慢且长连接超时风险上升）。

## 核心原则

**对话历史只装"对话主线"，所有大体积工具产出落盘 + 引用。**

这是「Communication via files」原则在工具调用层的延伸——长期信息外置到文件系统，让 context 保持精炼。

## 硬约束

| 触发 | ❌ 反例 | ✅ 正例 |
| --- | --- | --- |
| webSearch/webFetch 结果 >5KB | 整段 HTML 进 tool_result | 落盘 `/tmp/<topic>-<ts>.md`，对话留摘要+路径 |
| Read 文件 >300 行 | 一次读全文 | 分段读，对话贴 `file.ts:120-180` 这样的 line range |
| 同一截图 | 重复贴 base64 | 第一次贴后续用 image-cache 路径文本引用 |
| PDF/书/长文档 | 大段塞对话 | 落盘 SB `learning/<topic>/literature/`，用 `[[卡片]]` 引用 |

## 判定线（按 jsonl 体积）

| 状态 | 阈值 | 行动 |
| --- | --- | --- |
| 正常 | <5MB | 无 |
| 警戒 | 5-10MB | 建议 `/compact` 或排查是否有该落盘的 tool_result |
| 危险 | 10-20MB | 强烈建议起新 session |
| 不可继续 | >20MB | **不要 resume**——用 handoff brief 接续 |

## 紧急 SOP：session 已超 20MB 且响应卡住

不要 `claude --resume` 大 session（会再次触发流式响应超时）。改用：

1. 用 Python/Bash 从 jsonl 提取真实对话（过滤 tool_result + system-reminder + command-caveat）
2. 整理 handoff brief（主线话题 / 当前进度 / 关键文件路径 / 待办事项）
3. 新 session 启动时用 brief 重建上下文

## 检查命令

```bash
# 查看当前项目所有 session 体积
ls -lah <AGENT_PROJECTS_DIR>/<project-slug>/*.jsonl

# 统计某个 session 的 tool_result 大小
python3 -c "
import json, sys
total, big = 0, []
with open('<session>.jsonl') as f:
    for i, line in enumerate(f):
        try:
            d = json.loads(line)
            if d.get('type') == 'user' and len(line) > 10000:
                big.append((i, len(line)))
                total += len(line)
        except: pass
print(f'>10KB lines: {len(big)}, total {total/1024/1024:.1f}MB')
"
```
