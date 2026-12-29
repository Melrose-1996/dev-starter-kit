# 确认弹窗设计模式

## 模式描述

确认弹窗（Confirmation Dialog）用于在执行不可逆或高风险操作前，要求用户明确确认意图。它是防止误操作的最后一道防线，而非日常交互的常规手段。

**何时需要确认弹窗：**

| 操作类型 | 是否需要确认 | 示例 |
|---------|-------------|------|
| 删除数据 | **必须** | 删除项目、删除用户 |
| 不可逆操作 | **必须** | 发布上线、合并分支、重置配置 |
| 批量操作 | **必须** | 批量删除、批量导出 |
| 覆盖已有数据 | **必须** | 覆盖导入、替换文件 |
| 常规保存 | 不需要 | 保存表单、修改设置 |
| 可逆操作 | 不需要 | 切换标签页、添加草稿 |

**弹窗结构：** 标题 + 描述 + 危险操作高亮 + 取消/确认按钮

**按钮顺序约定：** 取消在左，确认在右（Ant Design 和 shadcn 默认一致，符合用户从左到右阅读习惯）

**防误触级别：**

1. **普通确认** — 二次确认弹窗，确认按钮用 destructive 样式
2. **输入确认** — 要求用户输入特定文字（如"DELETE"），极危险操作才用
3. **延迟确认** — 确认按钮倒计时 3 秒后才可点击

## 适用场景

- 删除操作（单条/批量）
- 不可逆的数据变更
- 发布/部署等高风险操作
- 权限变更
- 资源释放/销毁

## Ant Design 实现

```tsx
import { Modal, Popconfirm, Input, Typography } from 'antd';
import { ExclamationCircleFilled, DeleteOutlined } from '@ant-design/icons';
import { useState } from 'react';

const { Text } = Typography;
const { confirm } = Modal;

// 1. 普通确认弹窗 — 删除单条
function DeleteItem({ itemName, onConfirm }: {
  itemName: string;
  onConfirm: () => void;
}) {
  return (
    <Popconfirm
      title="确认删除"
      description={`确定要删除「${itemName}」吗？此操作不可撤销。`}
      onConfirm={onConfirm}
      okText="删除"
      cancelText="取消"
      okButtonProps={{ danger: true }}
    >
      <a className="text-red-500"><DeleteOutlined /> 删除</a>
    </Popconfirm>
  );
}

// 2. 危险操作确认弹窗 — Modal.confirm
function showDeleteConfirm(name: string, onOk: () => void) {
  confirm({
    title: '确认删除',
    icon: <ExclamationCircleFilled />,
    content: `确定要删除「${name}」吗？删除后数据将无法恢复。`,
    okText: '确认删除',
    okType: 'danger',
    cancelText: '取消',
    onOk,
  });
}

// 3. 批量删除确认
function showBatchDeleteConfirm(count: number, onOk: () => void) {
  confirm({
    title: '批量删除确认',
    icon: <ExclamationCircleFilled />,
    content: `你选中了 ${count} 条数据，删除后无法恢复。确定继续？`,
    okText: `删除 ${count} 条`,
    okType: 'danger',
    cancelText: '取消',
    onOk,
  });
}

// 4. 输入确认 — 极危险操作
function DeleteWithInputModal({ open, onClose, onConfirm, target }: {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  target: string;
}) {
  const [confirmValue, setConfirmValue] = useState('');
  const isValid = confirmValue === 'DELETE';

  return (
    <Modal
      open={open}
      onCancel={onClose}
      title="危险操作：永久删除"
      footer={[
        <button key="cancel" onClick={onClose}>取消</button>,
        <button
          key="confirm"
          disabled={!isValid}
          onClick={() => { onConfirm(); setConfirmValue(''); }}
          className="bg-red-500 text-white px-4 py-1 rounded disabled:opacity-50 disabled:cursor-not-allowed"
        >
          确认删除
        </button>,
      ]}
    >
      <p>即将永久删除「{target}」，此操作<strong>不可恢复</strong>。</p>
      <p style={{ marginTop: 12 }}>
        请输入 <Text keyboard>DELETE</Text> 确认操作：
      </p>
      <Input
        placeholder="输入 DELETE"
        value={confirmValue}
        onChange={(e) => setConfirmValue(e.target.value)}
        style={{ marginTop: 8 }}
      />
    </Modal>
  );
}
```

## shadcn/Tailwind 实现

```tsx
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Trash2 } from 'lucide-react';
import { useState } from 'react';

// 1. 普通确认弹窗 — 删除单条
function DeleteItem({ itemName, onConfirm }: {
  itemName: string;
  onConfirm: () => void;
}) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="ghost" size="sm" className="text-destructive">
          <Trash2 className="mr-1 h-4 w-4" />
          删除
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>确认删除</AlertDialogTitle>
          <AlertDialogDescription>
            确定要删除「{itemName}」吗？此操作不可撤销。
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>取消</AlertDialogCancel>
          <AlertDialogAction
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            onClick={onConfirm}
          >
            删除
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

// 2. 批量删除确认
function BatchDeleteConfirm({ count, onConfirm }: {
  count: number;
  onConfirm: () => void;
}) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="destructive" size="sm">
          批量删除
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>批量删除确认</AlertDialogTitle>
          <AlertDialogDescription>
            你选中了 {count} 条数据，删除后无法恢复。确定继续？
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>取消</AlertDialogCancel>
          <AlertDialogAction
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            onClick={onConfirm}
          >
            删除 {count} 条
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

// 3. 输入确认 — 极危险操作
function DeleteWithInputDialog({ open, onClose, onConfirm, target }: {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  target: string;
}) {
  const [confirmValue, setConfirmValue] = useState('');
  const isValid = confirmValue === 'DELETE';

  return (
    <AlertDialog open={open} onOpenChange={(v) => !v && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>危险操作：永久删除</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div>
              <p>即将永久删除「{target}」，此操作<strong>不可恢复</strong>。</p>
              <p className="mt-3">
                请输入 <code className="rounded bg-muted px-1.5 py-0.5 text-sm font-mono">DELETE</code> 确认操作：
              </p>
              <Input
                placeholder="输入 DELETE"
                value={confirmValue}
                onChange={(e) => setConfirmValue(e.target.value)}
                className="mt-2"
              />
            </div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>取消</AlertDialogCancel>
          <AlertDialogAction
            disabled={!isValid}
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90 disabled:opacity-50"
            onClick={() => { onConfirm(); setConfirmValue(''); }}
          >
            确认删除
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
```

## Do's & Don'ts

| Do | Don't |
|-----|------|
| 不可逆操作必须弹出确认弹窗 | 删除操作直接执行，不给确认机会 |
| 危险操作确认按钮用红色/destructive variant | 危险操作和普通操作用一样颜色的按钮 |
| 按钮顺序：取消在左，确认在右 | 确认按钮放在左边（与用户习惯相反） |
| 极危险操作（删除项目/账户）用输入确认 | 所有删除都要求输入 DELETE（过度摩擦） |
| 弹窗描述说清楚操作的后果 | 弹窗只写"确认？"不含具体后果 |
| 批量操作显示数量（"删除 5 条"） | 批量操作不告知影响范围 |
| Popconfirm 用于行内轻量确认；Modal 用于严重操作 | 删除整张表用 Popconfirm（容易被忽略） |
| 确认弹窗关闭后清空输入状态 | 输入确认弹窗关闭后残留上次输入 |
| 可逆操作（切换标签、保存草稿）不弹确认 | 几乎每个操作都弹确认（确认疲劳） |