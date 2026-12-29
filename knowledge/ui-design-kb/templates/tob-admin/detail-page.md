# 详情页模板（Ant Design v5）

> 适用于 Bigfish/Umi + Ant Design v5 + tech-ui 项目的详情展示页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  面包屑: 首页 > 模块名 > XX详情                    │
├─────────────────────────────────────────────────┤
│  ┌─ 顶部信息卡 ────────────────────────────┐    │
│  │  标题          状态Tag    [编辑] [删除]  │    │
│  │  编号: XX001  创建人: 张三  时间: 2024-01│    │
│  └──────────────────────────────────────────┘    │
│  ┌─ Tabs ──────────────────────────────────┐    │
│  │  [基本信息]  [关联数据]  [操作日志]       │    │
│  ├──────────────────────────────────────────┤    │
│  │  ┌─ Descriptions ─────────────────────┐  │    │
│  │  │  字段1:  值1    字段2:  值2         │  │    │
│  │  │  字段3:  值3    字段4:  值4         │  │    │
│  │  └────────────────────────────────────┘  │    │
│  │  ┌─ 关联数据 Table ──────────────────┐  │    │
│  │  │  编号 │ 名称 │ 状态 │ 操作        │  │    │
│  │  └────────────────────────────────────┘  │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| Breadcrumb | 页面层级导航 | 默认态 |
| Card | 顶部信息卡片 | 无交互，展示用 |
| Tag / Badge | 状态标签 | 颜色区分状态 |
| Button | 操作按钮 | 编辑/删除/返回 |
| Descriptions | 键值对信息展示 | 2列/3列布局自适应 |
| Tabs | 内容分区 | 切换/滚动（标签多时） |
| Table | 关联数据列表 | 排序/分页 |
| Popconfirm | 删除确认 | 点击后弹出 |
| Skeleton | 加载态骨架屏 | 数据加载中 |
| Empty | Tab 下无数据 | 含引导 CTA |

## 代码骨架

```tsx
import { PageContainer } from '@ant-design/pro-components';
import { Card, Descriptions, Tabs, Tag, Button, Space, Popconfirm, Table, Skeleton, Empty, message } from 'antd';

const STATUS_CONFIG: Record<string, { text: string; color: string }> = {
  draft: { text: '草稿', color: 'default' },
  active: { text: '生效', color: 'green' },
  archived: { text: '归档', color: 'orange' },
};

export default function DetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data, loading } = useRequest(() => api.fetchDetail(id!));

  if (loading) return <Skeleton active paragraph={{ rows: 8 }} />;

  return (
    <PageContainer
      breadcrumb={{ routes: BREADCRUMB_ROUTES }}
      title={<Space><span>{data?.name}</span>{data && <Tag color={STATUS_CONFIG[data.status]?.color}>{STATUS_CONFIG[data.status]?.text}</Tag>}</Space>}
      extra={[
        <Button key="edit" type="primary" onClick={() => history.push(`/edit/${id}`)}>编辑</Button>,
        <Popconfirm key="del" title="确认删除？删除后不可恢复" onConfirm={handleDelete}>
          <Button danger>删除</Button>
        </Popconfirm>,
      ]}
    >
      {/* 顶部概要信息 */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Descriptions column={4} size="small">
          <Descriptions.Item label="编号">{data?.code}</Descriptions.Item>
          <Descriptions.Item label="创建人">{data?.creator}</Descriptions.Item>
          <Descriptions.Item label="创建时间">{data?.createdAt}</Descriptions.Item>
          <Descriptions.Item label="更新时间">{data?.updatedAt}</Descriptions.Item>
        </Descriptions>
      </Card>

      {/* Tab 切换区 */}
      <Card>
        <Tabs
          defaultActiveKey="basic"
          items={[
            {
              key: 'basic',
              label: '基本信息',
              children: (
                <Descriptions column={{ xs: 1, sm: 2, md: 3 }} bordered>
                  <Descriptions.Item label="名称">{data?.name}</Descriptions.Item>
                  <Descriptions.Item label="类型">{data?.typeName}</Descriptions.Item>
                  <Descriptions.Item label="描述" span={3}>{data?.description || '-'}</Descriptions.Item>
                </Descriptions>
              ),
            },
            {
              key: 'related',
              label: '关联数据',
              children: data?.relatedList?.length ? (
                <Table<API.RelatedItem>
                  rowKey="id" size="small"
                  dataSource={data.relatedList}
                  columns={RELATED_COLUMNS}
                  pagination={{ pageSize: 10 }}
                />
              ) : (
                <Empty description="暂无关联数据" />
              ),
            },
            {
              key: 'logs',
              label: '操作日志',
              children: <OpLogs entityId={id} />,  // 独立组件
            },
          ]}
        />
      </Card>
    </PageContainer>
  );
}
```

## Do's & Don'ts

### Do

- **顶部卡片放核心信息**：标题、状态、编号、创建人，让用户一眼抓住重点
- **状态用彩色 Tag**：不同状态不同颜色，视觉区分一目了然
- **Descriptions 响应式列数**：`column={{ xs: 1, sm: 2, md: 3 }}` 适配窄屏
- **加载态用 Skeleton**：不要用空白页或全屏 Spin，骨架屏体验更好
- **空值显示 `-`**：`data?.field || '-'`，不要显示 blank 或 undefined
- **长描述 span 占满**：`span={3}` 让长文本字段占整行

### Don't

- **不要在 Tab 里套 Tab**：层级过深，用锚点或折叠面板代替
- **不要把所有字段平铺**：超过 10 个字段必须分区（Tab 或 Card）
- **不要省略加载态**：数据未返回时页面闪烁，Skeleton 是必须的
- **不要把关联数据不加限制地全量展示**：关联 Table 必须分页
- **不要在标题区放太多按钮**：顶部操作按钮最多 3 个，多余收入 Dropdown
- **不要删除操作不加确认**：`Popconfirm` 是最低要求，重要数据可加输入确认