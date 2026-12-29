---
up:
related:
  - "[[调教 evaluator 的代价]]"
  - "[[AI 评 AI 不可靠所以必须独立 evaluator]]"
  - "[[evaluator 4 维评分尺与一票否决]]"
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

# 两类 evaluator 天花板

Prithvi 把第一版 harness 的 evaluator 调到他满意之后，仍然在最终产物里看到两类残留问题——而这两类问题的**性质完全不一样，应对手段也完全相反**。原文 §126 把它们并列写在同一句里，但它们说的是两件事。

**天花板一：覆盖不足（广度）。** 原文："undiscovered bugs in more deeply nested features that **the evaluator hadn't exercised thoroughly**"（藏在更深层嵌套功能里的、未被发现的 bug——因为 evaluator 没有充分去走那些地方）。注意关键词是 `hadn't exercised`——evaluator 根本**没走到那个地方**。bug 一直在那儿，evaluator 有判断力，但它的 Playwright 点击路径没覆盖到那个深层入口，所以连看都没看见。这是覆盖广度的问题，不是判断力的问题。

**天花板二：判断力不足（深度）。** 原文紧接着："There was clearly **more verification headroom** to capture with further tuning"（显然还有更多的"验证空间/裕量"可以靠继续调教挖出来）。`verification headroom`（验证裕量）指的是：evaluator 走到了现场，看到了实现，但**判不出**这里有问题——它的鉴别力不够，需要继续 tuning prompt 才能把这部分"看得出却没看出"的判断力补回来。

把两者并排，区别就清楚了：

| 天花板 | 本质 | evaluator 状态 | 怎么破 |
|---|---|---|---|
| 一·广度 | 覆盖不够 | 没走到 | 多跑 / 扩大测试路径 / 加遍历，能补 |
| 二·深度 | 判断力不够 | 走到了看不出 | 换更强 evaluator / 交给人 / 继续调教，多跑没用 |

**辅助类比（不替换原文）：** 想象勇者斗恶龙。天花板一是**你根本没找到恶龙的城堡**——地图上那座塔你压根没去，恶龙好端端在里面，你多刷几遍地图、把没探索的角落都走一遍就能撞见它（覆盖问题，多跑有效）。天花板二是**你找到了恶龙，但你打不过它**——城堡你进了，恶龙就在眼前，可你等级太低、装备太差，看着它却拿它没办法。这时候你再"多去几次城堡"毫无意义，你需要的是升级、换武器，或者叫个更强的队友来（判断力问题，多跑无效，得换人/换工具）。

为什么必须分清楚这两个？因为**误判天花板类型会让你把力气用错方向**。如果你把"深度问题"当成"广度问题"来治，你会拼命让 evaluator 多跑几轮、扩大点击范围——但它本来就走到了现场，问题是看不出，跑一万遍也还是看不出，纯烧 token。反过来，如果你把"广度问题"当成"深度问题"来治，你会拼命调教 evaluator 的判断力 prompt——但那个深层功能它从来没走到过，判断力再强也对一个没访问的页面无能为力。

**真案例锚点。** 用户 的 gate Q2 核心考的就是这个区分。在 Agent 编排平台-deliverable-contract workflow 里，evaluator 通过 Playwright MCP 点击跑起来的应用：如果它从没点进"批量导入"的二级弹窗，那里面的字段校验 bug 就是天花板一（没走到，加一条遍历该弹窗的测试用例即可补上）；如果它点进了弹窗、看到了校验逻辑、却觉得"这个边界情况大概没人触发"而放过——那就是天花板二（走到了看不出/不愿判，对应 §126 前文"watched it identify legitimate issues, then talk itself into deciding they weren't a big deal"，得靠继续 tuning 把鉴别标准压硬，或者干脆交人复核）。同一个 bug 漏掉，根因可能是这两类中的任意一类，处方截然不同——这正是为什么 gate Q2 要逼你说清"是没走到，还是走到了判不出"。

# References

- [[调教 evaluator 的代价]]
- [[AI 评 AI 不可靠所以必须独立 evaluator]]
- [[evaluator 4 维评分尺与一票否决]]
- [[Playwright MCP 让 evaluator 交互式测试]]
- [[停损是主动设界不是被动撞墙]]
