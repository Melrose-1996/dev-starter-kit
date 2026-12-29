---
up:
related:
  - "[[Sprint Contract 的 4 个必备槽位]]"
  - "[[criteria 的双重身份]]"
  - "[[AI 评 AI 不可靠所以必须独立 evaluator]]"
date: 2026-06-06
gate: human-override
gate_detail: |
  人类拍板放行(2026-06-08 用户)。质量已验证:value/hypothesis/fabrication/granularity
  4 个独立 sub-agent judge 全 PASS(run a903425f/b21d7e7c);backlink 因 模型服务波动 sub-agent
  屡次中途断连,由主 agent(Opus 4.8)补跑机械对称性检查=8/8 PASS(注:主 agent 自查,非独立 judge,可信度略低)。
  未拿到 5/5 独立 gate 全绿,根因是 模型服务波动+judge 节点无重试(task#51),非卡片质量问题。
source: 🟦 Prithvi §82/§46 + 🟧 用户 工程实践
type: permanent
---

# evaluator 4 维评分尺与一票否决

Prithvi 描述 full-stack evaluator 怎么给每个 sprint 打分时,写了这么一句(§82):

> It then graded each sprint against both the bugs it had found and a set of criteria modeled on the frontend experiment, **adapted here to cover product depth, functionality, visual design, and code quality. Each criterion had a hard threshold, and if any one fell below it, the sprint failed** and the generator got detailed feedback on what went wrong.
>
> (它拿"已发现的 bug"加上"一套从前端实验改造来的标准"——这里调整为覆盖**产品深度、功能性、视觉设计、代码质量**——来给每个 sprint 打分。**每一维都有一条硬阈值,只要任何一维掉到阈值之下,这个 sprint 就判失败**,生成器会拿到详细的失败反馈。)

这句话里藏着一个很多人会读漏的设计决策:这 4 维**不是加权平均**。

直觉上,我们见过的评分系统大多是"四项分数加起来取个总分,过 60 算及格"——某一项烂可以靠别项拉回来。但 Prithvi 这里用的是"hard threshold + 一票否决":4 个维度各自都有自己的红线,**短板决定下限**,任何一维触线整个 sprint 就 fail,哪怕另外三维满分。这是一种刻意的悲观,因为一个产品"功能没 bug 但代码烂到没人能维护",或者"代码漂亮但核心功能跑不通",都不该算交付成功——这些状态用平均分会被掩盖,用一票否决才会被揪出来。

这个机制我手里有现成的活样本。**ETC 评审里的 Pessimist 角色**就是这么干的:它扫描已完成项,只要发现 Done#7 这一条没达标,直接判 `CANNOT_PUBLISH`——不管其他几十条做得多好。当时我第一反应是"是不是太严了,一条不行就全卡",后来读到这段才明白,这正是 hard threshold 的精神:**Pessimist 的职责不是给你算综合得分,是守住每一条红线**。把它换成加权平均,Done#7 的问题就会被其他高分项稀释掉,然后带病发布。

另一个锚点是 **Agent 编排平台-deliverable-contract 的 evaluator**,它的 4 个维度是"可验证性 / 颗粒度 / 在 Scope 内 / 完整性"——和 Prithvi 的"产品深度/功能/视觉/代码质量"不是同一组词,但结构一模一样:每维都是独立的卡口,而不是凑总分。这说明 4 维评分尺不是某个具体领域的偏方,而是 evaluator 的通用骨架——**领域换了,维度名换了,"任一维触线即否"的判定逻辑不变**。

第二个容易读漏的点是这 4 维的**来历**。Prithvi 说得很直白:"a set of criteria modeled on the frontend experiment, adapted here"——它是从 §46 前端实验的 4 条标准(Design quality / Originality / Craft / Functionality,设计质量/原创性/工艺/功能性)**演化**来的,适配到 full-stack 场景。前端那 4 条是纯主观审美的尺子;搬到全栈,主观的"原创性/工艺"被替换成更可验证的"产品深度/代码质量",但"4 个独立维度"这个数量和"各自卡阈值"这个结构被保留了下来。这是 [[Composition over Invention 组合优于发明]] 的一次具体落地——不是凭空发明新评分体系,而是把跑通过的前端尺子改造迁移。

如果要给"短板决定下限"找个生活类比:**一栋房子有地基、墙体、水电、采光四样**,地基塌了,墙再漂亮、采光再好,这房子也不能住人。你不会说"地基 0 分但其他三项 90 分,平均下来 67 分还算及格"——地基是硬阈值,触线即废。但要记住,类比只是帮你记住"短板决定下限"这个直觉,真正的设计依据是 Prithvi 那句 "Each criterion had a hard threshold, and if any one fell below it, the sprint failed",类比替代不了原文。

# References

- [[Sprint Contract 的 4 个必备槽位]] —— 4 维评分尺是 evaluator 侧的验收标准,sprint contract 是 generator/evaluator 协商出的同款验收口径,两者咬合
- [[criteria 的双重身份]] —— 同一套 criteria 既给 generator 当施工图、又给 evaluator 当评分尺
- [[AI 评 AI 不可靠所以必须独立 evaluator]] —— 4 维 + hard threshold 是"如何让独立 evaluator 真的严"的具体手段
