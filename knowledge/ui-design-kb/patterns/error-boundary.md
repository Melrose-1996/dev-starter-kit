# 错误边界设计模式

## 模式描述

错误边界（Error Boundary）是 React 中捕获子组件树渲染异常的机制，防止一个组件崩溃导致整页白屏。它是**最后一道防线**——不是替代正常错误处理的工具，而是兜底方案。

**错误类型与 UI 对应关系：**

| 错误类型 | 触发场景 | UI 表现 |
|---------|---------|--------|
| 组件崩溃 | render 内抛异常、hooks 报错 | 局部降级面板 + 重试按钮 |
| 网络错误 | API 超时、断网、5xx | 错误提示 + 重试按钮 |
| 权限错误 | 401 未登录、403 无权限 | 登录引导 / 权限说明 |
| 404 未找到 | 路由不存在、资源已删除 | 404 页面 + 返回首页 |

**何时使用：**
- 全局 ErrorBoundary：包裹整个应用根节点，防止白屏
- 局部 ErrorBoundary：包裹独立模块（图表、富文本编辑器、第三方组件），隔离故障域

## 适用场景

- 页面级布局需要兜底防白屏
- 第三方组件或不确定代码需要隔离
- 图表/编辑器等复杂组件单独容错
- API 请求失败的用户反馈

## Ant Design 实现

```tsx
import React from 'react';
import { Result, Button, Alert, Typography } from 'antd';
import { BugOutlined, ReloadOutlined } from '@ant-design/icons';

interface ErrorBoundaryProps {
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null });
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;
      return (
        <Result
          status="error"
          icon={<BugOutlined />}
          title="页面出了点问题"
          subTitle="该区域加载失败，请尝试刷新"
          extra={[
            <Button
              key="retry"
              type="primary"
              icon={<ReloadOutlined />}
              onClick={this.handleReset}
            >
              重试
            </Button>,
          ]}
        />
      );
    }
    return this.props.children;
  }
}

// 不同错误类型的展示组件
function NetworkError({ onRetry }: { onRetry: () => void }) {
  return (
    <Alert
      type="error"
      message="网络请求失败"
      description="请检查网络连接后重试"
      showIcon
      action={
        <Button size="small" onClick={onRetry}>
          重试
        </Button>
      }
    />
  );
}

function PermissionError({ code }: { code: 401 | 403 }) {
  if (code === 401) {
    return (
      <Result
        status="403"
        title="未登录"
        subTitle="请登录后访问"
        extra={<Button type="primary" href="/login">去登录</Button>}
      />
    );
  }
  return (
    <Result
      status="403"
      title="无权限"
      subTitle="你没有访问该资源的权限"
      extra={<Button type="primary">联系管理员</Button>}
    />
  );
}

// 使用方式
function App() {
  return (
    // 全局 ErrorBoundary
    <ErrorBoundary>
      <Layout>
        <Sidebar />
        <Content>
          {/* 局部 ErrorBoundary：图表区域独立容错 */}
          <ErrorBoundary fallback={<Alert type="warning" message="图表加载失败" />}>
            <DashboardChart />
          </ErrorBoundary>
          {/* 局部 ErrorBoundary：编辑器区域独立容错 */}
          <ErrorBoundary>
            <RichTextEditor />
          </ErrorBoundary>
        </Content>
      </Layout>
    </ErrorBoundary>
  );
}
```

## shadcn/Tailwind 实现

```tsx
import React from 'react';
import { AlertTriangle, RefreshCw, ShieldX, WifiOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';

interface ErrorBoundaryProps {
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null });
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;
      return (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <AlertTriangle className="h-12 w-12 text-destructive mb-4" />
          <h3 className="text-lg font-medium">页面出了点问题</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            该区域加载失败，请尝试刷新
          </p>
          <Button className="mt-4" onClick={this.handleReset}>
            <RefreshCw className="mr-2 h-4 w-4" />
            重试
          </Button>
        </div>
      );
    }
    return this.props.children;
  }
}

// 网络错误
function NetworkError({ onRetry }: { onRetry: () => void }) {
  return (
    <Alert variant="destructive">
      <WifiOff className="h-4 w-4" />
      <AlertTitle>网络请求失败</AlertTitle>
      <AlertDescription className="flex items-center justify-between">
        <span>请检查网络连接后重试</span>
        <Button variant="outline" size="sm" onClick={onRetry}>
          重试
        </Button>
      </AlertDescription>
    </Alert>
  );
}

// 权限错误
function PermissionError({ code }: { code: 401 | 403 }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <ShieldX className="h-12 w-12 text-muted-foreground mb-4" />
      <h3 className="text-lg font-medium">
        {code === 401 ? '未登录' : '无权限'}
      </h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {code === 401 ? '请登录后访问' : '你没有访问该资源的权限'}
      </p>
      {code === 401 ? (
        <Button className="mt-4" asChild>
          <a href="/login">去登录</a>
        </Button>
      ) : (
        <Button className="mt-4" variant="outline">联系管理员</Button>
      )}
    </div>
  );
}

// 使用：全局 + 局部组合
function App() {
  return (
    <ErrorBoundary>
      <div className="flex">
        <Sidebar />
        <main className="flex-1">
          <ErrorBoundary
            fallback={
              <p className="text-sm text-muted-foreground p-4">图表加载失败</p>
            }
          >
            <DashboardChart />
          </ErrorBoundary>
        </main>
      </div>
    </ErrorBoundary>
  );
}
```

## Do's & Don'ts

| Do | Don't |
|-----|------|
| 全局 ErrorBoundary 包裹根节点防白屏 | 不用 ErrorBoundary，让错误冒泡到页面级白屏 |
| 局部 ErrorBoundary 隔离高风险组件 | 一个 ErrorBoundary 包住整个页面（无法局部恢复） |
| 网络错误提供"重试"按钮 | 网络错误只显示"请求失败"不给重试 |
| 401 引导登录，403 说明权限不足 | 401 和 403 用同一个提示，用户不知道该登录还是该申请权限 |
| 错误状态提供 reset 回调让用户重试 | 捕获错误后只显示静态信息，无法恢复 |
| 上报错误到监控服务（Sentry 等） | 捕获错误后静默忽略 |
| fallback UI 保持页面布局稳定 | fallback 导致布局大幅跳动 |
| 局部错误时保留其他可用区域的功能 | 一个小组件报错导致整页不可用 |