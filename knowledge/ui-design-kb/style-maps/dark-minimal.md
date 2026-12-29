# 暗黑极简 风格

## 适用场景
开发者工具、SaaS 后台、终端/CLI 产品、技术型创业公司官网——需要传达精密、专业和高信噪比的场景。

## 核心视觉特征
- 近黑画布 + 多级灰色表面阶梯（canvas → surface-1/2/3/4），依靠表面亮度差异而非阴影建立层次
- 单色主色调极其克制：只在 CTA、品牌标识、焦点环出现，从不作为大面积填充
- 自定义几何无衬线字体 + 负字间距大标题，标题紧凑有力
- 产品截图 / 代码面板是页面主角，装饰性元素极少甚至为零
- 圆角克制（8-12px 为主），无渐变、无阴影、无装饰纹理

## Token 参考

### Linear（基准）

| Token | 值 | 用途 |
|---|---|---|
| canvas | #010102 | 页面底色（最深的黑） |
| surface-1 | #0f1011 | 卡片/面板第一层 |
| surface-2 | #141516 | 悬浮态/精选层 |
| surface-3 | #18191a | 子导航/下拉 |
| primary | #5e6ad2 | 品牌薰衣草蓝（CTA/焦点环） |
| ink / text-primary | #f7f8f8 | 标题/主文字 |
| ink-muted / text-secondary | #d0d6e0 | 次要文字 |
| hairline / border | #23252a | 卡片描边 |
| semantic-success | #27a644 | 状态指示 |
| display-xl | 80px / 600 / -3px | 主标题 |
| body | 16px / 400 / -0.05px | 正文 |
| caption | 12px / 400 | 辅助文字 |
| rounded.md | 8px | 按钮/输入框 |
| rounded.lg | 12px | 卡片 |

### Vercel

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色（亮色模式） |
| surface-1 (canvas-soft) | #fafafa | 页面主体背景 |
| surface-2 (canvas-soft-2) | #f5f5f5 | 内嵌区域 |
| primary | #171717 | 墨黑（CTA/文字） |
| ink / text-primary | #171717 | 标题/主文字 |
| ink-muted / body | #4d4d4d | 次要文字 |
| hairline | #ebebeb | 分割线 |
| link | #0070f3 | 链接蓝 |
| display-xl | 48px / 600 / -2.4px | 主标题 |
| body-md | 16px / 400 | 正文 |
| caption | 12px / 400 | 辅助文字 |
| rounded.md | 8px | 功能卡片 |
| rounded.pill | 100px | 营销 CTA |

### Sentry

| Token | 值 | 用途 |
|---|---|---|
| canvas (dark) | #1f1633 | 深紫午夜画布 |
| surface-night | #150f23 | 精选卡/代码块 |
| canvas (light) | #ffffff | 定价/事务页 |
| primary | #150f23 | 深紫（暗面 CTA） |
| accent-lime | #c2ef4e | 关键词高亮芯片（仅此一用） |
| ink / on-dark | #ffffff | 暗面文字 |
| ink-deep | #1f1633 | 亮面文字 |
| on-dark-muted | rgba(255,255,255,0.72) | 暗面次要文字 |
| hairline-violet | #362d59 | 暗面描边 |
| display-hero | 88px / 700 | 英雄区标题 |
| body-md | 16px / 500 | 正文 |
| button-cap | 14px / 700 / +0.2px | 按钮（全大写） |
| rounded.md | 8px | 按钮 |
| rounded.xl | 12px | 定价卡 |
| rounded.xxl | 18px | 大图容器 |

## 聚类内差异

| 维度 | Linear | Vercel | Sentry |
|---|---|---|---|
| 色彩模式 | 全暗色 | 亮色底 + 暗色段 | 双极（暗营销 + 亮定价） |
| 主色调 | 薰衣草蓝 #5e6ad2 | 墨黑 #171717（无彩） | 深紫 #150f23 + 电光青柠 #c2ef4e |
| 字重范围 | 400-600，临界 600 | 400-600，同样克制 | 400-700，Hero 用 700 |
| 装饰性元素 | 无（纯截图） | Mesh 渐变大图 | 插画贴纸 + 星空纹理 |
| 圆角趋势 | 8-12px 为主 | CTA 药丸 100px，卡片 8px | 8px 按钮，18px 大容器 |
| 表面层级 | 4 级暗色阶梯（canvas→4） | 3 级亮色阶梯 | 2 级暗色 + 1 级亮色 |

Vercel 是这组中唯一的亮色系成员，但它以极简黑白 + 几何无衬线 + 克制装饰的理念与暗色组高度一致；Sentry 引入双极画布和插画贴纸，是这组中最"有个性"的成员。

## Do's & Don'ts

- ✅ 用多级表面阶梯建立层次，替代阴影
- ✅ 保持主色调极克制——仅用于 CTA、品牌标、焦点环
- ✅ 使用负字间距大标题营造技术精密感
- ✅ 以产品截图/代码面板为页面核心内容
- ✅ 圆角保持 8-12px 中等范围（暗色）/ 药丸 CTA（亮色 +Vercel）

- ❌ 不要在同一页面使用两种以上彩色主色调
- ❌ 不要在大面积背景上使用品牌主色
- ❌ 不要添加装饰性渐变或光斑特效（Vercel 的 mesh 仅限 hero 级别）
- ❌ 不要使用圆角过大（>16px）的卡片在暗色界面
- ❌ 不要在暗色画布上使用重阴影——用表面阶梯替代

## 包含的公司
Linear, Vercel, Cursor, Warp, OpenCode AI, VoltAgent, xAI, Ollama, Sentry, Framer, Spotify, Superhuman, Resend, Supabase, Minimax