# 视觉层次（Visual Hierarchy）

视觉层次决定用户先看哪里、后看哪里。层次混乱 = 信息混乱 = 用户流失。

## 原则定义

层次不是"大字+小字"，而是**颜色、字重、背景、间距**四个维度协同发力，引导视线从最重要到最次要依次扫过。

---

## 1. 不要仅靠字号区分重要性

### 问题

只用 `text-2xl` vs `text-sm` 会让页面显得扁平 —— 大标题和小字对比强烈，但同一字号段内的信息就分不出主次。

### 解决方案

| 维度 | 主要信息 | 次要信息 |
| --- | --- | --- |
| 颜色 | `text-slate-900` / `text-white` | `text-slate-500` / `text-slate-400` |
| 字重 | `font-semibold`（600） | `font-normal`（400） |
| 字号 | 辅助，不要单独用 | 辅助，不要单独用 |

### Ant Design

```tsx
// 用 Typography 组件的语义色 + 字重
<Typography.Title level={4} style={{ fontWeight: 600, color: token.colorText }}>
  项目名称
</Typography.Title>
<Typography.Text type="secondary" style={{ fontWeight: 400 }}>
  创建于 2024-01-15
</Typography.Text>

// Card 内标题 + 描述的标准组合
<Card>
  <Card.Meta
    title={<span style={{ fontWeight: 600 }}>{project.name}</span>}
    description={<span style={{ color: token.colorTextSecondary }}>近期活跃</span>}
  />
</Card>
```

### shadcn/Tailwind

```tsx
// 同一字号段，颜色+字重拉开差距
<div>
  <h3 className="text-sm font-semibold text-slate-900">项目名称</h3>
  <p className="text-sm font-normal text-slate-500">创建于 2024-01-15</p>
</div>

// 列表项：主次分明
<div className="flex justify-between">
  <span className="text-slate-900 font-medium">订单号</span>
  <span className="text-slate-500">202401150001</span>
</div>
```

---

## 2. 浅底深字，深底亮字 —— 禁止灰上灰

### 规则

- 浅色背景 → 深色文字（`bg-white` + `text-slate-900`）
- 深色背景 → 高亮文字（`bg-slate-900` + `text-white`）
- **永远不要** `bg-slate-100` + `text-slate-400` —— 灰上灰无层次

### Ant Design

```tsx
// 浅底深字（默认模式）
<div style={{ background: token.colorBgContainer, color: token.colorText }}>
  主内容
</div>

// 深底亮字（强调区域）
<div style={{ background: token.colorPrimary, color: token.colorWhite }}>
  关键操作
</div>
```

### shadcn/Tailwind

```tsx
// 浅底深字
<div className="bg-white text-slate-900">主内容</div>

// 深底亮字
<div className="bg-slate-900 text-white">关键操作</div>

// 反面教材 —— 灰上灰（禁止）
<div className="bg-slate-100 text-slate-400">几乎看不见</div>
```

---

## 3. 表面层级：canvas → surface-1 → surface-2 → surface-3

每一层表面用微妙的明暗差区分嵌套深度。

### 层级定义

| 层级 | 用途 | Ant Design Token | Tailwind 类 |
| --- | --- | --- | --- |
| Canvas | 页面底色 | `colorBgLayout` | `bg-slate-50` |
| Surface-1 | 卡片/面板 | `colorBgContainer` | `bg-white` |
| Surface-2 | 嵌套卡片/弹层 | `colorBgElevated` | `bg-white shadow-sm` |
| Surface-3 | 浮层/下拉 | `colorBgElevated` + shadow | `bg-white shadow-md` |

### Ant Design

```tsx
// Canvas
<Layout style={{ background: token.colorBgLayout }}>
  {/* Surface-1 */}
  <Card style={{ background: token.colorBgContainer }}>
    {/* Surface-2 */}
    <div style={{ background: token.colorBgElevated, padding: 16 }}>
      嵌套卡片
    </div>
  </Card>
</Layout>
```

### shadcn/Tailwind

```tsx
// Canvas
<div className="bg-slate-50 min-h-screen">
  {/* Surface-1 */}
  <div className="bg-white rounded-lg p-6">
    {/* Surface-2 */}
    <div className="bg-white shadow-sm rounded-md p-4">
      嵌套卡片
      {/* Surface-3 */}
      <div className="bg-white shadow-md rounded p-3">浮层</div>
    </div>
  </div>
</div>
```

---

## 4. 间距层级

| 层级 | 数值 | 用途 | Tailwind | Ant Design |
| --- | --- | --- | --- | --- |
| Section | 96px（6rem） | 页面大段之间 | `space-y-24` | `margin: 96px 0` |
| Component | 24px（1.5rem） | 组件之间 | `space-y-6` | `margin: 24px 0` |
| Element | 8-16px | 元素之间（标签与输入） | `gap-2` ~ `gap-4` | `margin: 8px 0` |

违反此规则会导致"透气感"丢失 —— 所有内容挤在一起，用户找不到信息边界。

---

## 5. 边框使用

| 语义 | 粗细 | Tailwind | Ant Design |
| --- | --- | --- | --- |
| 分隔线（hairline） | 1px | `border border-slate-200` | `colorBorderSecondary` |
| 强调线（hairline-strong） | 1px + 色深 | `border border-slate-400` | `colorBorder` |
| 禁止 | 2px+ 边框 | 不使用 | 不使用 |

边框只用 1px，通过颜色深浅区分语义，不要用粗细区分。

---

## Do's & Don'ts

### Do

- 用**颜色 + 字重**双维度拉开信息主次，字号做辅助
- 保持表面层级严格递进：canvas → surface 依次变亮/加阴影
- Section/Component/Element 三级间距严格区分
- 边框统一 1px，靠颜色区分语义
- 深色背景上放白色/亮色文字

### Don't

- 不要只用字号大小区分层级 —— 同字号段内必须靠颜色/字重区分
- 不要灰上灰（浅灰底 + 浅灰字），对比度不足 4.5:1 是无障碍违规
- 不要跳级使用表面层级（canvas 直接嵌套 surface-3 会显突兀）
- 不要用 2px 或更粗的边框 —— 会让页面显得笨重
- 不要用边框代替间距来分隔内容 —— 间距优先