---
up:
related:
date: 2026-05-28
source: 🟦 Anthropic Prithvi 文章 §Full-stack coding
type: permanent
---

Sprint Contract = GAN 架构在软件开发中的**工程化落地形式**。

## 核心机制

在每个 sprint **开始前**，Generator 和 Evaluator 坐下来谈判一份合同：

| 合同内容 | 谁负责 | 目的 |
|---|---|---|
| **要实现什么** | Generator 提出 | 明确 scope |
| **怎么验证 done** | Generator 提出 | 定义验收标准 |
| **审查是否合理** | Evaluator 审核 | 确保不偏离 spec |

只有双方达成一致，Generator 才开始写代码。

## 为什么需要它？

Prithvi 的解释：
> 「The product spec was intentionally high-level, and I wanted a step to bridge the gap between user stories and testable implementation.」

产品 spec 是「高层次的」，不能直接指导开发。Sprint Contract 是**从 spec 到可测试代码的桥梁**。

## 合同示例

Prithvi 文中 Sprint 3 的合同有 **27 条验收标准**，例如：

| 合同条款 | Evaluator 检查结果 |
|---|---|
| Rectangle fill tool allows click-drag to fill | ❌ FAIL — 只在起点/终点放 tile，没有 fill 区域 |
| User can select and delete placed entity spawn points | ❌ FAIL — 删除逻辑要求同时有 `selection` 和 `selectedEntityId`，但点击只设后者 |
| User can reorder animation frames via API | ❌ FAIL — 路由定义顺序错误，`reorder` 被当成 frame_id 解析 |

**每条标准都是可验证的行为**——不是「代码写得好不好」，而是「功能能不能用」。

## 判据：Contract vs Contract-less

| 场景 | 推荐方式 |
|---|---|
| **spec 足够详细**（每条需求都可直接测试） | 可省略 Contract |
| **spec 高层次**（用户故事级别） | 必须有 Contract |
| **模型能力强**（4.6+） | 可从 per-sprint 简化为 end-of-run 一次评估 |
| **模型能力弱**（4.5 及以前） | 必须 per-sprint Contract |

Prithvi 的迭代路径：
- 4.5 时代：per-sprint Contract + context reset
- 4.6 时代：去掉 sprint 构造，只在最终做一次评估

这和 [[能力补丁的剪枝必须按实际使用的模型]] 完全一致—— harness 组件是**模型相关的**。

## 形式

Contract 本质上是**交接班文件**（handoff artifact）的一种：
- Generator 写 → Evaluator 读
- 谈判过程也是文件往来
- 谈完后固化，作为本 sprint 的「宪法」

这和 [[Communication via files]] 是同一机制的不同粒度：
- Communication via files = Agent 间通用通信方式
- Sprint Contract = 在 GAN 架构下专用于「验收标准对齐」的场景

# References
- [[Communication via files]] —— 同一机制的不同粒度
- [[能力补丁的剪枝必须按实际使用的模型]] —— 模型升级后 harness 组件可简化
- [[Sprint Contract 是 agent 工作的验收合同]] —— 已有卡片，这里是补充 GAN 视角