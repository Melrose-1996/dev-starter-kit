# AI 对话页模板（Ant Design v5）

> 适用于 Bigfish/Umi + Ant Design v5 + tech-ui 项目的 AI 聊天对话页

## 页面结构

```
┌─────────────────────────────────────────────────┐
│  模型选择器  [GPT-4o ▾]            [+ 新对话]    │
├─────────────────────────────────────────────────┤
│  ┌─ 欢迎区（空状态）─────────────────────────┐    │
│  │         🤖 AI 助手                        │    │
│  │   你好！有什么可以帮你的？                  │    │
│  │   ┌─ 快捷提问 ────────────────────────┐  │    │
│  │   │  [💡 生成方案]  [📝 写文章]        │  │    │
│  │   │  [🔍 分析数据]  [💻 写代码]        │  │    │
│  │   └────────────────────────────────────┘  │    │
│  └──────────────────────────────────────────┘    │
│                                                  │
│  ┌─ AI 消息 ────────────────────────────────┐    │
│  │  🤖                                      │    │
│  │  ┌──────────────────────────────────┐    │    │
│  │  │  Markdown 渲染内容               │    │    │
│  │  │  代码块 / 表格 / 列表            │    │    │
│  │  │  ┌─ Agent 工具步骤 ────────────┐ │    │    │
│  │  │  │  🔍 搜索中...               │ │    │    │
│  │  │  │  ✅ 已完成                   │ │    │    │
│  │  │  └────────────────────────────┘ │    │    │
│  │  │  ┌─ 结构化卡片 ────────────────┐ │    │    │
│  │  │  │  渐变头部                    │ │    │    │
│  │  │  │  KV 数据行                  │ │    │    │
│  │  │  │  [操作按钮]                 │ │    │    │
│  │  │  └────────────────────────────┘ │    │    │
│  │  └──────────────────────────────────┘    │    │
│  │  [引用:3] [耗时 2.3s] [👍] [👎]  [📋]    │    │
│  └──────────────────────────────────────────┘    │
│                                                  │
│  ┌─ 用户消息 ──────────────────────────────┐    │
│  │  ┌──────────────────────────────┐  👤   │    │
│  │  │  用户输入的文字              │        │    │
│  │  └──────────────────────────────┘       │    │
│  └──────────────────────────────────────────┘    │
│                                                  │
│  ┌─ 推荐追问 ──────────────────────────────┐    │
│  │  [继续深入]  [换个角度]  [查看详情]      │    │
│  └──────────────────────────────────────────┘    │
│                                                  │
├─────────────────────────────────────────────────┤
│  ┌─ 输入区（渐变边框）─────────────────────┐    │
│  │  [📎]  输入消息...              [▶ 发送] │    │
│  └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 组件清单

| 组件 | 用途 | 交互状态 |
|------|------|----------|
| Avatar | AI/用户头像 | AI 左侧圆形、用户右侧圆形 |
| Card | 结构化卡片容器 | 渐变头部 + 白色内容区 |
| Input / Input.TextArea | 消息输入框 | contentEditable 渐变边框 |
| Button | 发送/停止/操作 | primary 发送、danger 停止、loading 态 |
| Tag | 引用数/耗时/标签 | color 区分语义 |
| Steps | Agent 工具步骤 | `direction="vertical"` `size="small"` |
| Collapse | 工具步骤折叠面板 | 默认折叠、点击展开 |
| Spin | 加载态 | 三点跳动动画 |
| Tooltip | 操作提示 | hover 提示复制/重新生成 |
| Select / Dropdown | 模型选择 | 底部弹出选择 |
| Drawer | 工具详情面板 | 底部抽屉 75vh |
| Empty | 空状态 | 快捷提问引导 |
| Divider | 消息分隔 | 清除历史标记线 |

## 代码骨架

```tsx
import { useState, useRef, useEffect, useCallback } from 'react';
import { Card, Button, Avatar, Tag, Steps, Collapse, Spin, Tooltip, Select, Drawer, Empty, Divider, Space } from 'antd';
import {
  RobotOutlined, UserOutlined, SendOutlined, StopOutlined,
  CopyOutlined, ReloadOutlined, LikeOutlined, DislikeOutlined,
  PaperClipOutlined, DownOutlined, CheckCircleOutlined,
  LoadingOutlined, CloseCircleOutlined, BulbOutlined,
} from '@ant-design/icons';

// ---- 类型定义 ----
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  status?: 'streaming' | 'done' | 'error';
  toolSteps?: ToolStep[];
  cards?: StructuredCard[];
  citations?: number;
  duration?: number;
  followUps?: string[];
  thinking?: string;
}

interface ToolStep {
  id: string;
  name: string;
  status: 'running' | 'success' | 'failed';
  result?: string;
}

interface StructuredCard {
  id: string;
  title: string;
  accent?: string;
  rows: { label: string; value: string }[];
  actions?: { label: string; onClick: () => void }[];
}

interface ModelOption {
  value: string;
  label: string;
  tag?: 'recommended' | 'multimodal';
}

// ---- 子组件 ----
const WelcomeSection: React.FC<{ onQuickAsk: (q: string) => void }> = ({ onQuickAsk }) => {
  const quickActions = [
    { label: '生成方案', prompt: '帮我生成一个方案', icon: <BulbOutlined /> },
    { label: '写文章', prompt: '帮我写一篇文章', icon: null },
    { label: '分析数据', prompt: '帮我分析这些数据', icon: null },
    { label: '写代码', prompt: '帮我写一段代码', icon: null },
  ];
  return (
    <div style={{ display: 'flex', flex: 1, flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 24, padding: '80px 0' }}>
      <Avatar size={64} icon={<RobotOutlined />} style={{ backgroundColor: 'rgba(22,119,255,0.1)', color: '#1677ff' }} />
      <h2 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>你好！有什么可以帮你的？</h2>
      <Space wrap>
        {quickActions.map((action) => (
          <Button key={action.label} shape="round" icon={action.icon} onClick={() => onQuickAsk(action.prompt)}>
            {action.label}
          </Button>
        ))}
      </Space>
    </div>
  );
};

const MessageBubble: React.FC<{ message: ChatMessage }> = ({ message }) => {
  const isUser = message.role === 'user';
  return (
    <div style={{ display: 'flex', gap: 12, flexDirection: isUser ? 'row-reverse' : 'row', marginBottom: 24 }}>
      <Avatar
        size={36}
        icon={isUser ? <UserOutlined /> : <RobotOutlined />}
        style={isUser ? { backgroundColor: '#e9f1ff', color: '#1677ff' } : { backgroundColor: 'rgba(22,119,255,0.1)', color: '#1677ff' }}
      />
      <div style={{ maxWidth: '75%', display: 'flex', flexDirection: 'column', gap: 8, alignItems: isUser ? 'flex-end' : 'flex-start' }}>
        <div style={{
          borderRadius: isUser ? '0 16px 16px 16px' : '16px 0 16px 16px',
          padding: '12px 16px',
          backgroundColor: isUser ? '#1677ff' : '#f5f5f5',
          color: isUser ? '#fff' : 'inherit',
          fontSize: 14,
          lineHeight: 1.6,
        }}>
          {message.thinking && (
            <div style={{ marginBottom: 8, padding: 8, borderRadius: 8, border: '1px solid rgba(0,0,0,0.06)', backgroundColor: 'rgba(255,255,255,0.5)', fontSize: 12, color: 'rgba(0,0,0,0.45)', fontStyle: 'italic' }}>
              💭 {message.thinking}
            </div>
          )}
          <div className="markdown-body">
            {/* 用 react-markdown 或自定义 MarkdownRenderer */}
            {message.content || (
              message.status === 'streaming' ? (
                <Space size={4}>
                  <span style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'rgba(0,0,0,0.25)', animation: 'bounce 1.4s infinite ease-in-out both', animationDelay: '-0.32s' }} />
                  <span style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'rgba(0,0,0,0.25)', animation: 'bounce 1.4s infinite ease-in-out both', animationDelay: '-0.16s' }} />
                  <span style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'rgba(0,0,0,0.25)', animation: 'bounce 1.4s infinite ease-in-out both' }} />
                </Space>
              ) : null
            )}
          </div>
        </div>

        {/* Agent 工具步骤 */}
        {message.toolSteps && message.toolSteps.length > 0 && (
          <Collapse
            size="small"
            items={[{
              key: 'steps',
              label: <span style={{ fontSize: 12, color: 'rgba(0,0,0,0.45)' }}>工具调用 ({message.toolSteps.length})</span>,
              children: (
                <Steps
                  direction="vertical"
                  size="small"
                  current={-1}
                  items={message.toolSteps.map((step) => ({
                    title: step.name,
                    status: step.status === 'running' ? 'process' : step.status === 'success' ? 'finish' : 'error',
                    icon: step.status === 'running' ? <LoadingOutlined /> :
                         step.status === 'failed' ? <CloseCircleOutlined /> : undefined,
                  }))}
                />
              ),
            }]}
          />
        )}

        {/* 结构化卡片 */}
        {message.cards?.map((card) => (
          <Card key={card.id} size="small" style={{ overflow: 'hidden' }} styles={{ header: card.accent ? { background: card.accent, color: '#fff', padding: '12px 16px' } : undefined }}>
            {card.accent && <div style={{ height: 4, background: card.accent }} />}
            <div style={{ padding: '0 16px 12px' }}>
              <div style={{ fontWeight: 500, marginBottom: 8, fontSize: 13 }}>{card.title}</div>
              {card.rows.map((row, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, lineHeight: '28px' }}>
                  <span style={{ color: 'rgba(0,0,0,0.45)' }}>{row.label}</span>
                  <span style={{ fontWeight: 500 }}>{row.value}</span>
                </div>
              ))}
              {card.actions && (
                <Space style={{ marginTop: 8 }}>
                  {card.actions.map((action, i) => (
                    <Button key={i} size="small" onClick={action.onClick}>{action.label}</Button>
                  ))}
                </Space>
              )}
            </div>
          </Card>
        ))}

        {/* 元信息 + 操作 */}
        {!isUser && message.status === 'done' && (
          <Space size={4} style={{ fontSize: 12 }}>
            {message.citations != null && <Tag color="green">引用 {message.citations}</Tag>}
            {message.duration != null && <Tag>{message.duration}s</Tag>}
            <Tooltip title="复制"><Button type="text" size="small" icon={<CopyOutlined />} /></Tooltip>
            <Tooltip title="重新生成"><Button type="text" size="small" icon={<ReloadOutlined />} /></Tooltip>
            <Tooltip title="有帮助"><Button type="text" size="small" icon={<LikeOutlined />} /></Tooltip>
            <Tooltip title="无帮助"><Button type="text" size="small" icon={<DislikeOutlined />} /></Tooltip>
          </Space>
        )}
      </div>
    </div>
  );
};

const FollowUpChips: React.FC<{ items: string[]; onClick: (q: string) => void }> = ({ items, onClick }) => (
  <Space wrap>
    {items.map((item, i) => (
      <Button key={i} size="small" shape="round" onClick={() => onClick(item)}>{item}</Button>
    ))}
  </Space>
);

// ---- 主组件 ----
export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [model, setModel] = useState<string | undefined>(undefined);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const scrollToBottom = useCallback(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, []);

  useEffect(() => { scrollToBottom(); }, [messages, scrollToBottom]);

  const handleSend = async (text?: string) => {
    const content = text || input.trim();
    if (!content || isStreaming) return;

    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: 'user', content };
    const assistantMsg: ChatMessage = { id: crypto.randomUUID(), role: 'assistant', content: '', status: 'streaming' };

    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsStreaming(true);
    if (inputRef.current) inputRef.current.textContent = '';

    abortRef.current = new AbortController();

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: content, model }),
        signal: abortRef.current.signal,
      });
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (reader) {
        let buffer = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = JSON.parse(line.slice(6));
              if (data.content) {
                setMessages(prev => prev.map(m =>
                  m.id === assistantMsg.id ? { ...m, content: m.content + data.content } : m
                ));
              }
            }
          }
        }
      }
      setMessages(prev => prev.map(m =>
        m.id === assistantMsg.id ? { ...m, status: 'done' } : m
      ));
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setMessages(prev => prev.map(m =>
          m.id === assistantMsg.id ? { ...m, status: 'error', content: '请求失败，请重试' } : m
        ));
      }
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
    setIsStreaming(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !(e.nativeEvent as InputEvent).isComposing) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', backgroundColor: '#fff' }}>
      {/* 顶栏 */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
        <Select
          value={model}
          onChange={setModel}
          style={{ width: 180 }}
          placeholder="选择模型"
          options={[{ value: 'gpt-4o', label: 'GPT-4o' }, { value: 'claude', label: 'Claude' }]}
        />
        <Button onClick={() => setMessages([])}>+ 新对话</Button>
      </div>

      {/* 消息区 */}
      <div ref={scrollRef} style={{ flex: 1, overflowY: 'auto', padding: '0 16px' }}>
        <div style={{ maxWidth: 768, margin: '0 auto', padding: '24px 0' }}>
          {messages.length === 0 ? (
            <WelcomeSection onQuickAsk={handleSend} />
          ) : (
            messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
          )}
          {messages.length > 0 && messages[messages.length - 1].followUps && (
            <FollowUpChips items={messages[messages.length - 1].followUps!} onClick={handleSend} />
          )}
        </div>
      </div>

      {/* 输入区 */}
      <div style={{ borderTop: '1px solid #f0f0f0', padding: 16 }}>
        <div style={{ maxWidth: 768, margin: '0 auto' }}>
          <div style={{
            border: '2px solid transparent',
            borderRadius: 22,
            padding: 2,
            background: 'linear-gradient(#fff, #fff) padding-box, linear-gradient(135deg, #ffd1a3 0%, #e6c2ff 18%, #93c5fd 38%, #bae6fd 58%, #bbf7d0 78%, #6ee7b7 100%) border-box',
            boxShadow: '0 0 24px rgba(125, 211, 168, 0.4)',
          }}>
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 8, borderRadius: 20, backgroundColor: '#fff', padding: '12px 16px' }}>
              <Button type="text" icon={<PaperClipOutlined />} style={{ flexShrink: 0 }} />
              <div
                ref={inputRef}
                contentEditable={!isStreaming}
                data-placeholder="输入消息..."
                onInput={(e) => setInput((e.target as HTMLDivElement).textContent || '')}
                onKeyDown={handleKeyDown}
                style={{
                  flex: 1,
                  minHeight: 24,
                  maxHeight: 160,
                  overflowY: 'auto',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  fontSize: 14,
                  outline: 'none',
                }}
              />
              {isStreaming ? (
                <Button type="primary" danger shape="circle" icon={<StopOutlined />} onClick={handleStop} style={{ flexShrink: 0 }} />
              ) : (
                <Button type="primary" shape="circle" icon={<SendOutlined />} disabled={!input.trim()} onClick={() => handleSend()} style={{ flexShrink: 0 }} />
              )}
            </div>
          </div>
          <div style={{ textAlign: 'center', fontSize: 12, color: 'rgba(0,0,0,0.45)', marginTop: 8 }}>
            AI 可能生成不准确的内容，请注意甄别
          </div>
        </div>
      </div>

      {/* 跳动动画 keyframes */}
      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0); }
          40% { transform: scale(1); }
        }
        [data-placeholder]:empty::before {
          content: attr(data-placeholder);
          color: rgba(0,0,0,0.25);
          pointer-events: none;
        }
      `}</style>
    </div>
  );
}
```

## 渐变边框方案

双层 `background-clip` 实现：

```less
// Less 变量
@chat-gradient: linear-gradient(135deg, #ffd1a3 0%, #e6c2ff 18%, #93c5fd 38%, #bae6fd 58%, #bbf7d0 78%, #6ee7b7 100%);
@chat-glow: 0 0 24px rgba(125, 211, 168, 40%);

.chat-input-wrapper {
  border: 2px solid transparent;
  border-radius: 22px;
  padding: 2px;
  background: linear-gradient(#fff, #fff) padding-box, @chat-gradient border-box;
  box-shadow: @chat-glow;

  .chat-input-inner {
    border-radius: 20px;
    background: #fff;
    padding: 12px 16px;
  }
}
```

## 气泡样式

| 角色 | 圆角 | 背景 | 文字 |
|------|------|------|------|
| AI | `0 16px 16px 16px`（左上直角） | `#f5f5f5`（antd 默认灰） | 默认色 |
| 用户 | `16px 0 16px 16px`（右上直角） | `#1677ff`（antd 主色） | `#fff` |

## 流式加载态

| 阶段 | 表现 |
|------|------|
| 等待首字 | 三个圆点跳动动画（`@keyframes bounce`，staggered delay） |
| 流式输出 | Markdown 逐字渲染，光标闪烁 |
| 思考中 | 半透明边框区域 + 💭 前缀 + 斜体 |
| 工具调用 | `Collapse` 折叠面板 + `Steps direction="vertical"` |
| 完成 | Tag 显示元信息 + 操作按钮组 |
| 出错 | 红色提示 + 重新生成按钮 |

## SSE 事件处理模式

```typescript
// 统一 SSE 事件分发器（通用 ChatStore 模式）
type SSEEvent =
  | { type: 'answer'; content: string }
  | { type: 'think'; content: string }
  | { type: 'toolStep'; step: ToolStep }
  | { type: 'card'; card: StructuredCard }
  | { type: 'done'; citations?: number; duration?: number; followUps?: string[] }
  | { type: 'error'; message: string };

function createSSEHandlers(
  messageId: string,
  onUpdate: (id: string, patch: Partial<ChatMessage>) => void
) {
  return {
    onAnswer: (content: string) => {
      // 增量追加，非全量替换
      onUpdate(messageId, { content }); // 外部用 map + id 做 patch
    },
    onThink: (content: string) => onUpdate(messageId, { thinking: content }),
    onToolStep: (step: ToolStep) => {
      // 追加到 toolSteps 数组
      onUpdate(messageId, { toolSteps: [step] });
    },
    onCard: (card: StructuredCard) => onUpdate(messageId, { cards: [card] }),
    onDone: (meta: { citations?: number; duration?: number; followUps?: string[] }) =>
      onUpdate(messageId, { status: 'done', ...meta }),
    onError: (message: string) => onUpdate(messageId, { status: 'error', content: message }),
  };
}
```

## Do's & Don'ts

### Do

- **flex 布局全屏**：`height: 100vh` + `flex-direction: column`，消息区 `flex: 1` + `overflow-y: auto`
- **contentEditable 输入框**：支持多行、Shift+Enter 换行、Enter 发送，中文 IME 守卫 `e.isComposing`
- **渐变边框输入区**：双层 `background-clip`，AI 对话页标志元素
- **流式 Markdown 渲染**：`react-markdown` + `rehype-raw` + `remark-gfm`，代码高亮 `react-syntax-highlighter`
- **工具步骤折叠**：`Collapse` + `Steps direction="vertical"`，默认折叠
- **结构化卡片**：AI 返回结构化数据时渲染为 Card，顶部渐变色条 + Description.Item KV 行
- **模型选择器**：顶栏 `Select` 或 `Dropdown`，推荐模型用 `Tag color="gold"` 标注
- **停止生成**：流式中显示 `Button danger shape="circle" icon={<StopOutlined />}`，调用 `AbortController.abort()`
- **空状态欢迎区**：`Empty` + 快捷提问 `Button shape="round"`，降低启动成本
- **推荐追问**：AI 回复完成后显示 FollowUpChips，引导对话深入
- **IME 守卫**：`!(e.nativeEvent as InputEvent).isComposing` 检查，中文输入法回车不误触发送

### Don't

- **不要用固定高度消息区**：必须 `flex: 1` + `overflow-y: auto`，适配不同屏幕
- **不要全量替换消息列表**：流式更新用 `map` + `id` 定位单条消息做 patch，避免整列表闪烁
- **不要在气泡内放超宽内容**：`maxWidth: '75%'` 限制宽度，代码块用 `overflow-x: auto`
- **不要省略加载态**：等待首字时必须显示跳动圆点，而非空白
- **不要用 `<TextArea>` 做输入框**：`contentEditable` 支持自适应高度和富文本粘贴
- **不要用 `antd` `<Input.TextArea>` 做聊天输入**：它不支持自适应高度 + 富文本，用 `contentEditable` div
- **不要把工具步骤全展开**：超过 3 步必须 `Collapse` 折叠，否则消息区被工具日志淹没
- **不要在发送按钮上省略 disabled**：空输入 + 流式中都应禁用
- **不要忘记 `AbortController`**：停止生成必须 `abort()` 请求，否则流不会中断