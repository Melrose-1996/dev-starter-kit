# 活力 SaaS 风格

## 适用场景
协作工具、创意平台、开发者增长工具——需要传达活力、趣味和功能多样性的产品，目标用户偏年轻且重视品牌个性。

## 核心视觉特征
- 彩色色块/渐变英雄区是视觉签名——每个功能区用不同的饱和色彩面板区分
- 主色调高饱和且自信（黄橙/紫黑/蓝紫/石榴紫），CTA 药丸形或大圆角
- 字体多使用品牌定制无衬线或活泼的人文字体，标题字重偏重（600-800）
- 插画/图标/吉祥物是重要装饰元素，增加趣味和记忆点
- 圆角跨度大：按钮 4-6px（PostHog）到药丸形（Slack/Figma），卡片 12-24px

## Token 参考

### PostHog（基准）

| Token | 值 | 用途 |
|---|---|---|
| canvas | #eeefe9 | 暖奶油底色（非纯白！） |
| surface-soft | #e5e7e0 | 次级背景 |
| surface-card | #ffffff | 卡片白底 |
| surface-dark | #23251d | 暗色区域底色 |
| primary | #f7a501 | 黄橙色（CTA） |
| ink | #23251d | 主文字（深橄榄） |
| body | #4d4f46 | 正文（橄榄灰） |
| hairline | #bfc1b7 | 分割线（暖灰） |
| accent-blue | #2c84e0 | 辅助蓝 |
| accent-red | #cd4239 | 错误红 |
| accent-green | #2c8c66 | 成功绿 |
| display-xl | 36px / 700 | 主标题 |
| heading-md | 20px / 700 / uppercase | 区块标题 |
| body-md | 16px / 400 / 1.5 | 正文 |
| button-md | 14px / 700 | 按钮（粗体） |
| rounded.md | 6px | 按钮 |
| rounded.lg | 8px | 卡片 |
| rounded.full | 9999px | 标签/药丸 |

### Figma

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface-soft | #f7f7f5 | 柔白分区 |
| primary | #000000 | 纯黑（CTA/文字） |
| block-lime | #dceeb1 | 柠檬绿区块 |
| block-lilac | #c5b0f4 | 紫丁香区块 |
| block-cream | #f4ecd6 | 奶油色区块 |
| block-pink | #efd4d4 | 粉色区块 |
| block-mint | #c8e6cd | 薄荷区块 |
| ink | #000000 | 主文字 |
| hairline | #e6e6e6 | 分割线 |
| accent-magenta | #ff3d8b | 强调紫红 |
| display-xl | 86px / 340 / -1.72px | 主标题（极细！） |
| body | 18px / 320 / -0.26px | 正文（极细！） |
| button | 20px / 480 / -0.10px | 按钮 |
| rounded.pill | 50px | CTA 药丸 |
| rounded.lg | 24px | 大圆角卡 |

### Slack

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| canvas-cream | #f4ede4 | 暖奶油分区 |
| canvas-lavender | #f9f0ff | 薰衣草分区 |
| primary | #4a154b | 石榴紫（CTA/品牌） |
| ink | #1d1d1d | 主文字 |
| link-blue | #1264a3 | 链接蓝 |
| hairline | #e6e6e6 | 分割线 |
| display-xxl | 64px / 700 / -0.768px | 主标题 |
| body-md | 16px / 400 / 1.55 | 正文 |
| button-md | 16px / 700 / +0.2px | 按钮（全大写） |
| rounded.md | 8px | 功能区 |
| rounded.xl | 16px | 卡片 |
| rounded.pill | 90px | CTA 药丸 |

## 聚类内差异

| 维度 | PostHog | Figma | Slack |
|---|---|---|---|
| 底色温度 | 暖奶油 #eeefe9（非纯白） | 纯白 + 彩色区块 | 纯白 + 暖/紫分区 |
| 主 CTA 色 | 黄橙 #f7a501 | 纯黑 #000000 | 石榴紫 #4a154b |
| 彩色使用 | 多色辅助色（蓝/红/绿/紫） | 6色柔和区块 + 紫红强调 | 奶油/薰衣草分区 + 紫主色 |
| 字重特征 | 700 标题 + 700 按钮 | 340 正文（极细传统！） | 700 标题 + 700 按钮 |
| 圆角策略 | 小圆角（4-8px） | 大圆角（24px 卡 + 50px 药丸） | 中大圆角（8-16px + 90px 药丸） |
| 吉祥物/插画 | 手绘刺猬插画 | 无插画（色块为主） | 产品截图 + 渐变复合 |

PostHog 的暖奶油底 + 小圆角 + 手绘插画是最"不 SaaS"的成员；Figma 以极细字重 + 纯黑 CTA + 巨大彩块区隔是设计工具中的独特风格；Slack 的石榴紫 + 多色分区 + 药丸 CTA 是最典型的活力 SaaS 代表。

## Do's & Don'ts

- ✅ 用彩色区块/分区色区分功能区域（至少 3 种色调轮换）
- ✅ CTA 使用高饱和主色或纯黑，确保视觉冲击力
- ✅ 标题字重 600-800，与正文形成强对比
- ✅ 在适当位置加入插画/吉祥物/图标增加品牌记忆点
- ✅ 卡片圆角至少 12px，可延伸至 24px 营造柔和感

- ❌ 不要使用纯白底色从头到尾——加入暖色分区或柔和色块
- ❌ 不要在彩色区块上放置过多的深色文字——保持可读性
- ❌ 不要混用极细字重（300）和极粗字重（800）在同一产品中除非有明确品牌策略（Figma 的 340 是定制字体特性）
- ❌ 不要在非 CTA 元素上使用主色调——保持色彩层级
- ❌ 不要忽略圆角系统的一致性——按钮、卡片、标签的圆角应遵循同一比例

## 包含的公司
PostHog, Zapier, Figma, Miro, Cohere, ElevenLabs, Webflow, Clay, Slack, Runway, Expo, Replicate, Pinterest, Wired