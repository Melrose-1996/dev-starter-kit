---
up:
related:
date: 2026-05-27
source: 🟦 Anthropic Prithvi（具体段落位置待补）
type: permanent
---

**context anxiety**：agent **自己感知到** context 接近上限时，行为模式开始劣化：
- 不愿提出探索性想法（怕浪费 token）
- 急着收尾、跳过深思
- 偷工减料、删减必要的分析步骤

这是**心理压力式**的行为模式，**不是单纯窗口大小问题**。

**200k → 1M 解决了什么**：把上限挪远，绝对容量更大。

**没解决什么**：
1. **冷区注意力衰减**——1M 里大部分内容很久没读过，attention 计算成本和效果都下降，模型实际能"调用"的远不到 1M
2. **任务足够长还是会满**——真实开发跑半天，1M 也会满
3. **agent 知道"我快满了"这件事本身**就会触发劣化，不管上限是 200k 还是 1M

**真正的解法（不是扩窗）**：
- **compaction**——压缩旧 context，保留摘要
- **context reset**——关键节点重启，从干净状态开始
- **Communication via files**——持久化外置，让长期信息出 context、住到文件系统

**反直觉点**：扩窗反而可能**让 context anxiety 更严重**——因为 agent 装下更多冷数据，attention 被稀释，"我快满了"的焦虑发生在更不可预测的节点。

# References
- [[Communication via files]] —— context anxiety 的根本解
- [[Harness 五组件框架]] —— "记忆层"为 context anxiety 提供 offload 机制
