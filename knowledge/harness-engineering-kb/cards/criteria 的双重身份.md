---
up:
related:
date: 2026-06-01
source: 🟦 Anthropic Prithvi 文「Frontend design」段 + 🟧 个人提炼「磨刀不误砍柴工」
type: permanent
---

**criteria（评分标准）在 GAN 架构里有双重身份——既是 evaluator 的打分尺，也是 generator 的隐式 style guide。事前措辞的力量大于事后反馈的微调。**

## 双重身份

| 身份 | 给谁看 | 起什么作用 |
|---|---|---|
| **打分尺**（明面）| evaluator | 评估产出时的客观标准 |
| **隐式 style guide**（隐藏）| generator | 提前告诉 generator "你将被这几项评判，自己掂量" |

## 关键证据：还没反馈，generator 已经变好了

🟦 Prithvi 实验观察：

> "Even on the first iteration, outputs were noticeably better than a baseline with no prompting at all."
>
> **中译**：哪怕在第一次迭代（evaluator 还没给反馈），输出就明显比"没有 prompt 的 baseline"好。

注意"第一次迭代"——evaluator **完全没打过分**，generator 第一次产出已经超过 baseline。**唯一变量**是 prompt 里多了那 4 条 criteria。

——**criteria 的措辞本身就在塑造 generator**，不需要等反馈循环。

## 中文版表达：磨刀不误砍柴工

| 中文俚语 | Prithvi 的发现 |
|---|---|
| **磨刀**（事前投入）| 打磨 criteria 措辞 |
| **砍柴**（事中执行）| evaluator 反馈循环 |
| **磨刀不误砍柴工** | criteria 写得好 → generator 第一轮就推开 baseline → evaluator 反馈才有意义 |

## 工程实践含义

- criteria 写得**精准、有指引性**（"the best designs are museum quality"）→ generator 第一次出活就已经不错
- criteria 写得**空泛**（"设计要好看"）→ evaluator 反馈再多轮也救不回来

**做 GAN 架构时，criteria 措辞的打磨可能比搭 evaluator 反馈循环更值得花精力**——因为前者是"事前结构性约束"，后者是"事后微调"。事前的力量永远大于事后微调。

## 反过来看：埋下了 Goodhart 隐患

criteria 同时被 generator 看到，意味着 generator 会**直接针对 criteria 优化**——这正是 Goodhart 定律开始作祟的入口（参见 [[Goodhart 定律在 GAN 架构里的体现]]）。**criteria 的双重身份既是优势，也是病灶**。

# References

- [[GAN 架构分离 generator 和 evaluator]] —— 双重身份是分家架构必然产生的副作用
- [[Goodhart 定律在 GAN 架构里的体现]] —— 双重身份的暗面
- [[100 行哲学]] —— 同源思想：事前结构性约束 > 事后微调
- [[Harness 五组件框架]] —— criteria 横跨指令层 + 反馈层
