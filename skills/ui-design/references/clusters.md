# Style Clusters Reference

## Cluster → Company Mapping

### dark-minimal (深色极简)
深色底 + 单一强调色 + 极简留白 + 产品截图为王。适合开发者工具、CLI、SaaS 后台。

| Company | Key Trait |
|---|---|
| linear.app | 赛博紫 + 线性渐变 |
| vercel | 黑白 + 霓虹边框 |
| cursor | 深紫 + AI 质感 |
| warp | 终端深色 + 荧光绿 |
| opencode.ai | 开发者深色 |
| voltagent | 紫色渐变 |
| x.ai | 纯黑 + 白字 |
| ollama | 深灰极简 |
| sentry | 深紫红 |
| framer | 深色 + 粉紫渐变 |
| spotify | 深黑 + 绿色强调 |
| superhuman | 深蓝灰 |
| resend | 深色 + 蓝紫 |
| supabase | 深色 + 绿色 |
| minimax | 深色科技 |

### warm-editorial (温暖编辑风)
浅色/暖色底 + 特色字体 + 柔和配色 + 内容阅读优先。适合文档平台、知识工具、SaaS 落地页。

| Company | Key Trait |
|---|---|
| notion | 米白 + 手绘风 |
| stripe | 紫色渐变 + 精致排版 |
| mintlify | 暖白 + 代码感 |
| intercom | 暖蓝 + 插画 |
| airbnb | 粉红 + 圆润 |
| cal | 暖橙 + 日历 |
| lovable | 暖色 + AI |
| wise | 绿色 + 金融感 |
| shopify | 绿色 + 商业 |
| claude | 暖米色 + 陶土橙 |
| airtable | 多彩 + 表格 |
| mistral.ai | 暖白 + 法式 |
| starbucks | 绿色 + 品牌感 |
| theverge | 编辑风 + 科技 |

### vibrant-saas (活力 SaaS)
多彩渐变 + 插画/吉祥物 + 圆润形状 + 友好活泼。适合协作工具、创意平台、To C 产品。

| Company | Key Trait |
|---|---|
| posthog | 黄色 + 犰狳吉祥物 |
| zapier | 橙色 + 自动化 |
| figma | 紫色 + 设计工具 |
| miro | 黄色 + 白板 |
| cohere | 紫色渐变 + AI |
| elevenlabs | 蓝紫 + 音频 |
| webflow | 蓝绿 + 建站 |
| clay | 珊瑚色 + CRM |
| slack | 四色 + 紫色主 |
| runwayml | 紫粉渐变 + AI 视频 |
| expo | 蓝色 + 移动开发 |
| replicate | 紫色 + AI 平台 |
| pinterest | 红色 + 图钉 |
| wired | 多彩 + 科技媒体 |

### corporate-clean (企业严谨)
中性色 + 严谨排版 + 功能优先 + 极少装饰。适合金融、企业级、管理后台。

| Company | Key Trait |
|---|---|
| ibm | 黑白 + 零圆角 + Carbon |
| hashicorp | 深色 + 基础设施 |
| mongodb | 绿色 + 数据 |
| clickhouse | 黄色 + 数据 |
| coinbase | 蓝色 + 药丸按钮 |
| revolut | 紫色 + 金融 |
| uber | 黑白 + 出行 |
| composio | 深蓝 + 集成 |
| together.ai | 蓝色 + AI |
| kraken | 深紫 + 交易 |
| vodafone | 红色 + 通信 |
| mastercard | 红橙双圆 |
| nvidia | 绿色 + GPU |

### cinematic-brand (影院品牌)
全屏大图/视频 + 极少 UI 元素 + 产品即视觉 + 品牌感极强。适合品牌官网、To C 高端产品。

| Company | Key Trait |
|---|---|
| apple | 极简黑 + 产品摄影 |
| tesla | 深色 + 汽车大片 |
| nike | 黑白 + 运动感 |
| bmw | 深色 + 驾驶感 |
| bmw-m | 红/蓝/紫 + 性能 |
| bugatti | 深蓝黑 + 奢华 |
| ferrari | 黄色 + 赛道 |
| lamborghini | 金色 + 棱角 |
| renault | 黑白 + 阳光黄 |
| playstation | 深蓝 + 游戏感 |
| spacex | 深黑 + 火箭 |
| meta | 蓝色渐变 + 社交 |
| sanity | 橙红 + 内容 |
| shopify | 绿色 + 电商 |

## Project Type → Cluster Recommendation

| Project Type | Primary Cluster | Alternative |
|---|---|---|
| To B 管理后台 | corporate-clean | warm-editorial |
| 开发者工具 / CLI | dark-minimal | corporate-clean |
| 文档/知识平台 | warm-editorial | dark-minimal |
| 协作/创意工具 | vibrant-saas | warm-editorial |
| 品牌官网 / To C 高端 | cinematic-brand | vibrant-saas |
| 金融/交易类 | corporate-clean | dark-minimal |
| AI 产品落地页 | dark-minimal | vibrant-saas |
| 电商/零售 | vibrant-saas | warm-editorial |