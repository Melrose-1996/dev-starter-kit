# 表单页模板（shadcn/ui + Tailwind）

> 适用于 React + Tailwind CSS + shadcn/ui 项目的新增/编辑表单页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  面包屑: 首页 / 模块名 / 新增XX                    │
├─────────────────────────────────────────────────┤
│  页面标题                         [返回] [提交]   │
├─────────────────────────────────────────────────┤
│  ┌─ 基础信息 Card ──────────────────────────┐    │
│  │  Label  Input     Label  Input            │    │
│  │  Label  Select    Label  DatePicker       │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 详细信息 Card ─────────────────────────┐    │
│  │  Label  Textarea                         │    │
│  │  Label  FileUpload                       │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 动态列表 Card ─────────────────────────┐    │
│  │  Row: Input Input  [✕]                   │    │
│  │  Row: Input Input  [✕]                   │    │
│  │                 [+ 添加行]                │    │
│  └──────────────────────────────────────────┘    │
├─────────────────────────────────────────────────┤
│  ┌─ 固定底部操作栏 ────────────────────────┐    │
│  │                    [取消]  [保存]         │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| Breadcrumb | 页面层级导航 | 分隔符用 `/`，当前项无链接 |
| Card | 分区容器 | 卡片间距 `mb-6` |
| CardHeader / CardTitle | 分区标题 | `text-base font-medium` |
| Form (react-hook-form) | 表单管理 | `mode: 'onBlur'` |
| Input | 文本输入 | 默认/聚焦/错误/禁用 |
| Label | 表单标签 | 与 Input 通过 htmlFor 关联 |
| Select | 下拉选择 | shadcn Select 组件 |
| Textarea | 长文本 | 限制字数 |
| Button | 操作按钮 | `disabled:opacity-50` 防重复 |
| FormMessage | 行内错误 | 红色文字、紧贴字段下方 |
| useFieldArray | 动态增删行 | append/remove 守卫最少1行 |

## 代码骨架

```tsx
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';

const formSchema = z.object({
  name: z.string().min(1, '请输入名称').max(50, '不超过50字'),
  type: z.string().min(1, '请选择类型'),
  description: z.string().optional(),
  items: z.array(z.object({ value: z.string().min(1, '请填写') })).min(1),
});

type FormData = z.infer<typeof formSchema>;

export default function FormPage() {
  const { register, handleSubmit, control, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(formSchema),
    mode: 'onBlur',
    defaultValues: { items: [{ value: '' }] },
  });
  const { fields, append, remove } = useFieldArray({ control, name: 'items' });

  const onSubmit = async (data: FormData) => {
    await api.createItem(data);
    router.back();
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      {/* 页面标题 */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">新增XX</h1>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => router.back()}>返回</Button>
          <Button onClick={handleSubmit(onSubmit)} disabled={isSubmitting}>
            {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}提交
          </Button>
        </div>
      </div>

      {/* 基础信息 */}
      <Card>
        <CardHeader><CardTitle>基础信息</CardTitle></CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="name">名称 *</Label>
            <Input id="name" {...register('name')} />
            {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
          </div>
          <div className="space-y-2">
            <Label>类型 *</Label>
            <Select {.../* 受控模式 */}>{/* SelectTrigger/SelectContent/SelectItem */}</Select>
          </div>
        </CardContent>
      </Card>

      {/* 动态列表 */}
      <Card>
        <CardHeader><CardTitle>动态列表</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {fields.map((field, index) => (
            <div key={field.id} className="flex items-end gap-2">
              <div className="flex-1 space-y-2">
                <Label>第{index + 1}项</Label>
                <Input {...register(`items.${index}.value`)} />
                {errors.items?.[index]?.value && <p className="text-sm text-destructive">{errors.items[index].value.message}</p>}
              </div>
              <Button variant="ghost" size="icon" disabled={fields.length <= 1} onClick={() => remove(index)}><X className="h-4 w-4" /></Button>
            </div>
          ))}
          <Button variant="dashed" className="w-full" onClick={() => append({ value: '' })}><Plus className="mr-2 h-4 w-4" />添加</Button>
        </CardContent>
      </Card>

      {/* 固定底部操作栏 */}
      <div className="sticky bottom-0 border-t bg-background py-4 text-right">
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={() => router.back()}>取消</Button>
          <Button onClick={handleSubmit(onSubmit)} disabled={isSubmitting}>保存</Button>
        </div>
      </div>
    </div>
  );
}
```

## Do's & Don'ts

### Do

- **zod + react-hook-form**：类型安全的校验，`zodResolver` 一行接入
- **`mode: 'onBlur'`**：失焦校验，不打断输入流
- **错误信息紧贴字段**：`errors.name && <p className="text-sm text-destructive">`
- **动态列表守卫**：`disabled={fields.length <= 1}` 防止全部删除
- **提交防重**：`disabled={isSubmitting}` + Loader 旋转动画
- **响应式栅格**：`grid-cols-1 md:grid-cols-2`，窄屏单列宽屏双列

### Don't

- **不要用 HTML 原生 required**：与 react-hook-form 校验冲突，行为不一致
- **不要把底部栏放在页面流中**：必须 `sticky bottom-0`，否则长表单看不到
- **不要省略 Label 的 htmlFor**：无障碍访问需要 label-input 关联
- **不要在表单卡片间用分割线**：用 `space-y-6` 间距分隔，视觉更清晰
- **不要硬编码颜色做错误提示**：用 `text-destructive` 语义 token，适配暗色主题
- **不要忘 `defaultValues`**：react-hook-form 未设默认值时 `undefined` 导致受控警告