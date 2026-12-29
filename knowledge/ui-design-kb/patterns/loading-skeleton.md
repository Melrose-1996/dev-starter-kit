# 骨架屏设计模式

## 模式描述

骨架屏（Skeleton）是内容加载期间展示的占位图形，用灰色色块模拟最终布局的形状和间距，给用户"内容即将出现"的心理预期。相比传统 spinner，骨架屏减少了布局跳动，视觉连续性更强。

**何时用骨架屏 vs spinner：**

| 加载场景 | 推荐方案 | 原因 |
|---------|---------|------|
| 内容卡片/列表/表格 | 骨架屏 | 模拟最终布局，减少跳动 |
| 页面首屏加载 | 骨架屏 | 传递页面结构预期 |
| 按钮提交 | Spinner（内嵌按钮） | 按钮不宜变成灰色色块 |
| 小区域局部刷新 | Spinner | 骨架屏在小区域内视觉噪音大 |
| 对话框内加载 | Spinner | 弹窗空间有限，骨架屏会撑开高度 |

**核心原则：** 骨架屏的形状和间距应该**精确匹配**最终内容的布局，而不是随意放几个灰色条。

## 适用场景

- 页面首屏数据加载
- 列表/卡片/表格内容加载
- 详情页多区域异步加载
- 图片画廊加载占位

## Ant Design 实现

```tsx
import { Skeleton, Card, Avatar, Switch, Space, Button } from 'antd';
import { UserOutlined } from '@ant-design/icons';

// 基础列表骨架
function ListSkeleton() {
  return (
    <Space direction="vertical" style={{ width: '100%' }} size="middle">
      {Array.from({ length: 5 }).map((_, i) => (
        <Card key={i} style={{ border: '1px solid #f0f0f0' }}>
          <Skeleton avatar paragraph={{ rows: 2 }} active />
        </Card>
      ))}
    </Space>
  );
}

// 带头像的详情页骨架 — 精确匹配最终布局
function ProfileSkeleton() {
  return (
    <div style={{ padding: 24 }}>
      <div style={{ display: 'flex', gap: 16, marginBottom: 24 }}>
        <Skeleton.Avatar active size={64} shape="circle" />
        <div style={{ flex: 1 }}>
          <Skeleton.Input active style={{ width: 160, height: 24 }} />
          <Skeleton.Input
            active
            style={{ width: 240, height: 16, marginTop: 8 }}
          />
        </div>
      </div>
      <Skeleton paragraph={{ rows: 4 }} active />
    </div>
  );
}

// 表格骨架
function TableSkeleton() {
  return (
    <div>
      <Skeleton.Input active block style={{ height: 40, marginBottom: 16 }} />
      {Array.from({ length: 5 }).map((_, i) => (
        <Skeleton
          key={i}
          paragraph={{ rows: 1, width: '100%' }}
          title={false}
          active
          style={{ marginBottom: 16 }}
        />
      ))}
    </div>
  );
}

// 按钮提交用 Spinner，不用骨架屏
function SubmitButton({ loading }: { loading: boolean }) {
  return (
    <Button type="primary" loading={loading}>
      提交
    </Button>
  );
}

// 组合使用：多区域按加载状态分别显示
function Dashboard({ data, loading }: { data: any; loading: boolean }) {
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      {loading ? <ListSkeleton /> : <DataList data={data} />}
    </div>
  );
}
```

## shadcn/Tailwind 实现

```tsx
import { cn } from '@/lib/utils';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

// 基础 Skeleton 组件（等同 shadcn/ui Skeleton）
function Skeleton({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn('animate-pulse rounded-md bg-muted', className)}
      {...props}
    />
  );
}

// 列表项骨架 — 模拟最终布局
function ListItemSkeleton() {
  return (
    <div className="flex items-center gap-4 rounded-lg border p-4">
      <Skeleton className="h-10 w-10 shrink-0 rounded-full" />
      <div className="flex-1 space-y-2">
        <Skeleton className="h-4 w-1/3" />
        <Skeleton className="h-3 w-2/3" />
      </div>
      <Skeleton className="h-8 w-20 rounded-md" />
    </div>
  );
}

// 列表骨架
function ListSkeleton({ count = 5 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <ListItemSkeleton key={i} />
      ))}
    </div>
  );
}

// 详情页骨架 — 精确匹配最终布局
function ProfileSkeleton() {
  return (
    <div className="p-6">
      <div className="flex gap-4 mb-6">
        <Skeleton className="h-16 w-16 shrink-0 rounded-full" />
        <div className="flex-1 space-y-2 pt-1">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-4 w-60" />
        </div>
      </div>
      <div className="space-y-3">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-full" />
      </div>
    </div>
  );
}

// 表格骨架
function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="space-y-0">
      {/* 表头 */}
      <div className="flex gap-4 border-b pb-3 mb-3">
        <Skeleton className="h-4 w-1/4" />
        <Skeleton className="h-4 w-1/4" />
        <Skeleton className="h-4 w-1/4" />
        <Skeleton className="h-4 w-1/6" />
      </div>
      {/* 行 */}
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex gap-4 py-3">
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/4" />
          <Skeleton className="h-4 w-1/6" />
        </div>
      ))}
    </div>
  );
}

// 按钮提交用 Spinner — 不用骨架屏
function SubmitButton({ loading }: { loading: boolean }) {
  return (
    <Button disabled={loading}>
      {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
      提交
    </Button>
  );
}
```

## Do's & Don'ts

| Do | Don't |
|-----|------|
| 骨架屏形状和间距匹配最终内容布局 | 随便放几个灰色条就当骨架屏 |
| 内容区域用骨架屏 | 按钮变成骨架屏色块（用 Spinner） |
| 小区域局部刷新用 Spinner | 在小标签/小卡片内放骨架屏（视觉噪音） |
| 使用 `animate-pulse` 给骨架屏加呼吸动画 | 用 `animate-bounce` 或花哨动画 |
| 骨架屏宽度用百分比模拟内容分布 | 所有色块用相同宽度和高度 |
| 多区域分别显示加载状态 | 整页一个巨型骨架屏 |
| 图片占位用与图片同尺寸的圆角矩形 | 图片位置用文字骨架代替 |
| 骨架屏数量与实际数据量接近 | 显示 10 个骨架但实际只有 2 条数据 |