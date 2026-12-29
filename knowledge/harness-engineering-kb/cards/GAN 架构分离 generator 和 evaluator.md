---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「Why naive implementations fall short」段
type: permanent
---

**AI 自评是结构性死路——突破口不是"让 generator 自我批判"，而是"把生成和评估彻底分家"。**

## 核心论点

让 generator 自己批判自己是反人性、反 AI 性的。Prithvi 直接给出工程判断：

> 🟦 "**Tuning a standalone evaluator to be skeptical turns out to be far more tractable than making a generator critical of its own work.**"
>
> **中译**：把一个独立的评估者调教得挑剔，远比让生成者批判自己的工作要容易得多。

——**调教挑剔的 evaluator** vs **教 generator 自我批判**，前者工程上**容易得多**。

## 灵感来源：GAN（生成对抗网络）

借用 2014 年 Goodfellow 提出的 GAN：生成器造假、判别器识别真假，两者对抗中互相变强。Prithvi 把这个机制从 ML 领域搬到软件工程：

| GAN（机器学习）| Prithvi 三角架构（软件工程）|
|---|---|
| Generator（造假图）| Generator agent（写代码/出设计）|
| Discriminator（判别真假）| Evaluator agent（QA / 挑刺）|
| 通过对抗驱动质量 | 通过对抗驱动产出质量 |

🟩 花叔 §08 把这个映射钉死：「**代码审查和 QA 在结构上等同于 GAN 中的判别器**」。

## 为什么"分家"才有效

generator 写代码时已经把自己的思路认定为"对的"——再让它打破这个认知，是反人性的。AI 是同一回事，**而且更严重**——它连"想再看看"的羞耻心都没有（参见 [[AI 没有羞耻观所以无法自举]]）。

**分家的本质是把"羞耻心"外部化**——不靠 generator 自觉，靠一个独立角色强制提供反馈。

# References

- [[AI 没有羞耻观所以无法自举]] —— 根因：分家是为了外部化"羞耻心"
- [[AI 评 AI 不可靠所以必须独立 evaluator]] —— 同主题旧卡，本卡更聚焦"分家"机制本身
- [[criteria 的双重身份]] —— 分家之后的下一个问题：evaluator 凭什么打分？
- [[GAN 只用在自评不可靠且后果严重的节点]] —— 不是所有节点都需要 GAN
- [[Harness 五组件框架]] —— GAN 是反馈层的核心 mechanism
