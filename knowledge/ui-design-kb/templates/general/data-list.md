# 数据列表页模板（shadcn/ui + Tailwind）

> 适用于 React + Tailwind CSS + shadcn/ui 项目的数据列表页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  页面标题                        [+ 新增] [导出] │
├─────────────────────────────────────────────────┤
│  ┌─ 搜索筛选栏 ────────────────────────────┐    │
│  │  🔍搜索   类型▼   日期范围   [查询] [重置]│    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 批量操作栏（选中时出现）───────────────┐    │
│  │  已选 N 项  [批量删除]  [取消选择]       │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 表格 ──────────────────────────────────┐    │
│  │  □ │ 编号 │ 名称  │ 类型 │ 状态 │ 操作  │    │
│  │  □ │  001 │ XX   │ A    │ 🟢   │ 编辑  │    │
│  │  □ │  002 │ YY   │ B    │ 🔴   │ 编辑  │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 分页 ──────────────────────────────────┐    │
│  │       共 100 条  < 1 2 3 >  每页 20 条   │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 空状态（无数据时）────────────────────┐    │
│  │         📭 暂无数据                     │    │
│  │         [新增第一条]                    │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| Input | 搜索框 | `/` 快捷聚焦，clearable |
| Select | 下拉筛选 | 单选/多选 |
| Button | 操作按钮 | variant 切换主次/危险 |
| Table / TableRow / TableCell | 数据表格 | 表头固定、列对齐 |
| Checkbox | 行选择 | 全选/单选/indeterminate |
| Badge | 状态标签 | variant 颜色区分 |
| DropdownMenu | 操作菜单 | 编辑/删除/更多 |
| AlertDialog | 删除确认弹窗 | destructive 操作必须 |
| Pagination (自定义) | 分页控件 | 页码/每页数/总数 |
| Alert | 批量操作提示 | 选中行后出现 |

## 代码骨架

```tsx
'use client';
import { useState, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Checkbox } from '@/components/ui/checkbox';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

const STATUS_VARIANT: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
  active: 'default', inactive: 'destructive', draft: 'secondary',
};

export default function DataListPage() {
  const [filters, setFilters] = useState({ keyword: '', type: 'all' });
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [page, setPage] = useState(1);
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);
  const { data, isLoading } = useQuery({ queryKey: ['items', filters, page], queryFn: () => api.fetchList({ ...filters, page }) });

  const toggleSelect = (id: string) => {
    setSelectedIds(prev => { const next = new Set(prev); next.has(id) ? next.delete(id) : next.add(id); return next; });
  };
  const toggleAll = () => setSelectedIds(prev =>
    prev.size === data?.list.length ? new Set() : new Set(data?.list.map(i => i.id) ?? [])
  );

  return (
    <div className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">XX管理</h1>
        <Button onClick={() => router.push('/create')}><Plus className="mr-2 h-4 w-4" />新增</Button>
      </div>

      {/* 搜索筛选栏 */}
      <Card>
        <CardContent className="flex flex-wrap items-end gap-4 pt-6">
          <Input placeholder="搜索关键词..." className="w-60" value={filters.keyword} onChange={e => setFilters(f => ({ ...f, keyword: e.target.value }))} />
          <Select value={filters.type} onValueChange={v => setFilters(f => ({ ...f, type: v }))}>
            <SelectTrigger className="w-40"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="all">全部类型</SelectItem>{/* ... */}</SelectContent>
          </Select>
          <Button onClick={() => setPage(1)}>查询</Button>
          <Button variant="outline" onClick={() => setFilters({ keyword: '', type: 'all' })}>重置</Button>
        </CardContent>
      </Card>

      {/* 批量操作栏 */}
      {selectedIds.size > 0 && (
        <Alert>
          <AlertDescription className="flex items-center gap-3">
            已选 {selectedIds.size} 项
            <Button variant="outline" size="sm" onClick={() => setSelectedIds(new Set())}>取消选择</Button>
            <Button variant="destructive" size="sm" onClick={handleBatchDelete}>批量删除</Button>
          </AlertDescription>
        </Alert>
      )}

      {/* 表格 */}
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12"><Checkbox checked={selectedIds.size === data?.list.length && (data?.list.length ?? 0) > 0} onCheckedChange={toggleAll} /></TableHead>
              <TableHead>编号</TableHead><TableHead>名称</TableHead><TableHead>类型</TableHead><TableHead>状态</TableHead><TableHead className="text-right">操作</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data?.list.map(item => (
              <TableRow key={item.id} data-state={selectedIds.has(item.id) ? 'selected' : undefined}>
                <TableCell><Checkbox checked={selectedIds.has(item.id)} onCheckedChange={() => toggleSelect(item.id)} /></TableCell>
                <TableCell>{item.id}</TableCell><TableCell>{item.name}</TableCell><TableCell>{item.typeName}</TableCell>
                <TableCell><Badge variant={STATUS_VARIANT[item.status]}>{item.statusLabel}</Badge></TableCell>
                <TableCell className="text-right">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild><Button variant="ghost" size="icon"><MoreHorizontal className="h-4 w-4" /></Button></DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => router.push(`/edit/${item.id}`)}>编辑</DropdownMenuItem>
                      <DropdownMenuItem className="text-destructive" onClick={() => setDeleteTarget(item.id)}>删除</DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>

      {/* 删除确认 */}
      <AlertDialog open={!!deleteTarget} onOpenChange={() => setDeleteTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader><AlertDialogTitle>确认删除？</AlertDialogTitle></AlertDialogHeader>
          <AlertDialogFooter><AlertDialogCancel>取消</AlertDialogCancel><AlertDialogAction onClick={() => handleDelete(deleteTarget!)}>确认</AlertDialogAction></AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
```

## Do's & Don'ts

### Do

- **URL 同步筛选态**：filters 和 page 放 URL query，刷新不丢状态
- **查询按钮触发搜索**：非实时搜索场景不要 onChange 就请求
- **批量选中用 Set**：`Set<string>` 管理 selectedIds，增删 O(1)
- **操作列用 DropdownMenu**：超过 2 个操作收纳到下拉菜单
- **删除用 AlertDialog**：shadcn 无 Popconfirm，AlertDialog 是等价方案
- **Badge variant 区分状态**：`destructive` / `secondary` / `default` 对应不同语义

### Don't

- **不要前端分页大数据量**：超 100 条必须接口分页，`useQuery` 管 loading
- **不要省略 loading 态**：Table 加载时至少显示 skeleton 行
- **不要用 `<a>` 做操作按钮**：编辑/删除是动作不是导航，用 `<Button variant="link">`
- **不要 inline 写大量逻辑**：`toggleSelect`、`toggleAll` 抽成函数
- **不要把搜索栏和表格耦合**：筛选区和表格区各自独立 Card，方便维护
- **不要忘记空状态**：`data?.list.length === 0` 时展示 Empty + CTA