# 详情页模板（shadcn/ui + Tailwind）

> 适用于 React + Tailwind CSS + shadcn/ui 项目的详情展示页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  面包屑: 首页 / 模块名 / XX详情                    │
├─────────────────────────────────────────────────┤
│  ┌─ 顶部信息卡 ────────────────────────────┐    │
│  │  标题                状态Badge           │    │
│  │  编号: XX001  创建人: 张三  时间: 2024-01│    │
│  │                        [编辑]  [删除]    │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ Tabs ──────────────────────────────────┐    │
│  │  [基本信息]  [关联数据]  [操作日志]       │    │
│  ├──────────────────────────────────────────┤    │
│  │  ┌─ 信息网格 ────────────────────────┐  │    │
│  │  │  Label  Value   Label  Value      │  │    │
│  │  │  Label  Value   Label  Value      │  │    │
│  │  └────────────────────────────────────┘  │    │
│  │  ┌─ 关联数据表 ──────────────────────┐  │    │
│  │  │  编号 │ 名称 │ 状态 │ 操作        │  │    │
│  │  └────────────────────────────────────┘  │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| Breadcrumb | 页面层级导航 | 当前项 `text-muted-foreground` |
| Card | 顶部信息卡 / Tab 内容区 | 分区容器 |
| Badge | 状态标签 | variant 颜色区分 |
| Button | 操作按钮 | 编辑 primary / 删除 destructive |
| Tabs / TabsList / TabsContent | 内容分区 | 切换、URL hash 同步 |
| Table | 关联数据列表 | 简洁模式 `size="sm"` |
| Separator | 信息区分隔 | 水平分隔线 |
| Skeleton | 加载态 | 骨架屏 `animate-pulse` |
| AlertDialog | 删除二次确认 | destructive 确认 |
| Tooltip | 操作说明 | hover 提示 |

## 代码骨架

```tsx
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Separator } from '@/components/ui/separator';
import { Skeleton } from '@/components/ui/skeleton';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from '@/components/ui/alert-dialog';

const STATUS_CONFIG: Record<string, { label: string; variant: 'default' | 'secondary' | 'destructive' | 'outline' }> = {
  draft: { label: '草稿', variant: 'secondary' },
  active: { label: '生效', variant: 'default' },
  archived: { label: '归档', variant: 'outline' },
};

function FieldRow({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="space-y-1">
      <dt className="text-sm font-medium text-muted-foreground">{label}</dt>
      <dd className="text-sm">{value || '-'}</dd>
    </div>
  );
}

export default function DetailPage() {
  const { id } = useParams();
  const { data, isLoading } = useQuery({ queryKey: ['detail', id], queryFn: () => api.fetchDetail(id!) });
  const [activeTab, setActiveTab] = useState('basic');

  if (isLoading) {
    return <div className="space-y-4 p-6"><Skeleton className="h-10 w-1/3" /><Skeleton className="h-32" /><Skeleton className="h-64" /></div>;
  }

  return (
    <div className="space-y-6 p-6">
      {/* 顶部信息卡 */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-semibold">{data?.name}</h1>
              <Badge variant={STATUS_CONFIG[data?.status ?? '']?.variant}>{STATUS_CONFIG[data?.status ?? '']?.label}</Badge>
            </div>
            <div className="flex gap-6 text-sm text-muted-foreground">
              <span>编号: {data?.code}</span>
              <span>创建人: {data?.creator}</span>
              <span>创建时间: {data?.createdAt}</span>
            </div>
          </div>
          <div className="flex gap-2">
            <Button onClick={() => router.push(`/edit/${id}`)}>编辑</Button>
            <AlertDialog>
              <AlertDialogTrigger asChild><Button variant="destructive">删除</Button></AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader><AlertDialogTitle>确认删除？删除后不可恢复</AlertDialogTitle></AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>取消</AlertDialogCancel>
                  <AlertDialogAction onClick={() => handleDelete(id!)}>确认删除</AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </div>
        </CardHeader>
      </Card>

      {/* Tab 切换区 */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="basic">基本信息</TabsTrigger>
          <TabsTrigger value="related">关联数据</TabsTrigger>
          <TabsTrigger value="logs">操作日志</TabsTrigger>
        </TabsList>

        <TabsContent value="basic" className="mt-4">
          <Card>
            <CardContent className="grid grid-cols-1 gap-x-8 gap-y-4 p-6 sm:grid-cols-2 md:grid-cols-3">
              <FieldRow label="名称" value={data?.name} />
              <FieldRow label="类型" value={data?.typeName} />
              <FieldRow label="描述" value={data?.description} />
              <FieldRow label="创建时间" value={data?.createdAt} />
              <FieldRow label="更新时间" value={data?.updatedAt} />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="related" className="mt-4">
          {data?.relatedList?.length ? (
            <Card>
              <Table>
                <TableHeader><TableRow><TableHead>编号</TableHead><TableHead>名称</TableHead><TableHead>状态</TableHead></TableRow></TableHeader>
                <TableBody>
                  {data.relatedList.map(item => (
                    <TableRow key={item.id}><TableCell>{item.id}</TableCell><TableCell>{item.name}</TableCell><TableCell><Badge variant={STATUS_CONFIG[item.status]?.variant}>{item.statusLabel}</Badge></TableCell></TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          ) : (
            <Card><CardContent className="flex flex-col items-center justify-center py-12"><p className="text-muted-foreground">暂无关联数据</p><Button variant="outline" className="mt-4">去添加</Button></CardContent></Card>
          )}
        </TabsContent>

        <TabsContent value="logs" className="mt-4">
          <OpLogs entityId={id!} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
```

## Do's & Don'ts

### Do

- **顶部卡片放核心信息**：标题 + 状态 + 元数据，用户无需滚动即知全貌
- **Skeleton 骨架屏**：`animate-pulse` 占位，比全屏 Spinner 体验好
- **FieldRow 复用组件**：键值对展示抽成组件，统一 label/value 样式
- **空值显示 `-`**：`value || '-'` 处理 null/undefined
- **Badge variant 语义化**：`destructive` 停用 / `default` 启用 / `secondary` 草稿
- **关联数据分页**：关联 Table 数据多时必须分页，不能全量渲染
- **URL hash 同步 Tab**：`onValueChange` 更新 hash，刷新保持 Tab 状态

### Don't

- **不要在 Tab 内嵌 Tab**：层级过深，改用锚点导航或折叠面板
- **不要一次性加载所有 Tab 数据**：非当前 Tab 数据按需请求（lazy load）
- **不要平铺超过 10 个字段**：分组用 Card 或 Separator 分隔
- **不要省略删除二次确认**：AlertDialog 是必须的，不能直接调接口
- **不要把所有操作按钮放信息区**：超过 3 个按钮收进 DropdownMenu
- **不要用 `<p>` 或纯文字做键值对**：用 `dl/dt/dd` 语义标签或 FieldRow 组件