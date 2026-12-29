---
up:
related:
date: 2026-06-01
source: 🟧 用户在 Q3-2 讨论中提出的洞察 + 🟦 Prithvi 文「stress testing assumptions」段
type: permanent
---

**任何能写成 rule 的反路径依赖机制，本身会形成新的路径依赖。这件事在结构上拒绝被 rule 化——必须保持意识层的警觉。**

## 题目：HITL 的状态衰减问题

[[HITL 不是 GAN 升级版而是另一种 trade-off]] 指出 HITL 有审美疲劳/思维定势的死穴。如何反路径依赖？

🟧 用户在 Q3-1 给出的实操：
- 引入业务方 review（"挑剔的人"）
- 用 ui-design skill 汲取外部好风格（事前 criteria）
- AI 当"打破思维定势"的工具

但用户在 Q3-2 自己点出更深一层：

> 「但是这些是停留在思想层面的事情，如果要将其变成 rules 或者 memory 或者 CLAUDE，我还暂时没有想到具体如何实现。」

**这恰好是答案的一部分。**

## 核心论点：rule 化即固化即过期

```
能写成 rule 的东西
   ↓ 被固化
被固化的东西
   ↓ 不再被检视
开始走向 staleness（过时）
   ↓ 无人察觉
形成新的路径依赖
```

——所以反路径依赖**在结构上拒绝**被 rule 化，必须保持意识层警觉。

## Prithvi 暗示的 meta-rule

🟦 Prithvi 文：

> "when a new model lands, it is generally good practice to **re-examine a harness, stripping away pieces that are no longer load-bearing**"
>
> **中译**：每次新模型发布，最好的做法是重新审视 harness，剥掉那些不再起作用的部分。

这条**不是 rule，是 meta-rule（元规则）**。它不告诉你「检查什么」、「什么时候检查」、「什么算"不起作用"」——它**只强制你保持思考**。

## 落到 CLAUDE.md / memory 的极限形态

只能以一条**强制定期质疑所有其他 rule 的元规则**形式存在：

```markdown
## 元规则：定期清扫

每月/每季度回头检查所有 rule（CLAUDE.md / reference / memory），
对每条问：「这条规则现在还在阻止真实问题吗？还是只是惯性？」

不阻止真实问题 → 删
仍在阻止 → 留
不确定 → 标记观察一个月
```

**再往下展开就走样了**——因为更细的 rule 就开始把"反路径依赖"本身固化，变成新的路径依赖。

## 对应到现有实践

用户的 SB 体系**已经在做这件事**，只是没明文打包成元规则：

| 现有实践 | 在做反路径依赖什么 |
|---|---|
| `memory-doctor` skill 定期跑 | 检查 memory 是否过时 |
| MEMORY.md 末尾"已迁移"区 | 标记规则迁移历史，避免遗忘 |
| 每月 SB 卡片 review | 检查"这张卡多久没用了？过时吗？" |
| 模型升级时回顾 CLAUDE.md | "对弱模型友好"的规则是不是该改 |

**该做的事是**：把这些零散实践打包成**一条元规则**挂在 CLAUDE.md 显眼位置——让"自我清扫"本身成为持续意识。

## "水无常形"——中文版表达

🟧 用户原话：「**水无常形，除了具体遇到的问题点... 需要明确记录下来，其他的并不要过分的去固定思维，从而形成"惯性"。**」

这句话和 Prithvi 的「stress testing assumptions」是同一回事的两种表达——**前者从哲学角度讲，后者从工程角度讲**。

# References

- [[HITL 不是 GAN 升级版而是另一种 trade-off]] —— 反路径依赖是 HITL 的必备配套
- [[Harness 是长出来的不是设计出来的]] —— 长出来需要配套剪枝机制，剪枝判断本身不能被固化
- [[100 行哲学]] —— "每条都问：删掉它会让 AI 犯错吗"——同样的检视思想
- [[约束分能力补丁和领域知识两类]] —— 剪枝判据，但判据本身要定期检视是不是过期
