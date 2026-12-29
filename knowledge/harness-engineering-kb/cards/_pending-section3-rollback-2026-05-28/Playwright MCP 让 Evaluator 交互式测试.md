---
up:
related:
date: 2026-05-28
source: 🟦 Anthropic Prithvi 文章
type: permanent
---

Playwright MCP = 让 Evaluator **像真实用户一样操作应用**，而不是只看静态输出。

## 传统 Evaluator 的局限

看代码/截图 → 主观判断 → 给高分

问题：
- 静态分析看不出运行时 bug
- 截图看不出交互是否可用
- AI 倾向于「看起来还行」就通过

## Playwright MCP 带来的改变

Evaluator 获得的能力：
- **启动浏览器**访问运行中的应用
- **点击、输入、导航**模拟用户操作
- **检查 DOM、API 响应、数据库状态**
- **截图**记录问题现场

Prithvi 的描述：
> 「The evaluator would navigate the page on its own, screenshotting and carefully studying the implementation before producing its assessment.」

## 实际效果

在 Prithvi 的全栈实验中，Evaluator 用 Playwright 发现的典型问题：

| 问题类型 | 发现方式 | 示例 |
|---|---|---|
| **前端交互 bug** | 实际点击测试 | Rectangle fill tool 只在起点放 tile，没有 fill 区域 |
| **API 路由错误** | 调用端点测试 | `PUT /frames/reorder` 被路由错误吞掉 |
| **状态同步问题** | 检查数据库 | 删除 entity 时 selection 状态不一致 |
| **功能缺失** | 遍历所有功能点 | 27 条标准逐条验证 |

**关键洞察**：很多 bug 是「看起来能用，实际不能用」——静态分析无法发现。

## 判据：什么时候需要 Playwright MCP？

| 场景 | 推荐 |
|---|---|
| **纯生成任务**（写文档、生成图片） | 不需要 |
| **有可运行产出的任务**（前端、后端、CLI） | **强烈建议** |
| **需要验证交互流程** | **必须** |

## 和 Agent 编排平台 的关系

Agent 编排平台 的 `Agent 编排平台-adversarial-dev` workflow 实现了类似思路：
- 独立 Evaluator 节点
- 可配置 `allowed_tools` 限制工具
- 但目前**没有内置 Playwright**——这是可以增强的方向

这属于 **evaluator 基础设施**层面的能力，和 [[Harness 五组件框架]] 的「反馈层」直接相关。

# References
- [[Harness 五组件框架]] —— 反馈层的工程化实现
- [[GAN 架构分离生成器和评估器]] —— 互补：Playwright 是 Evaluator 的工具