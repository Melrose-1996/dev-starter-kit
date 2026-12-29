---
up:
related:
date: 2026-05-27
source: 🟦 Anthropic Prithvi + 🟩 SB [[Agent Teams]]
type: permanent
---

**Communication via files（通过文件通信）**：多个 agent 之间不直接对话，而是把**产出落到文件系统**——一个 agent 写 `output.md`，下一个 agent 读 `output.md`。

**为什么不用直接消息传递**：
1. **context 不被对话日志吞掉**——文件是 context 之外的存储
2. **持久化**——agent 中断、重启、跨会话都不丢
3. **可审计**——人类可以打开任意一个文件查"上一步发生了什么"
4. **可替换**——任何一个 agent 都可以被换掉，只要它读写同样的文件契约

---

⚠️ **关键澄清：不要混淆两种多 agent 架构**（这条我自己讲错过，必须明确记下）

| | Sub Agents | Agent Team |
|---|---|---|
| 通信 | **隔离**，子代理之间不通信 | **peer-to-peer 实时沟通** |
| 任务管理 | 主代理派发、子代理独立工作 | **共享任务列表** |
| 实例 | Claude Task 工具（最常用的那个） | Claude Agent Team 功能 |
| 对应概念 | 单 agent + 委派 | **Communication via files 的实际载体** |

**所以 Communication via files 在 Claude 生态的对应物 = Agent Team**（不是 Sub Agents）。

---

**当前 Agent Team 的局限**（来自 SB [[Agent Teams]] 卡片明列）：
1. 还是试用性能力，不利于生产项目
2. Token 消耗巨大
3. 不可靠性与幻觉
4. **并行冲突**——多 agent 改同一个文件互相覆盖

**关键洞察**：Agent Team 架构已经对了（共享任务 + p2p + 文件），但**工程成熟度还差一截**——并行冲突解决、契约约束、产出格式标准化都还没长齐。这又是 [[Harness 是长出来的不是设计出来的]] 的活体案例：架构出来了，规则还在长。

# References
- [[Agent Teams]] —— SB 上的 Agent Team 卡片（peer-to-peer + 共享任务）
- [[Sub Agents]] —— 易混淆的对照概念
- [[Harness 是长出来的不是设计出来的]] —— 解释为什么 Agent Team 架构对但成熟度差
- [[context anxiety 不是窗口大小问题]] —— Communication via files 是其根本解
- [[Sprint Contract 是 agent 工作的验收合同]] —— Agent Team 真要 work，需要的下一块拼图
