# 电影品牌 风格

## 适用场景
奢侈品牌、汽车、运动品牌、消费电子旗舰产品——需要以摄影/影像为核心表达工具、将产品提升到博物馆级别展示的场景。

## 核心视觉特征
- 全视口英雄区（100vh）由电影级摄影主导，UI 退居为极简覆层
- 色彩极简主义：通常只有一种品牌色（蓝/橙/黑），其余全部是黑白灰
- 字体采用品牌定制几何无衬线，标题大而醒目但不浮夸，字重 300-600
- 圆角极小（0-5px）或药丸形（CTA），几乎没有中间态——方形精确感或完全圆润
- 阴影和装饰几乎为零——深度完全由摄影本身的透视和光影承担

## Token 参考

### Apple（基准）

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色（亮区段） |
| canvas-parchment | #f5f5f7 | 柔白分区 |
| surface-tile-1 | #272729 | 深色瓷砖区段 |
| surface-black | #000000 | 深黑区段 |
| primary (Action Blue) | #0066cc | 交互蓝（CTA/链接） |
| primary-on-dark | #2997ff | 深色区段交互蓝 |
| ink | #1d1d1f | 主文字 |
| ink-muted-48 | #7a7a7a | 辅助文字 |
| hairline | #e0e0e0 | 分割线 |
| hero-display | 56px / 600 / -0.28px | 主标题 |
| lead | 28px / 400 / +0.196px | 引导文字 |
| body | 17px / 400 / -0.374px | 正文 |
| button-large | 18px / 300 | 大按钮（轻字重） |
| rounded.sm | 8px | 功能区域 |
| rounded.md | 11px | 中等容器 |
| rounded.lg | 18px | 产品展示容器 |
| rounded.pill | 9999px | CTA 药丸 |

### Tesla

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| surface-dark (Carbon Dark) | #171a20 | 深色文字/区段 |
| soft-alt | #f4f4f4 | 轻灰分区 |
| primary (Electric Blue) | #3e6ae1 | 电蓝 CTA（唯一彩色） |
| ink | #171a20 | 主标题 |
| body | #393c41 | 正文 |
| muted (Pewter) | #5c5e62 | 辅助文字 |
| hairline | #eeeeee | 分割线 |
| hero-display | 40px / 500 / normal | 主标题 |
| body | 14px / 400 / 1.43 | 正文 |
| button | 14px / 500 | 按钮 |
| rounded.sm | 4px | 按钮（极小圆角） |
| rounded.md | ~12px | 分类卡 |

### Nike

| Token | 值 | 用途 |
|---|---|---|
| canvas | #ffffff | 页面底色 |
| soft-cloud | #f5f5f5 | 灰色柔和背景 |
| primary | #111111 | 墨黑（CTA+文字） |
| ink | #111111 | 主文字 |
| charcoal | #39393b | 标题次要 |
| mute | #707072 | 辅助文字 |
| hairline | #cacacb | 分割线 |
| sale | #d30005 | 促销红 |
| success | #007d48 | 成功绿 |
| info | #1151ff | 信息蓝 |
| display-campaign | 96px / 500 / uppercase | 活动标题（Futura 全大写） |
| heading-lg | 24px / 500 | 区块标题 |
| body-md | 16px / 400 / 1.5 | 正文 |
| button-lg | 24px / 500 | 大按钮 |
| rounded.sm | 18px | 搜索栏 |
| rounded.md | 24px | 中等容器 |
| rounded.full | 9999px | CTA 药丸 |

## 聚类内差异

| 维度 | Apple | Tesla | Nike |
|---|---|---|---|
| 品牌色 | Action Blue #0066cc | Electric Blue #3e6ae1 | 墨黑 #111111（无彩主色） |
| 标题风格 | SF Pro / 负字间距 / 600 | 通用几何无衬线 / 500 / 正常间距 | Futura 全大写 / 500 / 极端尺寸 96px |
| 圆角策略 | 中等（8-18px） | 极小（4px 按钮） | 药丸 CTA + 大圆角 24px 容器 |
| 摄影处理 | 产品悬浮于柔白 + 精确投影 | 全视口汽车摄影 + 零 UI | 编辑级活动摄影 + 文字叠加 |
| 语义色 | 无（极简） | 无（极简） | 促销红 + 成功绿 + 信息蓝（电商必需） |
| 装饰 | 零——产品即装饰 | 零——车即装饰 | 最小——品牌标 + 类别卡 |

Apple 的精确中等圆角 + 交互蓝是最平衡的电影品牌表达；Tesla 的 4px 极小圆角 + 无装饰是最极端的减法美学；Nike 的全大写 Futura + 药丸 CTA + 电商语义色在电影感中保留了功能性。

## Do's & Don'ts

- ✅ 摄影为主角——留出全视口空间让产品/场景图片承载所有情感
- ✅ UI 覆层保持极简——导航、CTA、文字叠加在图片上而非占据独立空间
- ✅ 使用单一品牌色（蓝或黑），全部 CTA 统一色调
- ✅ 标题使用品牌定制字体，负字间距或全大写可二选一
- ✅ 亮暗区段交替创造页面节奏——全白区段续接全黑区段

- ❌ 不要在英雄区使用渐变、图案或色彩区块替代摄影——图片是一切
- ❌ 不要使用超过一种品牌彩色（Apple/Tesla 的蓝、Nike 的黑）
- ❌ 不要在摄影区段上放置过多 UI 元素——文字 + CTA 最多
- ❌ 不要在按钮使用中等圆角（10-16px）——要么极小（4-8px）要么药丸
- ❌ 不要使用装饰阴影——深度由摄影本身提供

## 包含的公司
Apple, Tesla, Nike, BMW, BMW M, Bugatti, Ferrari, Lamborghini, Renault, PlayStation, SpaceX, Meta, Sanity, Shopify