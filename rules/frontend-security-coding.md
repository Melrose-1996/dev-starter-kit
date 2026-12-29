---
trigger: model_decision
description: 当编写前端 JS/TS 代码涉及 JSON.parse/stringify、金额处理、相等判断、深层嵌套属性访问、或开发前端 / H5 项目时激活。
---

> 来源同步自 `rules/frontend-security-coding.md`

# 前端安全编码规范（通用脱敏版）

> **来源**：🟦 安全编码规范 👨‍💻（通用提炼版）
> **适用范围**：企业级前端 / H5 项目。本文件提炼**强制级**规则 + 与日常开发高频相关的条目，供后续前端开发读取复用。
> **何时读**：写前端代码涉及 `JSON.parse`/`JSON.stringify`、金额处理、相等判断、深层属性访问、URL/日期/工具函数时。

## 规范级别

- **强制**：必须遵守，违反会引起严重后果（白屏、资损、数据溢出）。
- **推荐**：尽量遵守，有助于稳定性和协作效率。

---

## JS 强制规范（高频）

### 1. 危险内置函数必须 catch（强制）

`JSON.parse` / `decodeURIComponent`（高风险）、`JSON.stringify`（中低风险）对非法入参会抛错，轻则功能不可用，重则**白屏**。

| 函数 | 风险 | 抛错场景 |
|---|---|---|
| `JSON.parse` | 高 | 接收不能反序列化的字符串（如 `'{sum:123},'`）→ SyntaxError |
| `decodeURIComponent` | 高 | `%` 后不跟两位十六进制 / 非法 UTF-8 → URIError |
| `JSON.stringify` | 中低 | 循环引用 / BigInt 属性 → TypeError |

**标准做法**：封装 `jsonParseSafely`，业务代码禁止裸用 `JSON.parse`：

```typescript
export function jsonParseSafely<T>(str: string, defaultValue: any = {}): T {
  try {
    return JSON.parse(str);
  } catch (error) {
    console.warn('JSON.parse', str, 'failed', error);
    return defaultValue;
  }
}
// 业务中：const data = jsonParseSafely(raw || '[]');
```

`JSON.stringify` 用户输入或不可控对象时也要 `try/catch` 包裹（防循环引用/BigInt）。

### 2. 禁止前端金额处理（强制）

- 前端 JS 有计算精度问题，**所有数值计算交服务端**，前端只透传不计算。
- **金额字段前端保存 + 请求传参必须用 `string` 类型，禁止 `number`**（避免数值溢出 + 大数科学计数法显示）。
- 存量业务如有金额展示/换算，统一复用团队权威 Money/BigDecimal 类库，严禁裸浮点运算。

> ⚠️ **支付场景直接相关**：支付金额字段、订单金额等，回传/展示一律 string，不在前端算。

### 3. 禁止两等号判断（强制）

`==`/`!=` 因隐式类型转换导致 bug（`'' == 0` 为 true）。一律用 `===`/`!==`。
- 例外约定俗成：`val == null` 可同时判 null+undefined，但不推荐（CR 负担）。标准写法 `val === null || val === undefined`。

### 4. 禁止直接访问嵌套属性（强制）

深层属性访问易空指针致白屏。
- 优先用可选链 `props?.a?.b`，但**勿滥用**（别在该做错误处理的地方用它绕过）。
- 无类型定义时用 `lodash.get`，禁止自行封装。

### 5. 禁止自行实现基础 utils（强制，移动端）

工具库优先复用成熟开源库：URL 解析 `query-string`、类名 `classnames`、`lodash`、日期 `dayjs`、环境判别 `which-env`/`where-am-i`、Emoji `emoji`、字符分割 `grapheme`。禁止自己写日期/URL 解析等。

### 6. 禁止随意用不常见 ES6 特性（强制）

- 按项目目标浏览器配置 polyfill/browserslist，避免盲目使用尚未稳定的 ESNext 语法。
- 兼容清单以项目自身的 browserslist / ESLint 配置为准。

---

## 落地到本项目（企业级 AI 对话客户端项目）

- **`JSON.parse(arguments)` 解析卡片 action 参数 / 后端串**：必须走 `jsonParseSafely`，不裸用。
- **支付/核身回传 `result` 字段**：`JSON.stringify(res)` 需防循环引用（外部 SDK 回调对象一般安全，但保持 try/catch 习惯）。
- **金额（支付金额字段）**：string 透传，不在前端算。

## 说明

本文由通用前端安全编码规范提炼脱敏而成，落地时请结合当前团队 ESLint/TS 规则。

