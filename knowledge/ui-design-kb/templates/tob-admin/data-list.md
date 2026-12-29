# 数据列表页模板（Ant Design v5）

> 适用于 Bigfish/Umi + Ant Design v5 + tech-ui 项目的数据列表页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  页面标题                        [+ 新增] [导出] │
├─────────────────────────────────────────────────┤
│  ┌─ 搜索筛选栏 ────────────────────────────┐    │
│  │  关键词  │  类型▼  │  日期范围  │ [查询] [重置] │
│  └──────────────────────────────────────────┘    │
│  ┌─ 批量操作栏（选中时出现）───────────────┐    │
│  │  已选 N 项  [批量删除]  [批量导出]  [取消]│    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 表格 ──────────────────────────────────┐    │
│  │  □ │ 编号 │ 名称  │ 类型▼ │ 状态 │ 操作  │    │
│  │  □ │  001 │ XX   │ A     │ 启用 │ 编辑  │    │
│  │  □ │  002 │ YY   │ B     │ 停用 │ 编辑  │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 分页 ──────────────────────────────────┐    │
│  │         共 100 条  < 1 2 3 4 5 >  每页▼  │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 空状态（无数据时）────────────────────┐    │
│  │          📭 暂无数据                    │    │
│  │          [新增第一条]                   │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| ProTable / Table | 数据表格 | 排序/筛选/选中/加载中/空状态 |
| Input / Input.Search | 关键词搜索 | 输入/聚焦/清空 |
| Select | 下拉筛选 | 单选/多选/远程搜索 |
| DatePicker.RangePicker | 日期范围 | 限制可选范围 |
| Button | 操作按钮 | 主按钮/危险按钮/loading |
| Space | 按钮间距 | — |
| Popconfirm | 危险操作二次确认 | 删除前弹出确认 |
| Tag / Badge | 状态展示 | 不同颜色区分状态 |
| Pagination | 分页 | 页码切换/每页条数切换 |
| Alert | 批量操作提示栏 | 选中行后出现 |
| Empty | 空状态 | 含操作 CTA 按钮 |
| Tooltip | 操作说明 | hover 显示 |

## 代码骨架

```tsx
import { PageContainer } from '@ant-design/pro-components';
import ProTable, { type ActionType, type ProColumns } from '@ant-design/pro-table';
import { Button, Space, Popconfirm, Tag, Alert, Empty, message } from 'antd';
import { PlusOutlined } from '@ant-design/icons';

const STATUS_MAP: Record<string, { text: string; color: string }> = {
  active: { text: '启用', color: 'green' },
  inactive: { text: '停用', color: 'red' },
};

const columns: ProColumns<API.ListItem>[] = [
  { title: '编号', dataIndex: 'id', width: 80, sorter: true },
  { title: '名称', dataIndex: 'name', ellipsis: true },
  { title: '类型', dataIndex: 'type', valueType: 'select', valueEnum: TYPE_ENUM },
  {
    title: '状态', dataIndex: 'status', valueType: 'select', valueEnum: STATUS_ENUM,
    render: (_, record) => <Tag color={STATUS_MAP[record.status]?.color}>{STATUS_MAP[record.status]?.text}</Tag>,
  },
  {
    title: '操作', valueType: 'option', width: 160, fixed: 'right',
    render: (_, record) => (
      <Space>
        <a onClick={() => handleEdit(record)}>编辑</a>
        <Popconfirm title="确认删除？" onConfirm={() => handleDelete(record.id)}>
          <a style={{ color: '#ff4d4f' }}>删除</a>
        </Popconfirm>
      </Space>
    ),
  },
];

export default function DataListPage() {
  const actionRef = useRef<ActionType>();
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([]);

  return (
    <PageContainer title="XX管理">
      <ProTable<API.ListItem>
        columns={columns}
        actionRef={actionRef}
        rowKey="id"
        request={async (params, sort, filter) => {
          const { data, success, total } = await api.fetchList({ ...params, ...sort, ...filter });
          return { data, success, total };
        }}
        rowSelection={{ selectedRowKeys, onChange: setSelectedRowKeys }}
        search={{ labelWidth: 'auto', defaultCollapsed: false }}
        toolBarRender={() => [
          <Button key="add" type="primary" icon={<PlusOutlined />} onClick={handleAdd}>新增</Button>,
        ]}
        pagination={{ defaultPageSize: 20, showSizeChanger: true, showQuickJumper: true, showTotal: (t) => `共 ${t} 条` }}
        locale={{ emptyText: <Empty description="暂无数据"><Button type="primary" onClick={handleAdd}>新增第一条</Button></Empty> }}
      />

      {/* 批量操作栏 */}
      {selectedRowKeys.length > 0 && (
        <Alert
          style={{ marginBottom: 16 }}
          message={<Space>已选 {selectedRowKeys.length} 项
            <Button size="small" onClick={() => setSelectedRowKeys([])}>取消选择</Button>
            <Popconfirm title="确认批量删除？" onConfirm={() => handleBatchDelete(selectedRowKeys)}>
              <Button size="small" danger>批量删除</Button>
            </Popconfirm>
          </Space>}
          type="info" showIcon
        />
      )}
    </PageContainer>
  );
}
```

## Do's & Don'ts

### Do

- **用 ProTable 的 `request`**：声明式请求数据，自动管理 loading/pagination
- **搜索栏可折叠**：超过 3 个筛选项设置 `search.defaultCollapsed: true`
- **批量操作用 Alert**：选中行时显示操作栏，`onChange` 管理 selectedRowKeys
- **空状态带 CTA**：`locale.emptyText` 放 `<Empty>` + 引导按钮
- **危险操作加 Popconfirm**：删除、停用等不可逆操作必须二次确认
- **表格列宽固定**：操作列 `fixed: 'right'`，编号/状态列设 `width`

### Don't

- **不要手动管理分页**：ProTable 内置分页，不需要自己写 `setCurrentPage`
- **不要混用前端分页和接口分页**：数据量大时必须走接口分页
- **不要在搜索栏放超过 6 个筛选项**：用折叠或高级搜索代替
- **不要省略 `rowKey`**：缺少 rowKey 会导致选中状态错乱
- **不要在操作列放超过 3 个按钮**：用 Dropdown + Menu 收纳更多操作
- **不要忘记 `showTotal`**：用户需要知道总数据量