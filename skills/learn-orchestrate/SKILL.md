---
name: learn-orchestrate
description: |
  Use when: 学习方法论编排入口——主 claude 在学习 Harness Engineering（或任何系统化学习）
  时按这条 skill 调度 3 个 sub-agent 编排：planner-eval / gate-eval / card-quality-eval。
  Triggers: 用户说 "继续主线学习" / "开 Section N" / "出题" / "我答完了" / "准备落库" 时自动按本 skill 工作流走
  Capability: 把 self-eval 漂移（claude 自欺欺人 approve）和 sycophancy（迎合用户）从学习流程
  里结构性排除。3 个独立 sub-agent + 异步执行 + 分级阻塞。
---

# 学习编排 skill（解决 self-eval 漂移 + sycophancy）

## 何时启用本 skill

任何学习场景，**主 claude 接管 generator + planner + evaluator 三角**时本应避免——但单 agent 跑学习必然漂移（Prithvi §126 documented）。

启用本 skill 后，主 claude 只演 **generator（讲解）+ orchestrator（调度）**，3 个 evaluator 角色派出去单独跑。

## 总体架构

```
你说"继续主线学习"
   ↓
🤖 [开新主题首次] 建 {topic}-kb/学习进度.md（SSOT，没有则建）
   ↓
🤖 调用 learning-planner-eval（异步）→ 段落分段评审
   ↓ 等结果
✅ 通过 → 同步进度表（登记新子段 + 状态 ⚠️ 待学）→ 开讲该 Section
   ↓ 讨论 N 轮
你说"出题"
   ↓
我出题 Q1..Q5
   ↓ 你答 Q1
🤖 调用 learning-gate-eval(Q1) 异步 → 你可继续答 Q2
   ↓ 你答 Q2
🤖 调用 learning-gate-eval(Q2) 异步
   ↓ ...
（Q1 评估回来时打断通知，适当时间）
   ↓ 所有 Q 答完 + 所有 gate-eval 结果回
✅ 全 PASS → 准备落卡 + 同步进度表（子段状态 ⚠️→✅）
   ↓
🤖 调用 learning-card-quality-eval（异步）→ 不卡你继续学下一段
   ↓ 卡片评估结果回
✅ 5/5 通过 → 入库 + 同步进度表（登记产出卡片）
❌ 任一 REJECT → 隔离到 cards/_pending-quality-eval/ + 通知你
   ↓
[发散支线发生] → 随时登记进度表「支线登记表」（不丢发散产出）
```

> **进度表 = 灯塔的航迹**：learn-orchestrate 是所有主题学习的灯塔，`{topic}-kb/学习进度.md` 是每个主题被照出的航迹。**主动同步是落卡链的有机一环，和卡片入库/学习日志平级**——不是手动维护的孤儿文件。

## 学习进度 SSOT（每个主题一份，主动同步）

> **为什么**：用户 爱发散（特性），发散深了会丢主线。进度表是主线锚点。
> **通用**：不限 harness——学任何主题都建一份 `{topic}-kb/学习进度.md`。

### 文件位置

`learning/{topic}-kb/学习进度.md`（和 `学习日志.md` / `术语速查表.md` 同级）

### 何时建

开新主题首次学习时，没有就建。**优先用脚手架一键生成**（别手动临场拼，会漏文件）：

```bash
bash ~/Desktop/demo/用户-obsidian-wiki/learning/_scaffold/new-learning-kb.sh <topic-slug> "<主题中文名>" "<源材料路径(可选)>"
# 生成 {topic}-kb/ + cards/ + literature/ + 学习进度.md(灯塔,含章节总览/段↔MOC清单防漏表) + README(宪法) + 术语速查表
```

脚手架沿用 harness-engineering-kb 的标准结构（含今天补的 MOC 防漏表）。生成后填「章节总览」(按源材料作者小标题)即可开学。模板结构（脚手架已自动生成）：

```markdown
---
type: progress-ssot
updated: <date>
purpose: {topic} 学习的主线进度 SSOT。开会话先读，防发散丢主线。
---
# {topic} 学习进度 SSOT
## 🎯 当前位置（一句话）
## 主线地图（精读进度表：子段 | 原文 | 内容 | 状态 ✅/⚠️/❌）
## 支线登记（发散产出：支线 | 触发 | 落盘位置 | 状态）
## 📋 欠债队列（按顺序清）
## ⚠️ 待解矛盾
## 关联
```

### 何时主动同步（落卡链的有机一环）

| 时机 | 同步什么 | 阻塞级别 |
|---|---|---|
| planner-eval 通过 | 登记新子段 + 状态 ⚠️ 待学 | 跟随 planner |
| gate-eval 全 PASS | 子段状态 ⚠️→✅ | ✅ 必同步（和学习日志平级）|
| 卡片入库 | 登记产出卡片 | ✅ 必同步（和落卡平级）|
| 发散支线发生 | 登记到「支线登记表」 | 随时（防丢发散产出）|
| 产生新欠债 | 加到「欠债队列」 | 随时 |

→ **原则**：凡是 gate 全过后会主动做的事（写学习日志、落卡），同步进度表**同级主动**，不手动、不等用户喊。

### SessionStart 注入

SessionStart hook 自动找当前学习主题的进度表，注入「当前位置」+「欠债队列」到 context。
（实现：`.claude/hooks/inject-learning-progress.sh`，通用化后按当前学习主题定位进度表。）

## 3 个 sub-agent 触发规则

### 1. learning-planner-eval（段前分段评审）

**触发**：检测到你说以下之一时，立刻**异步**调用：
- "继续主线学习"
- "开 Section N"
- "准备开新段"
- 我自己准备开新 Section 时也主动调

**调用方式**：

```typescript
// 通过 Workflow tool 调用，类型 async
Workflow({
  name: "learning-planner-eval",
  args: JSON.stringify({
    section: "4",
    proposed_split: [
      {id: "4.1", topic: "Sprint Contract 4 槽位", concepts: [...]},
      {id: "4.2", topic: "27 条 contract 实例", concepts: [...]},
      ...
    ],
    // ↓ 参数化：学不同主题指向不同原文/画像/知识库
    source_material_path: "<原文路径，例：learning/harness-engineering-kb/literature/anthropic-prithvi/00-full-article-en.md>",
    user_profile_path: "<用户画像路径，默认 ~/Desktop/demo/用户-obsidian-wiki/USER.md>",
    kb_root: "<知识库根，例：learning/<topic>-kb/cards/>"
  }),
  run_in_background: true
})
```

**等结果**：planner 评审是**同步阻塞**——分段不通过直接开讲会污染下游。但跑得快（~30s）。

**结果处理**：
- `final_verdict: APPROVED` → 开讲
- `final_verdict: REJECTED` → 读 `suggested_revision` 重新拟分段方案再调

### 2. learning-gate-eval（答题质量评分）

**触发**：检测到你"答完一道题"——你输出文字 + 没说"还在想" + 看起来是答案（不是反问）时，**异步**调用。

**调用方式**：

```typescript
// 每题独立调用，多题并行不阻塞
Workflow({
  name: "learning-gate-eval",
  args: JSON.stringify({
    question: "Q1: Sprint Contract 4 槽位中哪个抗 Goodhart 投机？",
    user_answer: "<用户答案原文>",
    expected_points: [
      "Negotiation Trace 槽位",
      "记录是 criteria 怎么来的不是 criteria 本身",
      "事后投机成本飙升"
    ],
    section: "4.1"
  }),
  run_in_background: true  // 关键：异步，不阻塞继续答下一题
})
```

**结果处理**：
- 异步任务完成会触发 `<task-notification>`
- 我**不立刻打断你**——等"适当时间"（你停下来时 / 段落自然结束时）告诉你

**适当时间判断**：
- 你正在打字 / 刚答完题 / 在思考时 → ❌ 不打断
- 你提了一个新问题 / 答完一段告一段落 → ✅ 报告
- 所有 Q 都答完 + 所有评估都回 → ✅ 必须汇总报告

**汇总规则**：
- 全部 `final_verdict: APPROVED` → "4.1 真 gate 通过，准备落卡"
- 任一 `REJECTED` 或 `forensic_blocked: true` → "Qn 有问题：[summary]，要不要补答 / 跳过 / 强过"
- 任一 `NEEDS_REVIEW`（只 1 票 PASS） → "Qn 评估有分歧：[3 judge 各自意见]，你的意思是？"

### 3. learning-card-quality-eval（卡片落库前评审）

**触发**：所有 gate-eval APPROVED 后，准备入库 N 张卡片时，**异步**调用。

**关键**：调用此 workflow 前**卡片不入库** —— 写在 `cards/_pending-quality-eval/` 隔离区。

**调用方式**：

```typescript
Workflow({
  name: "learning-card-quality-eval",
  args: JSON.stringify({
    card_paths: [
      "knowledge/harness-engineering-kb/cards/_pending-quality-eval/Sprint Contract 的 4 个必备槽位.md",
      "knowledge/harness-engineering-kb/cards/_pending-quality-eval/Negotiation Trace 是抗 Goodhart 的钢印.md"
    ],
    kb_root: "knowledge/harness-engineering-kb/cards/"
  }),
  run_in_background: true
})
```

**结果处理**：
- 每张卡 `final_verdict: APPROVED` → `mv` 从 `_pending-quality-eval/` 到正式 `cards/`
- 任一 REJECTED → 留在隔离区 + 通知你"X 卡片没过，blocking_judges: [...], recommended_action: ..."
- 不打断主线，等"适当时间"告诉你

## 分级阻塞规则

| 动作 | 等不等 evaluator | 理由 |
|---|---|---|
| 继续对话 / 答下一题 | ❌ 不等 | 0 回滚成本 |
| 开讲新 Section | ⚠️ 等 planner-eval | 分错段下游全错 |
| 卡片入库 | ✅ 必等 card-quality-eval | 撤回成本高 |
| 学习日志写入 | ✅ 必等 gate-eval 全过 | "我学过了" 事实声明 |
| **同步学习进度表** | ✅ 跟随上面动作主动同步 | 进度表是主线 SSOT，不同步=丢主线 |

## ⑤ 主题收官（一个完整主题/一本书/一个系列学完时，必做）

> **触发**：一个完整学习主题（如 Prithvi 全 7 章 / 一本书 / 一个系列）**全部章节学完 + 所有段 MOC 建成**时，**必做收官**。
> **为什么是独立一环（用户 2026-06-10 点出缺口 + 06-11 厘清结构）**：现有流程有"子段落卡 + 段建 MOC"，但 MOC 是**段级**的——缺一个**主题级的收官**。

**收官 = 两件正交的事，缺一不可：**

### (1) 巩固总结（目的：加深理解，把整个主题串成一条线）

把全主题串成一条线，既回顾又加深。这是收官的**本体目的，与求职无关**——有些知识学习根本不为面试。

**形式可选（不是必选面试式）**：
- **面试官追问式**：黄金 30 秒电梯版 + N 主干追问 + 分支/陷阱题 + 实战杀手锏 + 全主题脉络表。**当且仅当该主题与求职相关时选它**，落进 `interview-kb/topics/`，顺便产出求职弹药。
- **费曼讲解式**：假装给小白讲一遍，卡壳处即未吃透处。
- **一页纸脉络图**：每章一句话 + 标志性卡片，30 秒能画出来。
- ……按主题性质和学习目的选，**面试式只是其中一种**。

**铁律**：必须基于学习者**真实落的卡片**组织，不凭印象编。落盘位置随目的定（求职→interview-kb；纯知识→对应 kb 的总结文件），**不强制面试 KB**。

### (2) 回灌方法论（目的：把这个主题学到的东西反哺给方法论本身）

学完一个主题，问：**这次学习产生的新认知，要不要补进方法论？**——分两个回灌去向：

| 回灌去向 | 问什么 | 落盘 |
|---|---|---|
| **学习方法论**（本 skill / gate 纪律等） | 学的**过程**暴露了什么流程缺陷/新元教训？ | 改本 skill / 对应 feedback memory |
| **harness / 其他通用方法论** | 学的**内容**升级/修正/验证了哪条通用原理？ | 改 `harness-design/README.md` 等 |

**判据（套元规则核心五）**：每个候选问"它现在还在阻止真实问题吗？是新增/修正现有原理，还是只是已被覆盖的重复？"——是真问题才回灌，已覆盖的不重复进。

> **这一半曾经缺失**：旧版 ⑤ 只有"巩固"且绑死面试式，没有"回灌"。Prithvi 收官（2026-06-11）补全：回灌产出"⑤ 拆巩固+回灌"（学习方法论）+ "命令式执行短板"（harness 核心四）。**Hermes 2.0 学完同样要走这一轮回灌。**


## 卡片 frontmatter audit trail

入库的卡片 frontmatter 必须加：

```yaml
gate_status: approved
gate_evaluator_run_id: wf_xxx
card_quality_evaluator_run_id: wf_yyy
gate_passed_at: "2026-06-03"
```

→ 未来 audit 能一眼看出"哪些卡是真过 evaluator 的、哪些是抢跑的"。

## 适当时间的具体判断算法

把异步结果挂在 mental queue 里。**每次我准备说话前**先扫 queue：

```
if (queue 有结果 && 当前是"答题切换 / 段落结束 / 你提新问题"边界):
  先报结果 → 再答主线
elif (queue 有结果 && 你正在主动表达 / 思考):
  挂着不动
elif (所有 Q 都答完 && 所有 gate 都回):
  必须汇总（不能再拖）
elif (你显式问 "Q1 结果呢"):
  立刻报
```

## 与其他 skill / memory 的关系

- 不替代 [[feedback_learning_gate_discipline]]——本 skill 是它的**工程化实现**
- 不替代 [[feedback_evaluator_thinking]]——本 skill 是输入侧 evaluator 的**派出去版本**
- 不替代 [[feedback_self_test_after_action]]——self-test 还是要做，但本 skill 把 gate 类自测**升级为独立进程**

## 已知边界

- ❌ 无法处理"用户答题时反问"——区分答题 vs 提问需要 NLU 判断，目前靠简单启发式
- ❌ 无法处理"用户中途修改答案"——按最新版本评
- ❌ 跨 section 串联（[[feedback_synthesize_after_multi_qa]]）不在本 skill 范围
- ⚠️ Workflow 平均跑 ~30-90s，sub-agent fan-out 同时跑 3-5 个

## 失败回退

如果 workflow 调用失败（网络 / 模型限流 / yaml 错误）：
1. **不要静默落卡**——降级到 [[feedback_learning_gate_discipline]] 严格人审
2. 告诉用户"evaluator workflow 不可用，回退到你手动判 gate"
3. 同时把失败原因记到本会话日志

## 关联

- 上游规则：[[feedback_learning_gate_discipline]] / [[feedback_evaluator_thinking]] / [[feedback_self_test_after_action]]
- 思想根：[[三角架构 Planner-Generator-Evaluator]] / [[GAN 只用在自评不可靠且后果严重的节点]] / [[AI 评 AI 不可靠所以必须独立 evaluator]]
- 工具：3 个 workflow（`.Agent 编排平台/workflows/learning-{planner,gate,card-quality}-eval.yaml`）
