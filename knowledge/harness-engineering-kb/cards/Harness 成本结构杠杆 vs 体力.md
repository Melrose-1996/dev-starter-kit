---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文 V2 DAW 实验成本表 + 🟧 claude 拆出杠杆/体力分类
type: permanent
---

**Prithvi V2 实验成本分布：Planner 0.4% / Build 91% / QA 8.4%。Planner 和 QA 是杠杆型成本（小钱撬大方向），Build 是体力型成本（无法压缩、必须干）。**

## 实证数据：DAW 实验完整成本表

🟦 Prithvi 给 GPT 同一句话「用 Web Audio API 在浏览器里造一个完整功能的 DAW」：

| Agent & 阶段 | 耗时 | 成本 | 占比 |
|---|---|---|---|
| Planner | 4.7 分钟 | $0.46 | 0.4% |
| Build R1 | 2 小时 7 分 | $71.08 | 57% |
| QA R1 | 8.8 分钟 | $3.24 | 2.6% |
| Build R2 | 1 小时 2 分 | $36.89 | 30% |
| QA R2 | 6.8 分钟 | $3.09 | 2.5% |
| Build R3 | 10.9 分钟 | $5.88 | 4.7% |
| QA R3 | 9.6 分钟 | $4.06 | 3.3% |
| **合计** | **3 hr 50 min** | **$124.70** | **100%** |

## 三种成本性质

| 阶段 | 占比 | 性质 | 含义 |
|---|---|---|---|
| **Planner** | 0.4% | **杠杆**（小成本撬大方向）| 4 毛 6 撑起整个项目方向，跑歪下游全废 |
| **Build** | 91% | **体力活**（无法压缩，必须干）| AI 也好、人也好，写代码就是最贵的 |
| **QA** | 8.4% | **杠杆**（小成本捕获致命问题）| 10 美金不到，捕获 generator 漏的 last mile 细节 |

## 关键观察 1：iteration 边际成本递减

```
Build R1: $71（57%）—— 从 0 到 1 造完整应用
Build R2: $37（30%）—— 修第 1 轮 bug + 补缺失功能
Build R3: $6（4.7%）—— 收尾微调
```

**第 3 轮成本只有第 1 轮的 8.3%**——iteration 越多，每轮越便宜。这呼应 [[GAN 架构的判停悖论]] 里的 plateau（平台期）现象。

## 关键观察 2：QA 的"穿透力"远大于成本占比

QA 只占 8.4% 总成本，但反馈极具体——能定位到 `fillRectangle` 函数没绑 mouseUp 这种细节。Prithvi 评价：

> 🟦 "**The generator was still liable to miss details or stub features when left to its own devices, and the QA still added value in catching those last mile issues** for the generator to fix."
>
> **中译**：当 generator 自己干活时，仍容易漏细节或留桩功能；QA 仍能在"最后一公里"问题上发挥价值。

## 实操含义

```
✅ Planner 阶段「该不该投入精力」：必须做
   理由：0.4% 成本撬动方向，跑歪了下游全废

✅ Evaluator 阶段「该不该投入精力」：必须做
   理由：成本控制 8-10%，价值是 catch last mile bugs

🔍 Build 阶段「该不该减少轮次」：能减就减
   理由：第 3 轮性价比已很低，可 plateau 检测 + 人类拍板停
```

## 对杂交体路线的支撑

这张成本表是 [[HITL 不是 GAN 升级版而是另一种 trade-off]] 和 [[Harness 三阶段对人类的替代性]] 的**实证依据**——AI 能干的不止 Build，连 Planner 和 QA 都能干（$0.46 / $10.39 比雇人便宜得多）。

但**满分不等于真好**（Goodhart）—— Plan/QA 输出处仍必须人类把关。

# References

- [[GAN 架构的判停悖论]] —— iteration 边际成本递减是 plateau 现象的体现
- [[HITL 不是 GAN 升级版而是另一种 trade-off]] —— 成本表支撑 HITL 在普通开发者场景的合理性
- [[Harness 三阶段对人类的替代性]] —— 直接基于这张成本表推出的核心论断
- [[Harness 架构要匹配预算约束]] —— Prithvi 实验是实验室方案，普通开发者要简化版
