# 温暖编辑 风格

## 适用场景
知识管理、文档平台、金融科技、SaaS 内容型产品——需要兼顾可读性、温暖感和信任感的 B2C/B2B 场景。

## 核心视觉特征
- 白色/暖白画布 + 柔和分区色调（米色、薰衣草、奶油色），整体氛围温润友好
- 品牌主色饱和度适中（紫/靛蓝），CTA 圆角偏矩形（8px）或药丸形，不用极端圆角
- 字体家族统一（Inter/自研无衬线），标题负字间距，正文行高宽松（1.5+）
- 大量柔和色彩卡片（粉红/薄荷/薰衣草/蜜桃/天空蓝），呼应产品功能多样性
- 插画/贴纸/草图装饰点缀，营造亲和力而非冰冷的工程感

## Token 参考

### Notion（基准）

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface | #f6f5f4 | 次级背景/搜索栏 |
| surface-soft | #fafaf9 | 安静分区 |
| primary | #5645d4 | 品牌紫（CTA） |
| brand-navy | #0a1530 | 深蓝 hero 区 |
| ink | #1a1a1a | 主文字 |
| charcoal | #37352f | 强调文字（暖色调） |
| slate / text-secondary | #5d5b54 | 次要文字 |
| hairline | #e5e3df | 分割线 |
| semantic-success | #1aae39 | 成功 |
| semantic-error | #e03131 | 错误 |
| hero-display | 80px / 600 / -2px | 主标题 |
| body-md | 16px / 400 / 1.55 | 正文 |
| button-md | 14px / 500 | 按钮 |
| rounded.md | 8px | 按钮/输入框 |
| rounded.lg | 12px | 卡片 |

### Stripe

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| canvas-soft | #f6f9fc | 冷调柔白背景 |
| canvas-cream | #f5e9d4 | 暖色分区带 |
| primary | #533afd | 品牌靛蓝（CTA） |
| brand-dark-900 | #1c1e54 | 深靛蓝（精选卡/仪表盘） |
| ink | #0d253d | 主文字（深海军蓝非纯黑） |
| ink-muted | #64748d | 次要文字 |
| hairline | #e3e8ee | 分割线 |
| ruby | #ea2261 | 渐变强调 |
| display-xxl | 56px / 300 / -1.4px | 主标题（极细字重！） |
| body-md | 15px / 300 / 1.4 | 正文 |
| body-tabular | 14px / 300 / tnum | 数字/金额 |
| rounded.md | 8px | 功能卡 |
| rounded.pill | 9999px | CTA 按钮 |

### Mintlify

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface | #f7f7f7 | 次级背景 |
| surface-code | #1c1c1e | 代码块底色 |
| primary | #0a0a0a | 墨黑（主 CTA） |
| brand-green | #00d4a4 | 品牌绿（次级 CTA/活跃态） |
| ink | #0a0a0a | 主文字 |
| steel | #5a5a5c | 次要文字 |
| hairline | #e5e5e5 | 分割线 |
| brand-green-soft | #7cebcb | 绿色柔衬 |
| display-xl | 72px / 600 / -1.5px | 主标题（Inter） |
| body-md | 16px / 400 / 1.5 | 正文 |
| button-md | 14px / 500 | 按钮 |
| rounded.full | 9999px | 主 CTA 药丸 |
| rounded.lg | 12px | 卡片 |

## 聚类内差异

| 维度 | Notion | Stripe | Mintlify |
|---|---|---|---|
| 色彩温度 | 暖色倾向（暖灰、多色柔和卡片） | 冷色倾向（冷蓝白 + 奶油色分区） | 中性偏冷（灰白 + 翠绿点缀） |
| 主色调 | 紫 #5645d4 | 靛蓝 #533afd | 墨黑 #0a0a0a（绿为辅） |
| 字重策略 | 标题 600，正文 400（常规） | 标题 300（极细！），正文 300 | 标题 600，正文 400（常规） |
| CTA 形状 | 8px 矩形 | 药丸形 | 药丸形 |
| 特色元素 | 多色柔和卡片 + 工作区截图 | gradient mesh + 仪表盘模拟 | 天空渐变 hero + 代码面板 |
| 暗色使用 | 深 hero 带仅用于首屏 | 深靛蓝用于精选定价卡 | 代码块暗色 |

Stripe 的字体极细（weight 300）是这组最显著的特征，Notion 的柔和多色卡片和矩形按钮最具亲和力，Mintlify 在编辑风格中加入了更多开发者工具的冷静感。

## Do's & Don'ts

- ✅ 用柔和分区色调（米/薰衣草/奶油色）区别于纯白背景，营造温暖节奏
- ✅ 正文行高保持 1.5-1.55，确保长文可读性
- ✅ 品牌主色仅用于 CTA 和关键强调，不在大面积背景上铺满
- ✅ 使用产品截图/仪表盘模拟来展示功能，而非抽象插画
- ✅ 卡片圆角 12px 统一，按钮圆角 8px（矩形）或药丸（根据品牌调性选择其一）

- ❌ 不要在同一页面引入超过两种以上的彩色主色调
- ❌ 不要使用纯黑 #000000 作为正文色——用深灰/深蓝替代以保持温暖感
- ❌ 不要在标题使用超过 600 的字重（Stripe 的 300 是品牌特色，不是通用规则）
- ❌ 不要混合矩形按钮和药丸按钮在同一产品中
- ❌ 不要忽略渐变/装饰元素的比例控制——它们是点缀而非主体

## 包含的公司
Notion, Stripe, Mintlify, Intercom, Airbnb, Cal, Lovable, Wise, Shopify, Claude, Airtable, Mistral AI, Starbucks, The Verge