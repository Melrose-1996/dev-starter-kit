# 错误预防与恢复（Error Prevention & Recovery）

错误处理的最高境界不是"报错报得好"，而是"让用户根本犯不了错"。犯了错要能恢复，出了崩溃不能波及全局。

---

## 1. 表单校验：blur 时校验，内联展示错误

### 原则

- **不要**在用户输入过程中实时校验（type 时报错 = 你还没打完就骂你）
- **要**在失焦（blur）时校验 —— 用户认为"我打完了"的瞬间给反馈
- 错误信息紧贴字段下方，不要用弹窗或页面顶部 alert

### Ant Design

```tsx
import { Form, Input } from 'antd';

const Demo = () => (
  <Form validateTrigger="onBlur">  {/* blur 时校验，非 onChange */}
    <Form.Item
      name="email"
      label="邮箱"
      rules={[
        { required: true, message: '邮箱不能为空' },
        { type: 'email', message: '请输入有效的邮箱地址' },
      ]}
    >
      <Input placeholder="name@example.com" />
    </Form.Item>

    <Form.Item
      name="password"
      label="密码"
      rules={[
        { required: true, message: '密码不能为空' },
        { min: 8, message: '密码至少 8 位' },
      ]}
    >
      <Input.Password placeholder="至少 8 位" />
    </Form.Item>
  </Form>
);
```

### shadcn/Tailwind

```tsx
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useState } from 'react';

function EmailField() {
  const [error, setError] = useState('');

  return (
    <div className="space-y-1">
      <Label htmlFor="email">邮箱</Label>
      <Input
        id="email"
        placeholder="name@example.com"
        className={error ? 'border-red-500 focus-visible:ring-red-500' : ''}
        onBlur={(e) => {
          if (!e.target.value) setError('邮箱不能为空');
          else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e.target.value))
            setError('请输入有效的邮箱地址');
          else setError('');
        }}
      />
      {error && (
        <p className="text-sm text-red-500">{error}</p>
      )}
    </div>
  );
}
```

---

## 2. 破坏性操作：Modal 二次确认

### 原则

删除、解绑、清空等不可逆操作必须弹窗确认。确认文案要明确写明后果。

### Ant Design

```tsx
import { Modal, Button } from 'antd';

const handleDelete = () => {
  Modal.confirm({
    title: '确认删除该项目？',
    content: '删除后所有数据将无法恢复，包括 128 条记录和 23 个配置。',
    okText: '确认删除',
    okType: 'danger',
    cancelText: '取消',
    onOk: async () => {
      await deleteProject(projectId);
    },
  });
};

<Button danger onClick={handleDelete}>删除项目</Button>
```

### shadcn/Tailwind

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

<AlertDialog>
  <AlertDialogTrigger asChild>
    <Button variant="destructive">删除项目</Button>
  </AlertDialogTrigger>
  <AlertDialogContent>
    <AlertDialogHeader>
      <AlertDialogTitle>确认删除该项目？</AlertDialogTitle>
      <AlertDialogDescription>
        删除后所有数据将无法恢复，包括 128 条记录和 23 个配置。
      </AlertDialogDescription>
    </AlertDialogHeader>
    <AlertDialogFooter>
      <AlertDialogCancel>取消</AlertDialogCancel>
      <AlertDialogAction className="bg-red-600 hover:bg-red-700">
        确认删除
      </AlertDialogAction>
    </AlertDialogFooter>
  </AlertDialogContent>
</AlertDialog>
```

---

## 3. 防双击：提交按钮请求中 disabled + loading

### 原则

- 点击提交后立即 `disabled` + `loading`，请求完成才恢复
- 这是防重复提交的最基本手段，缺一不可

### Ant Design

```tsx
import { Button } from 'antd';
import { useState } from 'react';

function SubmitButton() {
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      await submitForm();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      type="primary"
      loading={loading}          // loading 自动 disabled
      onClick={handleSubmit}
    >
      {loading ? '提交中...' : '提交'}
    </Button>
  );
}
```

### shadcn/Tailwind

```tsx
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';
import { useState } from 'react';

function SubmitButton() {
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      await submitForm();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      disabled={loading}
      onClick={handleSubmit}
      className="gap-2"
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {loading ? '提交中...' : '提交'}
    </Button>
  );
}
```

---

## 4. Error Boundary：组件级崩溃隔离

### 原则

React 组件内未捕获的错误会整页白屏。用 Error Boundary 将崩溃限制在组件内部，降级展示而非全局崩溃。

### 通用实现

```tsx
import React from 'react';

interface Props {
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends React.Component<Props, State> {
  state: State = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      // 可自定义 fallback
      return this.props.fallback ?? (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-center">
          <p className="text-sm text-red-600">该区域加载失败</p>
          <button
            className="mt-2 text-sm text-red-500 underline"
            onClick={() => this.setState({ hasError: false, error: null })}
          >
            重试
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

// 使用：包裹不稳定组件
<ErrorBoundary>
  <ChartWidget />
</ErrorBoundary>
```

---

## 5. 空状态：每个列表/表格必须有

### 原则

空列表 ≠ 空白页面。空状态必须包含：说明文字 + 操作 CTA（引导用户去创建/导入）。

### Ant Design

```tsx
import { Empty, Button, Table } from 'antd';

<Table
  dataSource={[]}
  columns={columns}
  locale={{
    emptyText: (
      <Empty
        description="暂无项目"
        image={Empty.PRESENTED_IMAGE_SIMPLE}
      >
        <Button type="primary" onClick={handleCreate}>
          创建第一个项目
        </Button>
      </Empty>
    ),
  }}
/>
```

### shadcn/Tailwind

```tsx
import { Button } from '@/components/ui/button';
import { FileX2 } from 'lucide-react';

function EmptyProjects() {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <FileX2 className="h-12 w-12 text-slate-300" />
      <p className="mt-4 text-sm text-slate-500">暂无项目</p>
      <Button className="mt-4" onClick={handleCreate}>
        创建第一个项目
      </Button>
    </div>
  );
}

// 在列表/表格渲染时切换
{projects.length === 0 ? <EmptyProjects /> : <ProjectList projects={projects} />}
```

---

## 6. 网络错误：Toast 通知 + 重试按钮

### 原则

网络请求失败时不要静默失败，也不要弹 Modal 打断用户。用 Toast 通知 + 内联重试。

### Ant Design

```tsx
import { message } from 'antd';
import { useCallback } from 'react';

function useRetryableAction() {
  const [loading, setLoading] = useState(false);

  const execute = useCallback(async (action: () => Promise<void>) => {
    setLoading(true);
    try {
      await action();
    } catch (err) {
      const key = 'network-error';
      message.error({
        content: '网络请求失败，请重试',
        key,
        // antd 5 的 message 不支持按钮，可用 notification 替代
      });
      // 需要 retry 按钮时用 notification
      notification.error({
        message: '网络请求失败',
        description: '请检查网络后重试',
        btn: (
          <Button type="primary" size="small" onClick={() => execute(action)}>
            重试
          </Button>
        ),
      });
    } finally {
      setLoading(false);
    }
  }, []);

  return { loading, execute };
}
```

### shadcn/Tailwind

```tsx
import { useToast } from '@/hooks/use-toast';
import { ToastAction } from '@/components/ui/toast';

function useRetryableAction() {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);

  const execute = useCallback(async (action: () => Promise<void>) => {
    setLoading(true);
    try {
      await action();
    } catch {
      toast({
        title: '网络请求失败',
        description: '请检查网络后重试',
        variant: 'destructive',
        action: (
          <ToastAction
            altText="重试"
            onClick={() => execute(action)}
          >
            重试
          </ToastAction>
        ),
      });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  return { loading, execute };
}
```

---

## Do's & Don'ts

### Do

- 表单在 blur 时校验，错误信息紧贴字段下方内联展示
- 破坏性操作（删除/解绑/清空）必须 Modal 二次确认，文案说明具体后果
- 提交按钮请求中必须 `disabled` + `loading`，防止双击
- 用 Error Boundary 包裹不稳定组件，崩溃时降级展示
- 列表/表格的空状态必须有说明文字 + 操作 CTA
- 网络错误用 Toast + 重试按钮，不用 Modal 阻断用户

### Don't

- 不要在用户打字时（onChange）校验 —— 用户还没输完就报错，体验极差
- 不要用 `alert('确定删除？')` 确认破坏性操作 —— 必须用组件化的确认弹窗
- 不要只靠前端防双击 —— 请求中的 disabled 只是第一道防线，后端也要做幂等
- 不要让一个组件的崩溃导致整页白屏 —— 必须用 Error Boundary 隔离
- 不要让空列表显示空白页面 —— 必须有空状态占位
- 不要网络错误时静默失败或只 log —— 必须通知用户并提供重试