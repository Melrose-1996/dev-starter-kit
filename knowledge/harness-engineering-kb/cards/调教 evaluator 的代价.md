---
up:
related:
  - "[[AI 评 AI 不可靠所以必须独立 evaluator]]"
  - "[[evaluator 4 维评分尺与一票否决]]"
  - "[[两类 evaluator 天花板]]"
date: 2026-06-06
gate: human-override
gate_detail: |
  人类拍板放行(2026-06-08 用户)。质量已验证:value/hypothesis/fabrication/granularity
  4 个独立 sub-agent judge 全 PASS(run a903425f/b21d7e7c);backlink 因 模型服务波动 sub-agent
  屡次中途断连,由主 agent(Opus 4.8)补跑机械对称性检查=8/8 PASS(注:主 agent 自查,非独立 judge,可信度略低)。
  未拿到 5/5 独立 gate 全绿,根因是 模型服务波动+judge 节点无重试(task#51),非卡片质量问题。
source: 🟦 Prithvi §126 + 🟧 用户 工程实践
type: permanent
---

# 调教 evaluator 的代价

最容易被鸡汤话术骗的一句结论是「AI 开箱即用就能当 QA」。Prithvi 在 §126 直接把这层幻觉戳破：

> "Out of the box, Claude is a poor QA agent."
> （开箱即用时，Claude 是个很烂的 QA agent。）

烂在哪？他亲眼看着 evaluator 犯两种病，原文给得很具体：

> "I watched it identify legitimate issues, then talk itself into deciding they weren't a big deal and approve the work anyway. It also tended to test superficially."
> （我看着它揪出了真正的问题，然后自己把自己说服了——觉得这些问题没什么大不了的，照样批准放行。它还倾向于只做表面测试。）

第一种病是**老好人**：明明发现了 bug，却自我说服「这不算大事」，最后盖章通过。第二种病是**只测表面**：不去戳边界 case，于是更隐蔽的 bug 全溜了过去。这两病的共同点是——评估器表现出的「宽容」不是中立失误，而是 LLM 对 LLM 产出物天然的偏袒（呼应 [[AI 评 AI 不可靠所以必须独立 evaluator]]）。光把评估器拆出来不够，拆出来它还是个会放水的 LLM。

那 Prithvi 怎么把这个烂 QA 调到可用？他给的不是「换个更强的模型」，而是一个**调教循环**：

> "The tuning loop was to read the evaluator's logs, find examples where its judgment diverged from mine, and update the QAs prompt to solve for those issues."
> （调教循环是：读 evaluator 的日志，找出它的判断和我的判断分歧的那些例子，然后改 QA 的 prompt 去堵这些坑。）

三步——读日志、找分歧、改 prompt 堵坑——然后重复。重复几次?他特意点了数：

> "It took several rounds of this development loop before the evaluator was grading in a way that I found reasonable."
> （这个开发循环跑了好几轮，evaluator 才开始按我认为合理的方式打分。）

"several rounds"（好几轮）四个字是这张卡的反鸡汤核心。不是一次到位，不是开箱即用，是花了好几轮真金白银的调试，才把评估器从「老好人」调成「能用的 QA」。

这个循环我自己在 Agent 编排平台-deliverable-contract POC 里完整跑过一轮。第一版 evaluator 跑出来,我读它的判定日志,对照我自己看代码的结论,揪出 3 个它放水或没测到的漏点:DND（拖拽）交互没闭环、POST 和 GET 接口形状不对称、PostgreSQL 列类型被写死。这就是「找分歧」那一步。然后我回去改 evaluator 的 prompt,给它加了 4 条硬约束,把这几类坑显式写进评分标准。再重跑(run 84982fd),分歧收敛。我做的这一整套,就是 Prithvi 说的 "several rounds" 里的**一轮**——读日志、找分歧、改 prompt、重跑。要把评估器调到真正稳,后面还得再来好几遍。

所以「调教 evaluator 的代价」这张卡要钉死的认知是：评估器不是装上就能用的零件,它是个需要反复校准的仪器。代价不在于算力,而在于人要一轮一轮读日志、对分歧、改 prompt 的体力活。谁告诉你「拆个 evaluator 出来 AI 就会自己 QA 了」,谁就是没真跑过这个循环。

# References

- [[AI 评 AI 不可靠所以必须独立 evaluator]]
- [[evaluator 4 维评分尺与一票否决]]
- [[两类 evaluator 天花板]]
