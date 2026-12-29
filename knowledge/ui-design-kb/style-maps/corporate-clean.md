# 企业稳重 风格

## 适用场景
基础设施、金融科技、B2B 企业级产品——需要传达信任、稳健和专业权威的场景，面向技术决策者和合规环境。

## 核心视觉特征
- 雾白或纯白画布，偶尔使用深色区段（深靛蓝/近黑）做极性翻转
- 单一品牌主色（蓝/墨黑）承载所有 CTA 和交互强调，色彩极其克制度
- 字体使用品牌定制无衬线或 Plex/Geist 系列，标题字重偏轻（300-400）或标准（500-600），不走极端
- 圆角极小或无圆角（0-8px），方形/微圆角按钮和卡片——传达工程精确感
- 极少装饰元素——无渐变、无插画、无色彩区块，依靠字号对比和留白建立层次

## Token 参考

### IBM（基准）

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface-1 | #f4f4f4 | 次级背景 |
| surface-2 | #e0e0e0 | 更深分隔 |
| primary | #0f62fe | IBM 蓝（CTA） |
| ink | #161616 | 主文字（深炭黑） |
| ink-muted | #525252 | 次要文字 |
| ink-subtle | #8c8c8c | 辅助文字 |
| hairline | #e0e0e0 | 分割线 |
| semantic-success | #24a148 | 成功绿 |
| semantic-error | #da1e28 | 错误红 |
| display-xl | 76px / 300 / -0.5px | 主标题（极轻字重） |
| body | 16px / 400 / +0.16px | 正文 |
| button | 14px / 400 | 按钮（常规字重！） |
| rounded.none | 0px | 按钮/卡片（零圆角！） |
| rounded.sm | 4px | 最小圆角 |

### Coinbase

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface-soft | #f7f7f7 | 次级背景 |
| surface-dark | #0a0b0d | 深色编辑区 |
| primary | #0052ff | Coinbase 蓝（CTA） |
| ink | #0a0b0d | 主文字 |
| body | #5b616e | 次要文字 |
| hairline | #dee1e6 | 分割线 |
| semantic-up | #05b169 | 涨/成功绿 |
| semantic-down | #cf202f | 跌/错误红 |
| accent-yellow | #f4b000 | 强调黄 |
| display-mega | 80px / 400 / -2px | 主标题（轻字重） |
| body-md | 16px / 400 / 1.5 | 正文 |
| button | 16px / 600 | 按钮（中重字重） |
| rounded.pill | 100px | CTA 药丸 |
| rounded.md | 12px | 卡片 |

### HashiCorp

| Token | 值 | 用用途 |
|---|---|---|
| canvas | #000000 | 页面底色（纯黑！） |
| surface-1 | #15181e | 卡片第一层 |
| surface-2 | #1f232b | 卡片第二层 |
| primary | #000000 → white CTA | 主按钮反色 |
| ink | #ffffff | 主文字（白） |
| ink-muted | #b2b6bd | 次要文字 |
| hairline | #3b3d45 | 卡片描边 |
| product-terraform | #7b42bc | 产品紫 |
| product-vault | #ffcf25 | 产品黄 |
| product-consul | #e62b1e | 产品红 |
| display-xl | 80px / 700 / -2.5px | 主标题 |
| body | 16px / 500 / 1.5 | 正文 |
| button | 14px / 600 | 按钮 |
| rounded.md | 8px | 按钮/卡片 |

### 企业级 AI 服务平台项目 [内部]

| Token | 值 | 用途 |
|---|---|---|
| canvas | #F8FAFC | 页面底色（slate-50 冷调雾白） |
| surface-1 | #FFFFFF | 实心白卡片 |
| glass-bg | rgba(255,255,255,0.7) | 毛玻璃卡片底色 |
| primary | #2563EB | 品牌蓝（Tailwind blue-600） |
| primary-focus | #1677FF | Ant Design 默认蓝 |
| cta-gradient | #1677FF → #00B96B | CTA 渐变（蓝→绿） |
| ink | #1E293B | 主文字（slate-800） |
| ink-muted | #64748B | 次要文字（slate-500） |
| hairline | #D9D9D9 | 分割线 |
| grey-box-border | #E2E8F0 | 内容区边框（slate-200） |
| semantic-success | #00B96B | 成功绿 |
| semantic-error | #FF4D4F | 错误红 |
| heading | 14-20px / 600-700 | 标题（中等字重） |
| body | 14px / 400 / 1.5 | 正文 |
| button | 14px / 600 | 按钮 |
| rounded.xl | 12px | 毛玻璃卡片 |
| rounded.md | 6px | 按钮/输入框 |

## 聚类内差异

| 维度 | IBM | Coinbase | HashiCorp | 企业级 AI 服务平台项目 [内部] |
|---|---|---|---|---|
| 色彩模式 | 纯亮色 | 亮色 + 暗色编辑区 | 全暗色 | 亮色 + 毛玻璃浮层 |
| 底色 | #ffffff | #ffffff | #000000 | #F8FAFC (冷调雾白) |
| 主 CTA 色蓝 | #0f62fe | #0052ff | 白色 on 黑 | #2563EB (双蓝体系 + 渐变CTA) |
| 特色 | 零圆角 + 极轻字重 300 | 药丸 CTA + 轻字重 400 | 多产品彩色标识体系 | 毛玻璃卡片 + 蓝→绿渐变CTA + 步骤角标 |
| 圆角策略 | 0-4px（方形美学） | 12px 卡片 + 100px CTA | 8-12px 中等圆角 | 6-12px（按钮6px + 卡片12px） |
| 产品色系 | 单蓝 | 单蓝 + 语义色 | 多产品色彩（紫/黄/红/青） | 双蓝 + 橙色CTA + 绿色语义 |
| 装饰 | 无 | 深色产品截图区 | 产品色渐变卡片 | backdrop-filter 毛玻璃 + violet-tinted 阴影 |

IBM 的零圆角 + 极轻字重是最极端的企业美学，Coinbase 在企业框架中引入了药丸 CTA 的柔和感，HashiCorp 以全暗底 + 多产品色彩体系在稳重中注入了技术个性，企业级 AI 服务平台项目 以毛玻璃浮层 + 冷调雾白底色在企业稳重中引入了 AI 工具的现代感。

## Do's & Don'ts

- ✅ 使用单一品牌蓝色或墨黑作为主色调，保持视觉克制度
- ✅ 标题字重偏轻（300-400）传达编辑级沉稳，或中等（500-600）传达工程精确
- ✅ 亮色产品使用极小圆角或零圆角的按钮/卡片
- ✅ 深色区段用于编辑仪表盘或定价对比——极性翻转让页面有节奏
- ✅ 产品标识色彩（如 HashiCorp 多产品体系）仅在图标/品牌标识处使用
- ✅ 毛玻璃效果（如 企业级 AI 服务平台项目）可以为企业亮色底增添层次，但需克制使用——仅限卡片容器，避免滥用

- ❌ 不要在同一页面使用超过两种以上的彩色色调
- ❌ 不要使用装饰性渐变、插画或色彩区块作为背景装饰
- ❌ 不要在亮色企业场景中使用大圆角（>12px）——方形传达权威
- ❌ 不要使用手绘/卡通风格插画——用几何图标或产品截图替代
- ❌ 不要在正文使用极端字重（< 300 或 > 700）

## 包含的公司
