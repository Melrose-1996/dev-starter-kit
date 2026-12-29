---
name: ui-design
description: >
  UI 设计知识库驱动的"先选后做"工作流。基于 15 套精选大厂 DESIGN.md + 5 大风格聚类，
  确保用户在生成任何 UI 代码之前先选定视觉风格。内置 DESIGN.md、style-maps、templates、
  patterns、principles 和 Token 转换脚本，开箱即用。
  触发场景：(1) 用户要求设计/搭建/开发 UI 页面或前端界面
  (2) 用户提到风格选择、设计规范、DESIGN.md
  (3) 用户要求生成带样式的 HTML/React/Vue 页面
  (4) 用户说"用 XX 风格"做页面
  不触发：纯逻辑/后端/数据任务、无 UI 需求的代码修改、已有明确设计稿的像素级还原。
---

# UI Design — 先选后做

## 核心原则

**禁止跳过选择步骤直接生成 UI 代码。** 用户必须先选定风格，AI 才开始写代码。

## 工作流

### Step 1: 推荐聚类

根据项目类型推荐 1-2 个聚类。详见 [clusters.md](references/clusters.md)。

| 项目类型 | 首选 | 备选 |
|---|---|---|
| To B 管理后台 | corporate-clean | warm-editorial |
| 开发者工具 / CLI | dark-minimal | corporate-clean |
| 文档/知识平台 | warm-editorial | dark-minimal |
| 协作/创意工具 | vibrant-saas | warm-editorial |
| 品牌官网 / To C | cinematic-brand | vibrant-saas |
| 金融/交易 | corporate-clean | dark-minimal |
| AI 产品落地页 | dark-minimal | vibrant-saas |

### Step 2: 展示风格选项

**有浏览器时**：运行 `python3 scripts/generate-preview.py` 生成预览页，用 `open style-preview/{cluster}.html` 让用户对比。

**无浏览器时**：读取 [style-maps/{cluster}.md](references/style-maps/) 向用户描述各公司风格特征。

### Step 3: 等待用户选择

**必须等用户明确说出公司名**（如"Renault"、"IBM"）。不要自行选择，不要假设偏好。

如果用户说"你选吧"，AI 可以选择但需说明理由。

### Step 4: 加载设计规范

读取选定公司的完整 DESIGN.md：[references/design-refs/{company}/DESIGN.md](references/design-refs/)

可选公司（15 家，每聚类 3 家）：

| 聚类 | 公司 |
|---|---|
| dark-minimal | linear.app, vercel, supabase |
| warm-editorial | notion, stripe, claude |
| vibrant-saas | figma, slack, posthog |
| corporate-clean | ibm, coinbase, uber |
| cinematic-brand | apple, tesla, renault |

### Step 5: 转换 Token

根据项目技术栈生成主题文件：

**Ant Design 项目**：读取 DESIGN.md 中的 YAML Token，手动转换为 `ConfigProvider theme.token` 对象。
**shadcn/Tailwind 项目**：读取 DESIGN.md 中的 YAML Token，手动转换为 `:root` CSS 变量块。

如已安装完整知识库，可运行 `python3 scripts/convert-tokens.py {company} --format antd|tailwind` 自动转换。

### Step 6: 读取模板和交互模式

按场景读取对应模板和模式：

| 场景 | 模板 |
|---|---|
| To B 管理后台 (Ant Design) | [templates-tob-admin/](references/templates-tob-admin/) — form-page / data-list / detail-page / chat-page |
| 通用 (shadcn/Tailwind) | [templates-general/](references/templates-general/) — form-page / data-list / detail-page / chat-page |
| AI 对话页 | 两个版本均有 chat-page，含渐变输入框、流式渲染、工具步骤折叠、结构化卡片 |

按需读取交互模式和设计原则：

| 文件 | 何时读 |
|---|---|
| [patterns/empty-state.md](references/patterns/empty-state.md) | 页面有列表/表格时 |
| [patterns/error-boundary.md](references/patterns/error-boundary.md) | 页面有数据加载时 |
| [patterns/loading-skeleton.md](references/patterns/loading-skeleton.md) | 页面有异步加载时 |
| [patterns/confirmation-dialog.md](references/patterns/confirmation-dialog.md) | 页面有删除/危险操作时 |
| [principles/interaction-states.md](references/principles/interaction-states.md) | 生成任何交互组件时 |
| [principles/visual-hierarchy.md](references/principles/visual-hierarchy.md) | 布局/排版决策时 |
| [principles/cognitive-load.md](references/principles/cognitive-load.md) | 信息密度高时 |
| [principles/error-prevention.md](references/principles/error-prevention.md) | 表单/输入场景时 |

### Step 7: 生成代码

基于选定风格 Token + 模板 + 模式生成代码。严格遵循 DESIGN.md 中的：
- 配色（colors）、字体（typography）、圆角（rounded）、间距（spacing）
- 组件定义（components）
- Do's and Don'ts

## 老项目（逆向提取）

当用户说"提取这个项目的风格"时：
1. 读取项目样式配置（Ant Design theme / Tailwind config / CSS 变量）
2. 生成标准 DESIGN.md（YAML frontmatter + Markdown sections + `cluster` 字段）
3. 后续开发自动加载该 DESIGN.md，保持视觉一致性

## 新风格归类

默认归入现有 5 聚类。仅当与所有 5 类的视觉特征重叠度 < 30% 时才新建聚类。新建需同步：
1. 在 [references/style-maps/](references/style-maps/) 新增聚类文件
2. 更新 [references/clusters.md](references/clusters.md) 映射表
3. 如有 DESIGN.md，添加到 [references/design-refs/](references/design-refs/)

## 资源索引

| 路径 | 内容 |
|---|---|
| `references/design-refs/{company}/DESIGN.md` | 15 套精选大厂完整设计规范 |
| `references/style-maps/{cluster}.md` | 5 大聚类浓缩版（~150 行/个） |
| `references/clusters.md` | 聚类 × 公司映射 + 项目类型推荐 |
| `references/templates-tob-admin/` | 3 个 To B 模板（Ant Design） |
| `references/templates-general/` | 3 个通用模板（shadcn/Tailwind） |
| `references/patterns/` | 4 个交互模式 |
| `references/principles/` | 4 篇设计原则 |
| `scripts/convert-tokens.py` | Token 转换器（需完整知识库） |
| `scripts/generate-preview.py` | 预览页生成器（需完整知识库） |