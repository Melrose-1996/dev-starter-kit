# 空状态设计模式

## 模式描述

空状态（Empty State）是页面或组件在没有数据可展示时显示的占位界面。它不是一个"错误"，而是一种**引导用户从零到有的过渡态**。好的空状态能把"什么都没有"变成"从这里开始"。

**何时显示：**
- 首次加载无数据 — 用户尚未创建任何内容
- 搜索无结果 — 关键词未匹配到任何条目
- 筛选无匹配 — 当前筛选条件过滤掉了所有数据

**核心结构：** 插图/图标 + 标题 + 描述 + 操作 CTA

## 适用场景

| 场景 | 空状态类型 | 优先操作 |
|------|-----------|---------|
| 新用户首次进入 | 首次引导型 | 创建/导入第一条数据 |
| 搜索无结果 | 搜索无果型 | 清除搜索/调整关键词 |
| 筛选无匹配 | 筛选无果型 | 重置筛选条件 |
| 列表被清空 | 数据清空型 | 重新添加数据 |
| 无访问权限 | 权限受限型 | 申请权限/联系管理员 |

**关键区分：** "无数据"和"无权限"是两种完全不同的空状态，绝不能用同一个界面：

- **无数据**：温暖引导，鼓励创建（"还没有任何项目，点击创建第一个"）
- **无权限**：说明原因，提供出路（"你没有该页面的访问权限，请联系管理员"）

## Ant Design 实现

```tsx
import { Empty, Button, Result } from 'antd';
import { PlusOutlined, SearchOutlined } from '@ant-design/icons';

// 无数据空状态
function NoDataEmpty({ onCreate }: { onCreate: () => void }) {
  return (
    <Empty
      image={Empty.PRESENTED_IMAGE_SIMPLE}
      description={
        <span>
          <p style={{ fontSize: 16, color: '#000000d9' }}>暂无项目</p>
          <p style={{ color: '#00000073' }}>创建你的第一个项目开始使用</p>
        </span>
      }
    >
      <Button type="primary" icon={<PlusOutlined />} onClick={onCreate}>
        创建项目
      </Button>
    </Empty>
  );
}

// 搜索无结果
function SearchEmpty({ onClear }: { onClear: () => void }) {
  return (
    <Empty
      image={Empty.PRESENTED_IMAGE_SIMPLE}
      description="未找到匹配的结果"
    >
      <Button icon={<SearchOutlined />} onClick={onClear}>
        清除搜索条件
      </Button>
    </Empty>
  );
}

// 无权限空状态 — 使用 Result 而非 Empty
function NoPermission() {
  return (
    <Result
      status="403"
      title="无访问权限"
      subTitle="你没有该页面的访问权限，请联系管理员开通"
      extra={<Button type="primary">联系管理员</Button>}
    />
  );
}
```

## shadcn/Tailwind 实现

```tsx
import { Button } from '@/components/ui/button';
import { Inbox, Search, ShieldX, FileQuestion } from 'lucide-react';

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: { label: string; onClick: () => void };
}

function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-center">
      <div className="text-muted-foreground mb-4">
        {icon ?? <Inbox className="h-12 w-12" strokeWidth={1} />}
      </div>
      <h3 className="text-lg font-medium">{title}</h3>
      {description && (
        <p className="mt-1 text-sm text-muted-foreground max-w-sm">
          {description}
        </p>
      )}
      {action && (
        <Button className="mt-4" onClick={action.onClick}>
          {action.label}
        </Button>
      )}
    </div>
  );
}

// 使用示例
function NoDataPage({ onCreate }: { onCreate: () => void }) {
  return (
    <EmptyState
      icon={<Inbox className="h-12 w-12" strokeWidth={1} />}
      title="暂无项目"
      description="创建你的第一个项目开始使用"
      action={{ label: '创建项目', onClick: onCreate }}
    />
  );
}

function SearchNoResult({ onClear }: { onClear: () => void }) {
  return (
    <EmptyState
      icon={<FileQuestion className="h-12 w-12" strokeWidth={1} />}
      title="未找到匹配结果"
      description="试试调整关键词或清除筛选条件"
      action={{ label: '清除搜索', onClick: onClear }}
    />
  );
}

function NoPermission() {
  return (
    <EmptyState
      icon={<ShieldX className="h-12 w-12" strokeWidth={1} />}
      title="无访问权限"
      description="你没有该页面的访问权限，请联系管理员开通"
    />
  );
}
```

## Do's & Don'ts

| Do | Don't |
|----|-------|
| 始终提供明确的下一步操作 CTA | 只显示"暂无数据"而没有引导 |
| 区分"无数据"与"无权限"两种状态 | 用同一个空状态图应付所有场景 |
| 搜索无结果时保留搜索关键词，方便用户修改 | 搜索无结果后清空搜索框 |
| 空状态插图/图标与品牌风格一致 | 使用过于复杂或花哨的插图分散注意力 |
| 筛选无匹配时提供"重置筛选"快捷操作 | 让用户手动逐个清除筛选条件 |
| 首次引导型空状态用温暖语气鼓励操作 | 用冷冰冰的技术术语（"数据集为空"） |
| 空状态占位区域与最终内容区域对齐 | 空状态和有数据时布局差异过大 |
| 大面积空状态使用插图，小区域用简化图标 | 在小卡片/小区域内放大插图 |