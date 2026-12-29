# 降低认知负荷（Cognitive Load）

认知负荷 = 用户理解界面所需的脑力。设计者的目标是减少"理解成本"，让用户把脑力花在业务决策上，而不是"找按钮""数选项"。

---

## 1. 希克定律（Hick's Law）：选项超过 10 个必须提供搜索/筛选

### 原则

选择反应时间与选项数量成正比。下拉列表超过 10 项时，用户扫视成本急剧上升 —— 必须提供搜索或筛选。

### Ant Design

```tsx
import { Select } from 'antd';

// ✅ showSearch 开启搜索
<Select
  showSearch
  placeholder="选择城市"
  filterOption={(input, option) =>
    (option?.label as string)?.toLowerCase().includes(input.toLowerCase())
  }
  options={cities}  // 50+ 条数据
  style={{ width: 240 }}
/>

// ✅ 大数据量用虚拟滚动
import { Select as VirtualSelect } from 'antd';
<Select
  showSearch
  listHeight={200}        // 限制下拉高度
  options={largeList}     // 1000+ 条
/>;
```

### shadcn/Tailwind

```tsx
// ✅ 使用 Combobox（带搜索的 Command 组件）
import {
  Command,
  CommandInput,
  CommandList,
  CommandEmpty,
  CommandItem,
} from '@/components/ui/command';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';

function ComboboxDemo({ options }: { options: { value: string; label: string }[] }) {
  const [open, setOpen] = React.useState(false);
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button variant="outline" className="w-[240px] justify-between">
          选择城市...
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[240px] p-0">
        <Command>
          <CommandInput placeholder="搜索城市..." />
          <CommandList>
            <CommandEmpty>未找到</CommandEmpty>
            {options.map((opt) => (
              <CommandItem key={opt.value} value={opt.value}>
                {opt.label}
              </CommandItem>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
```

---

## 2. 米勒定律（Miller's Law）：信息分组 5-9 项，长表单用 Tab/折叠

### 原则

工作记忆容量约 7±2 项。长列表/长表单必须拆分为可消化的块。

### Ant Design

```tsx
import { Tabs, Collapse, Form, Input } from 'antd';

// ✅ 长表单拆分为 Tabs
<Form>
  <Tabs
    items={[
      {
        key: 'basic',
        label: '基本信息',
        children: (
          <>
            <Form.Item name="name" label="姓名"><Input /></Form.Item>
            <Form.Item name="email" label="邮箱"><Input /></Form.Item>
          </>
        ),
      },
      {
        key: 'advanced',
        label: '高级设置',
        children: (
          <>
            <Form.Item name="role" label="角色"><Input /></Form.Item>
            <Form.Item name="team" label="团队"><Input /></Form.Item>
          </>
        ),
      },
    ]}
  />
</Form>

// ✅ 配置项用 Collapse 分组
<Collapse
  items={[
    { key: '1', label: '显示设置', children: <DisplaySettings /> },
    { key: '2', label: '通知设置', children: <NotifySettings /> },
    { key: '3', label: '安全设置', children: <SecuritySettings /> },
  ]}
/>
```

### shadcn/Tailwind

```tsx
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import {
  Accordion,
  AccordionItem,
  AccordionTrigger,
  AccordionContent,
} from '@/components/ui/accordion';

// ✅ Tabs 拆分长表单
<Tabs defaultValue="basic">
  <TabsList>
    <TabsTrigger value="basic">基本信息</TabsTrigger>
    <TabsTrigger value="advanced">高级设置</TabsTrigger>
  </TabsList>
  <TabsContent value="basic">
    <div className="space-y-4">
      <div><Label>姓名</Label><Input /></div>
      <div><Label>邮箱</Label><Input /></div>
    </div>
  </TabsContent>
  <TabsContent value="advanced">
    <div className="space-y-4">
      <div><Label>角色</Label><Input /></div>
      <div><Label>团队</Label><Input /></div>
    </div>
  </TabsContent>
</Tabs>

// ✅ Accordion 分组配置项
<Accordion type="multiple">
  <AccordionItem value="display">
    <AccordionTrigger>显示设置</AccordionTrigger>
    <AccordionContent><DisplaySettings /></AccordionContent>
  </AccordionItem>
  <AccordionItem value="notify">
    <AccordionTrigger>通知设置</AccordionTrigger>
    <AccordionContent><NotifySettings /></AccordionContent>
  </AccordionItem>
</Accordion>
```

---

## 3. 菲茨定律（Fitts's Law）：点击目标最小 32px，推荐 40px

### 原则

目标越大，指向越快。尤其在表格和移动端，小型点击区域是可用性杀手。

### Ant Design

```tsx
// ✅ 表格行操作按钮用 Button 而非纯文字链接
<Table
  columns={[
    {
      title: '操作',
      render: (_, record) => (
        <Space>
          {/* 至少 32px 高度，antd Button 默认 32px */}
          <Button type="link" size="middle">编辑</Button>
          <Button type="link" size="middle" danger>删除</Button>
        </Space>
      ),
    },
  ]}
/>

// ✅ 自定义行高增大点击区域
<Button style={{ minHeight: 40, padding: '4px 16px' }}>
  较大的按钮
</Button>
```

### shadcn/Tailwind

```tsx
// ✅ 表格操作按钮确保最小高度
<Button
  variant="ghost"
  className="h-10 px-3"   // h-10 = 40px
>
  编辑
</Button>

// ✅ 移动端点击热区
<button className="min-h-[40px] min-w-[44px] flex items-center justify-center">
  <Icon className="h-5 w-5" />
</button>
```

### 尺寸速查

| 场景 | 最小高度 | 推荐高度 | Tailwind |
| --- | --- | --- | --- |
| 桌面端按钮 | 32px | 40px | `h-8` / `h-10` |
| 表格行内操作 | 28px | 32px | `h-7` / `h-8` |
| 移动端按钮 | 40px | 44px | `h-10` / `h-11` |
| 图标按钮 | 32x32 | 40x40 | `h-8 w-8` / `h-10 w-10` |

---

## 4. 默认焦点：Modal 打开 → 自动聚焦首个输入，Esc 关闭

### Ant Design

```tsx
// ✅ antd Modal 内的 Input 设置 autoFocus
<Modal open={open} onCancel={() => setOpen(false)}>
  <Form>
    <Form.Item name="name" label="名称">
      <Input autoFocus />
    </Form.Item>
  </Form>
</Modal>
```

### shadcn/Tailwind

```tsx
// ✅ Dialog + autoFocus
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';

<Dialog open={open} onOpenChange={setOpen}>
  <DialogContent>
    <DialogHeader>
      <DialogTitle>新建项目</DialogTitle>
    </DialogHeader>
    <Input autoFocus placeholder="项目名称" />
  </DialogContent>
</Dialog>
```

---

## 5. 渐进式披露（Progressive Disclosure）：高级选项藏起来

### Ant Design

```tsx
// ✅ 用 Collapse 隐藏高级选项
<Collapse
  ghost  // 无边框，视觉更轻量
  items={[
    {
      key: 'advanced',
      label: '高级选项',
      children: <AdvancedSettings />,
    },
  ]}
/>
```

### shadcn/Tailwind

```tsx
// ✅ 用 Collapsible 隐藏高级选项
import { Collapsible, CollapsibleTrigger, CollapsibleContent } from '@/components/ui/collapsible';

<Collapsible>
  <CollapsibleTrigger asChild>
    <Button variant="ghost" size="sm">
      <ChevronRight className="mr-1 h-4 w-4 transition-transform" />
      高级选项
    </Button>
  </CollapsibleTrigger>
  <CollapsibleContent className="mt-2 space-y-4">
    <AdvancedSettings />
  </CollapsibleContent>
</Collapsible>
```

---

## Do's & Don'ts

### Do

- 下拉 >10 项时启用搜索（`showSearch` / `Combobox`）
- 长表单用 Tabs/Collapse 拆分为每组 5-9 个字段
- 所有可点击目标最小 32px 高度，移动端 40px
- Modal 打开后 `autoFocus` 第一个输入框
- 不常用选项放在"高级"折叠面板里
- Esc 键关闭 Modal/Popover

### Don't

- 不要展示 20+ 项的纯滚动下拉 —— 必须配搜索
- 不要在一个页面堆 20+ 个表单字段 —— 必须分组
- 不要在表格里放 24px 高的文字链接当操作按钮 —— 太难点击
- 不要让 Modal 打开后焦点落在遮罩上 —— 用户得再点一下才能输入
- 不要默认展示所有高级选项 —— 增加扫视负担
- 不要用 Hover 展开子菜单来替代 Group/Tab —— Hover 不稳定，且移动端无 Hover