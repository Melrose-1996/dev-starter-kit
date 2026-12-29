# 表单页模板（Ant Design v5）

> 适用于 Bigfish/Umi + Ant Design v5 + tech-ui 项目的新增/编辑表单页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  面包屑: 首页 > 模块名 > 新增XX                     │
├─────────────────────────────────────────────────┤
│  页面标题                         [返回] [提交]   │
├─────────────────────────────────────────────────┤
│  ┌─ 基础信息 Card ──────────────────────────┐    │
│  │  字段1    字段2    字段3                  │    │
│  │  字段4    字段5    字段6                  │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 详细信息 Card ─────────────────────────┐    │
│  │  长文本                                   │    │
│  │  上传组件                                 │    │
│  └──────────────────────────────────────────┘    │
│  ┌─ 动态列表 Card ─────────────────────────┐    │
│  │  Form.List 行  [删除]                    │    │
│  │  Form.List 行  [删除]                    │    │
│  │                [+ 添加]                   │    │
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
| Breadcrumb | 页面层级导航 | 默认态，可点击跳转 |
| PageHeader / Flex | 标题 + 操作按钮区 | 标题左对齐，按钮右对齐 |
| ProForm / Form | 表单容器 | validateTrigger: `onBlur` |
| ProFormText / Input | 文本输入 | 默认/聚焦/错误/禁用 |
| ProFormSelect / Select | 下拉选择 | 支持搜索/远程加载 |
| ProFormDatePicker | 日期选择 | 禁用未来日期等约束 |
| ProFormTextArea | 长文本 | 限制字数 + 显示计数 |
| Form.List | 动态增删行 | 添加/删除/最少1行 |
| Card + Divider | 分区表单 | 标题使用 Card.title |
| Space / Button | 底部操作 | 主按钮 loading + disabled |
| Affix | 底部操作栏固定 | 滚动时保持可见 |

## 代码骨架

```tsx
import { PageContainer } from '@ant-design/pro-components';
import { ProForm, ProFormText, ProFormSelect, ProFormTextArea } from '@ant-design/pro-components';
import { Card, Form, Button, Space, Affix, message } from 'antd';

const FIELD_RULES = {
  required: (label: string) => [{ required: true, message: `请输入${label}` }],
  name: [{ required: true, message: '请输入名称' }, { max: 50, message: '不超过50字' }],
};

export default function FormPage() {
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  const onFinish = async (values: API.FormData) => {
    setSubmitting(true);
    try {
      await api.createItem(values);
      message.success('创建成功');
      history.back();
    } finally {
      setSubmitting(false);  // 不 catch：ProForm 已处理
    }
  };

  return (
    <PageContainer
      breadcrumb={{ routes: BREADCRUMB_ROUTES }}
      title="新增XX"
      extra={[
        <Button key="back" onClick={() => history.back()}>返回</Button>,
        <Button key="submit" type="primary" loading={submitting} onClick={() => form.submit()}>提交</Button>,
      ]}
    >
      <ProForm form={form} onFinish={onFinish} validateTrigger="onBlur" submitter={false}>
        <Card title="基础信息" style={{ marginBottom: 24 }}>
          <ProFormText name="name" label="名称" rules={FIELD_RULES.name} />
          <ProFormSelect name="type" label="类型" rules={FIELD_RULES.required('类型')}
            request={async () => fetchTypeOptions()} />
        </Card>

        <Card title="动态列表" style={{ marginBottom: 24 }}>
          <Form.List name="items" initialValue={[{}]}>
            {(fields, { add, remove }) => (
              <>
                {fields.map(({ key, name, ...restField }) => (
                  <Space key={key} align="baseline">
                    <ProFormText {...restField} name={[name, 'value']} label={`第${name + 1}项`} />
                    <Button danger onClick={() => fields.length > 1 && remove(name)}>删除</Button>
                  </Space>
                ))}
                <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>添加</Button>
              </>
            )}
          </Form.List>
        </Card>
      </ProForm>

      {/* 固定底部操作栏 */}
      <Affix offsetBottom={0}>
        <div style={{ background: '#fff', padding: '12px 24px', borderTop: '1px solid #f0f0f0', textAlign: 'right' }}>
          <Space>
            <Button onClick={() => history.back()}>取消</Button>
            <Button type="primary" loading={submitting} disabled={submitting} onClick={() => form.submit()}>保存</Button>
          </Space>
        </div>
      </Affix>
    </PageContainer>
  );
}
```

## Do's & Don'ts

### Do

- **blur 时校验**：`validateTrigger="onBlur"`，避免用户还没输完就报红
- **提交防重复**：`loading={submitting}` + `disabled={submitting}`，按钮双重保护
- **分区表单**：用 `Card` + `title` 划分逻辑区域，每区不超过 6 个字段
- **动态列表守卫**：`Form.List` 最少保留 1 行，删除前判断 `fields.length > 1`
- **取消确认**：表单有修改时返回前弹 `Modal.confirm`，防止误丢数据
- **编辑态回填**：编辑页面用 `form.setFieldsValue(initialValues)` 回填，而非 defaultValues

### Don't

- **不要用 `onChange` 实时校验**：输入过程就飘红会打断用户
- **不要省略 loading 状态**：网络请求期间按钮无反馈会导致重复提交
- **不要在同一行放超过 3 个表单项**：窄屏下挤压严重
- **不要把底部操作栏放在页面流中**：长表单看不到操作按钮，必须 `Affix` 固定
- **不要在 Form.List 删除时直接 splice**：必须用 `remove(name)` 由 Form 管理状态
- **不要在提交回调里忘记 `finally`**：`setSubmitting(false)` 必须在 finally 中，否则异常时按钮永远 loading