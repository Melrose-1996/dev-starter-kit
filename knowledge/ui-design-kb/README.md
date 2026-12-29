# UI 设计知识库

> 没有设计师也能做出专业级 UI——通过大厂设计规范 + AI 辅助，让每次写代码都有设计依据。

## 目录结构

```
ui-design-kb/
├── README.md                 ← 你在这里
├── scripts/
│   ├── generate-preview.py   # 生成 style-preview HTML 页面
│   └── convert-tokens.py     # DESIGN.md → Ant Design/Tailwind 主题文件
├── principles/               # 跨栈通用设计原则
│   ├── interaction-states.md # 6 种交互状态规范
│   ├── visual-hierarchy.md   # 视觉层级规则
│   ├── cognitive-load.md     # 认知负荷 / Hick's Law / 菲茨定律
│   └── error-prevention.md   # 防错与容错
├── design-refs/              # DESIGN.md 原文存档
│   ├── public/               # 71 个大厂（从 awesome-design-md 同步）
│   └── internal/             # 公司内部项目（逆向提取，按需）
├── style-maps/               # 风格聚类索引（浓缩精华）
│   ├── dark-minimal.md       # 深色极简（Linear/Vercel/Sentry...）
│   ├── warm-editorial.md     # 温暖编辑风（Notion/Stripe/Mintlify...）
│   ├── vibrant-saas.md       # 活力 SaaS（PostHog/Figma/Miro...）
│   ├── corporate-clean.md    # 企业严谨（IBM/Coinbase/HashiCorp...）
│   └── cinematic-brand.md    # 影院品牌（Apple/Tesla/Nike...）
├── style-preview/            # 自动生成的 HTML 预览页
│   ├── dark-minimal.html
│   ├── warm-editorial.html
│   ├── vibrant-saas.html
│   ├── corporate-clean.html
│   └── cinematic-brand.html
├── templates/                # 按场景 + 技术栈分的落地模板
│   ├── tob-admin/            # To B 管理后台（Ant Design 版）
│   │   ├── form-page.md      # 表单页
│   │   ├── data-list.md      # 数据列表页
│   │   ├── detail-page.md    # 详情页
│   │   └── chat-page.md      # AI 对话页（渐变输入框+流式渲染+工具步骤+结构化卡片）
│   └── general/              # 通用（shadcn/Tailwind 版）
│       ├── form-page.md
│       ├── data-list.md
│       ├── detail-page.md
│       └── chat-page.md      # AI 对话页（contentEditable+AbortionController+SSE）
└── patterns/                 # 交互模式库（持续积累）
    ├── empty-state.md        # 空状态
    ├── error-boundary.md     # 错误边界
    ├── loading-skeleton.md   # 骨架屏
    └── confirmation-dialog.md # 确认弹窗
```

## 使用流程

### 核心原则：先选后做

**在任何 UI 代码生成之前，必须先让用户选定风格。** 71 套风格差异巨大（零圆角 vs 药丸按钮、亮色 vs 暗色、轻字重 vs 重字重），AI 自行选择后用户不满意会浪费资源。

### 新项目

1. **推荐聚类** — AI 根据项目类型推荐风格聚类（To B → Corporate Clean，开发者工具 → Dark Minimal 等）
2. **对比选择** — 打开 `style-preview/{cluster}.html` 让用户在浏览器中对比同聚类内的各公司风格
3. **用户选定** — 用户告诉 AI 具体选哪个公司（如"Coinbase"），AI 才开始写代码
4. **转换 Token** — 运行 `python3 scripts/convert-tokens.py {company} --format antd|tailwind` 生成主题文件
5. **写代码** — AI 基于选定风格的主题文件 + `templates/` + `patterns/` 生成代码
6. **查模板** — 不确定页面结构时，读 `templates/` 获取参考
7. **查模式** — 缺交互细节时，读 `patterns/` 获取空状态/错误边界等模式

### 老项目

1. **提取风格** — 告诉 AI "提取这个项目的风格"，AI 逆向提取生成 DESIGN.md
2. **保持一致** — 后续开发 AI 自动加载该 DESIGN.md，保持视觉一致性
3. **只改自己动的** — 不主动扩大改动范围

### 持续积累

- 做完需求后，新的交互模式存入 `patterns/`
- 发现好的设计，补充到 `design-refs/public/` 或 `design-refs/internal/`
- 新增 DESIGN.md 后，运行 `scripts/generate-preview.sh` 更新预览页

## 风格聚类

| 聚类 | 视觉特征 | 适用场景 | 代表公司 |
|---|---|---|---|
| Dark Minimal | 深色底 + 单一强调色 + 极简留白 | 开发者工具、CLI | Linear, Vercel, Cursor (15) |
| Warm Editorial | 浅色/暖色底 + 特色字体 + 柔和配色 | 文档平台、SaaS | Notion, Stripe, Mintlify (14) |
| Vibrant SaaS | 多彩渐变 + 插画 + 圆润形状 | 协作工具、创意平台 | PostHog, Figma, Miro (14) |
| Corporate Clean | 中性色 + 严谨排版 + 功能优先 | 金融、企业级、管理后台 | IBM, Coinbase, HashiCorp (14) |
| Cinematic Brand | 全屏大图 + 极少 UI + 品牌感极强 | 品牌官网、To C 高端 | Apple, Tesla, Nike (14) |

**To B 管理后台首选 Corporate Clean**，其次 Warm Editorial 适合详情页场景。

## 逆向提取

当需要将老项目或公司内部项目的风格纳入知识库时：

1. AI 读取项目样式配置（Ant Design theme / Tailwind config / CSS 变量）
2. 生成标准 DESIGN.md 格式（与 `design-refs/public/` 下的文件格式完全一致）
3. 存入 `design-refs/internal/{project-name}/DESIGN.md`
4. 索引到 MemPalace
5. 运行 `scripts/generate-preview.sh` 更新预览页

## 新风格归类策略

默认归入现有 5 个聚类。仅当新风格与现有 5 类的视觉特征重叠度低于 30% 时才新建聚类。新建聚类需同步：
1. 在 `style-maps/` 新增聚类文件
2. 更新 `scripts/generate-preview.sh` 的聚类映射
3. 更新本 README 的聚类表

## style-preview 生成

```bash
cd <LOCAL_PATH>
python3 scripts/generate-preview.py
```

生成逻辑：
1. 扫描 `design-refs/public/` 和 `design-refs/internal/` 下所有 DESIGN.md
2. 按 style-map 聚类分组
3. 每个聚类内排序：internal 项目优先 → public 公司按字母序
4. 用真实 Token 渲染样例组件（表单卡片 + 数据表格 + 按钮）
5. 输出到 `style-preview/` 目录

## Token 转换器

将 DESIGN.md YAML Token 自动转换为项目可直接使用的主题文件，避免手动抄写。

```bash
cd <LOCAL_PATH>

# Ant Design v5 主题（公司项目 Bigfish/Umi）
python3 scripts/convert-tokens.py ibm --format antd
# → themes/ibm.ts（ConfigProvider theme.token 对象）

# shadcn/Tailwind CSS 变量（个人项目 React+Vite）
python3 scripts/convert-tokens.py linear.app --format tailwind
# → themes/linear.app.css（:root CSS 变量集）

# 公司内部项目
python3 scripts/convert-tokens.py linear --format antd

# 查看所有可用公司
python3 scripts/convert-tokens.py --list
```

转换器会自动：
- 识别亮色/暗色主题，Ant Design 自动选择 `defaultAlgorithm` / `darkAlgorithm`
- 从组件定义提取实际圆角值（如 IBM 的零圆角、Coinbase 的药丸按钮）
- 提取完整字体栈含 fallback
- 生成 hover/active 状态色（如 DESIGN.md 未定义则自动计算）

## 两层使用模式

- **style-maps/**（浓缩精华，~150 行）→ 日常使用，AI 一次加载，指导代码生成
- **design-refs/**（完整原文，500-800 行）→ 精确模仿时使用，用户指定"我要 Stripe 那种感觉"

## To C 项目精度

To C 项目需要像素级精确（1-2px），必须加载 `design-refs/` 完整 Token 而非 `style-maps/` 浓缩版。

## MemPalace 索引

- Wing: `ui-design-kb`
- Rooms: `principles`, `design-refs`, `style-maps`, `templates`, `patterns`
- 查询示例：搜索 "交互状态" → `ui-design-kb` wing + `principles` room