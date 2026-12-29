---
up:
related:
date: 2026-05-27
source: 🟩 花叔《Harness Engineering》§03
type: permanent
---

Prompt、Context、Harness 不是 3 个并列的概念，而是**层层包含**：

```
Prompt（你说的话）⊂ Context（你给的信息）⊂ Harness（整个运行环境）
```

每次往外扩一层，是同一件事的"三次觉醒"：
- 第一次：原来怎么问 AI 很重要 → Prompt Engineering（2022-2024）
- 第二次：不只是怎么问，给什么信息更重要 → Context Engineering（2025）
- 第三次：不只是信息，AI 在什么环境里运行、有什么约束、怎么获得反馈，这整套才是关键 → Harness Engineering（2026）

⚠️ 易错点：Harness ≠ Context 堆叠。从 Context 到 Harness 是**新增**了 Context 没有的东西（约束、反馈、编排），不是复制堆叠。

花叔金句：「Context Engineering 解决了「给 AI 看什么」，没解决「AI 在什么环境里运行」。你可以给 AI 完美的上下文，但如果没有工具去执行、没有约束去遵守、没有反馈循环来自我修正，上下文再好也只是一堆漂亮的参考资料。」

# References
- [[Harness 是 AI 工作时的整个运行环境]]
- [[Harness 五组件框架]]
