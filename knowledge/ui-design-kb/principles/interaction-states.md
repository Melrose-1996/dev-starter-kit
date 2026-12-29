# 交互状态（Interaction States）

每一个可交互元素都必须完整实现 6 种状态。缺省任何一种都会导致用户困惑或误操作。

## 原则定义

交互状态是元素响应用户输入的视觉反馈体系。状态缺失 = 反馈断裂 = 用户无法判断"我点到了吗""现在能不能点"。

| 状态 | 触发条件 | 核心目的 |
| --- | --- | --- |
| Normal | 默认静止 | 告知"可交互" |
| Hover | 鼠标悬停 | 告知"可点击" |
| Active/Focus | 点击中 / 键盘聚焦 | 告知"正在操作" |
| Disabled | 不可操作 | 告知"暂时不可用" |
| Loading | 请求中 | 告知"处理中，请等待" |
| Error | 校验失败 | 告知"输入有误" |

---

## Ant Design 实现

### Button 六态

```tsx
import { Button, Space } from 'antd';
import { LoadingOutlined } from '@ant-design/icons';

// Normal / Hover / Active — antd 内置 token 自动处理
<Button type="primary">提交</Button>

// Disabled — antd 自动降低透明度 + cursor: not-allowed
<Button type="primary" disabled>提交</Button>

// Loading — antd 自动替换图标 + 禁用点击
<Button type="primary" loading>提交中</Button>

// Error 状态需要自定义样式（antd Button 无原生 error 变体）
<Button
  type="primary"
  danger          // 使用 danger 语义色表达错误/破坏性
>
  删除
</Button>
```

### Input 六态

```tsx
import { Input, Form } from 'antd';

// Normal / Hover — antd hover token: colorBorderHover
<Input placeholder="请输入" />

// Focus — antd focusShadow + colorPrimary
<Input placeholder="请输入" />

// Disabled — antd 自动处理
<Input placeholder="请输入" disabled />

// Error — 通过 Form.Item 的 validateStatus 驱动
<Form.Item
  validateStatus="error"
  help="用户名不能为空"
>
  <Input placeholder="请输入" />
</Form.Item>
```

### 关键 Token

```yaml
# .antd.theme.yml 或 ConfigProvider token
colorPrimary: '#1677ff'
colorBgContainer: '#ffffff'
colorBorder: '#d9d9d9'
colorBorderHover: '#4096ff'    # Hover 边框
colorError: '#ff4d4f'          # Error 边框 + 文字
controlOutline: 'rgba(5,145,255,0.1)'  # Focus ring
controlItemBgActiveDisabled: 'rgba(0,0,0,0.04)'
```

---

## shadcn/Tailwind 实现

### Button 六态

```tsx
// 使用 shadcn Button 组件 + Tailwind 类
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';

// Normal — variant 定义默认色
<Button>提交</Button>

// Hover — Tailwind hover: 前缀，transition-colors 做过渡
<Button className="hover:bg-primary/90 transition-colors duration-200">
  提交
</Button>

// Focus — focus-visible:ring-2 聚焦环
<Button className="focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2">
  提交
</Button>

// Disabled — opacity-50 + cursor-not-allowed + pointer-events-none
<Button disabled className="opacity-50 cursor-not-allowed pointer-events-none">
  提交
</Button>

// Loading — 覆盖内容 + disabled
<Button disabled className="gap-2">
  <Loader2 className="h-4 w-4 animate-spin" />
  提交中
</Button>
```

### Input 六态

```tsx
import { Input } from '@/components/ui/input';

// Normal
<Input placeholder="请输入" />

// Hover — border 颜色加深
<Input className="hover:border-slate-400 transition-colors duration-200" />

// Focus — ring-2 焦点环
<Input className="focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-1" />

// Disabled
<Input disabled className="opacity-50 cursor-not-allowed" />

// Error — 红色边框 + 下方错误信息
<div>
  <Input className="border-red-500 focus-visible:ring-red-500" />
  <p className="mt-1 text-sm text-red-500">用户名不能为空</p>
</div>
```

### Tailwind 状态类速查

| 状态 | Tailwind 类 |
| --- | --- |
| Hover | `hover:bg-primary/90 transition-colors duration-200` |
| Focus | `focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2` |
| Active | `active:scale-[0.98]` |
| Disabled | `disabled:opacity-50 disabled:cursor-not-allowed disabled:pointer-events-none` |
| Loading | `animate-spin` + 手动 `disabled` |
| Error | `border-red-500 focus-visible:ring-red-500` |

---

## Do's & Don'ts

### Do

- **所有按钮必须同时实现 Hover + Focus + Disabled**，缺一不可
- Loading 态必须同时 `disabled`，防止重复提交
- Error 态在输入框下方紧邻展示错误信息，不要用 tooltip 或 alert
- Hover 过渡使用 `transition-colors duration-200`（200ms 是最佳手感区间）
- Focus 环使用 `focus-visible`（键盘聚焦显示，鼠标点击隐藏），避免 `focus` 全场景显示

### Don't

- 不要只改颜色不加 Hover — 用户无法预判"这里能不能点"
- 不要在 Loading 态下保留点击能力 — 必须同时 disabled
- 不要用 `outline: none` 去掉焦点环 — 这是无障碍违规；用 `ring` 替代
- 不要靠 `alert()` 展示校验错误 — 必须内联在字段下方
- 不要让 Disabled 态只改颜色不改 cursor — 必须加 `cursor-not-allowed`
- 不要用 `title` 属性代替视觉状态变化 — 状态必须可感知