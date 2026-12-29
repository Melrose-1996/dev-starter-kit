---
up:
related:
date: 2026-05-28
source: 🟦 Anthropic Prithvi 文章 §Iterating on the harness
type: permanent
---

Prithvi 的关键发现：**模型升级后，原来为弱模型设计的 harness 组件可以去掉**。

## 4.5 → 4.6 的简化路径

| 组件 | 4.5 时代 | 4.6 时代 | 原因 |
|---|---|---|---|
| **Sprint 构造** | 必需 | 可去掉 | 模型能原生处理长任务 |
| **Context Reset** | 必需 | 可去掉 | 4.6 不再有 context anxiety |
| **Per-sprint 评估** | 必需 | 可简化为 end-of-run 一次 | 模型能力提升，边界外移 |

## 简化原则

Prithvi 的方法论：
> 「Every component in a harness encodes an assumption about what the model can't do on its own, and those assumptions are worth stress testing.」

每个 harness 组件都对应一个「模型做不好」的假设。模型升级后，这些假设需要**重新验证**。

## 边界移动隐喻

```
模型能力边界 ──────────────────────────────→

4.5: |-----Solo 区域-----|======= GAN 区域 =======|
4.6: |----------- Solo 区域 ----------|=== GAN 区域 ==|
```

- **Solo 区域**：模型自己能搞定，不需要 Evaluator
- **GAN 区域**：模型做不好，必须用 GAN 架构

模型升级 → Solo 区域扩大 → GAN 区域缩小

## 实践启示

1. **每次模型升级都要 review harness**——去掉不再需要的组件
2. **不要一次性删光**——逐个移除，观察效果
3. **保留「如果需要可以加回来」的能力**——不要硬编码

这和花叔的 [[能力补丁的剪枝必须按实际使用的模型]] 完全一致：
- **能力补丁类**：模型升级后可以删
- **领域知识类**：模型再强也猜不到，必须保留

## 案例数据

| 版本 | 任务 | 成本 | 产出质量 |
|---|---|---|---|
| 4.5 Solo | 2D 游戏制作 | $9 | 不可用 |
| 4.5 Harness | 2D 游戏制作 | $200 | 可用 |
| 4.6 Harness (简化版) | DAW 制作 | $124 | 可用 |

4.6 版本的 harness 比 4.5 便宜 **38%**（$200 → $124），同时仍然产出可用软件。

# References
- [[能力补丁的剪枝必须按实际使用的模型]] —— 互补：花叔同观点
- [[100 行哲学]] —— 互补：harness 要精简，不要过度