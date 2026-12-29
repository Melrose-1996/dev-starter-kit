# AI 对话页模板（shadcn/ui + Tailwind）

> 适用于 React + Tailwind CSS + shadcn/ui 项目的 AI 聊天对话页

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
│  │  │  ┌─ 结构化卡片 (A2UI) ────────┐ │    │    │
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
| Avatar | AI/用户头像 | AI 左侧、用户右侧，圆形 |
| Card | 结构化卡片容器 | 渐变头部 + 白色内容区 |
| ScrollArea | 消息列表滚动区 | 自动滚底，flex-reverse 布局 |
| Input / Textarea | 消息输入框 | contentEditable 渐变边框 |
| Button | 发送/停止/操作 | 发送主色、停止危险色、loading 态 |
| Badge | 引用数/耗时/标签 | variant 颜色区分语义 |
| Collapsible | Agent 工具步骤折叠 | 默认折叠、点击展开详情 |
| Separator | 分隔线 | 消息间、卡片区间 |
| Skeleton | 加载骨架屏 | AI 回复等待态 |
| Tooltip | 操作提示 | hover 提示复制/重新生成 |
| DropdownMenu | 模型选择 | 底部弹出或下拉选择 |
| Dialog | 工具详情面板 | 底部抽屉 75vh |

## 代码骨架

```tsx
'use client';
import { useState, useRef, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import {
  Bot, User, Send, Square, Copy, RotateCcw, ThumbsUp, ThumbsDown,
  Paperclip, ChevronDown, CheckCircle2, Loader2, XCircle, Lightbulb,
} from 'lucide-react';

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
  id: string;
  name: string;
  tag?: 'recommended' | 'multimodal';
}

// ---- 子组件 ----
function WelcomeSection({ onQuickAsk }: { onQuickAsk: (q: string) => void }) {
  const quickActions = [
    { icon: Lightbulb, label: '生成方案', prompt: '帮我生成一个方案' },
    { icon: null, label: '写文章', prompt: '帮我写一篇文章' },
    { icon: null, label: '分析数据', prompt: '帮我分析这些数据' },
    { icon: null, label: '写代码', prompt: '帮我写一段代码' },
  ];
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-6 py-20">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
        <Bot className="h-8 w-8 text-primary" />
      </div>
      <h2 className="text-xl font-semibold">你好！有什么可以帮你的？</h2>
      <div className="flex flex-wrap justify-center gap-3">
        {quickActions.map((action) => (
          <Button key={action.label} variant="outline" className="rounded-full" onClick={() => onQuickAsk(action.prompt)}>
            {action.label}
          </Button>
        ))}
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
      <Avatar className="h-9 w-9 shrink-0">
        <AvatarFallback className={isUser ? 'bg-blue-100 text-blue-600' : 'bg-primary/10 text-primary'}>
          {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
        </AvatarFallback>
      </Avatar>
      <div className={`max-w-[75%] space-y-2 ${isUser ? 'items-end' : 'items-start'}`}>
        <div className={`rounded-2xl px-4 py-3 ${
          isUser
            ? 'rounded-tr-sm bg-primary text-primary-foreground'
            : 'rounded-tl-sm bg-muted'
        }`}>
          {message.thinking && (
            <div className="mb-2 rounded-lg border border-border/50 bg-background/50 p-2 text-xs text-muted-foreground italic">
              💭 {message.thinking}
            </div>
          )}
          <div className="prose prose-sm max-w-none dark:prose-invert">
            {/* MarkdownRenderer — 用 react-markdown 或自定义渲染 */}
            {message.content || (
              message.status === 'streaming' ? (
                <div className="flex gap-1.5 py-1">
                  <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.32s]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.16s]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40" />
                </div>
              ) : null
            )}
          </div>
        </div>

        {/* Agent 工具步骤 */}
        {message.toolSteps && message.toolSteps.length > 0 && (
          <Collapsible className="w-full">
            <CollapsibleTrigger className="flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm text-muted-foreground hover:bg-muted">
              <ChevronDown className="h-3.5 w-3.5 transition-transform" />
              工具调用 ({message.toolSteps.length})
            </CollapsibleTrigger>
            <CollapsibleContent className="mt-2 space-y-1.5 pl-2">
              {message.toolSteps.map((step) => (
                <div key={step.id} className="flex items-center gap-2 text-sm">
                  {step.status === 'running' && <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />}
                  {step.status === 'success' && <CheckCircle2 className="h-3.5 w-3.5 text-green-500" />}
                  {step.status === 'failed' && <XCircle className="h-3.5 w-3.5 text-destructive" />}
                  <span>{step.name}</span>
                </div>
              ))}
            </CollapsibleContent>
          </Collapsible>
        )}

        {/* 结构化卡片 */}
        {message.cards?.map((card) => (
          <Card key={card.id} className="overflow-hidden">
            {card.accent && (
              <div className="h-1.5" style={{ background: card.accent }} />
            )}
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">{card.title}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-1.5">
              {card.rows.map((row, i) => (
                <div key={i} className="flex justify-between text-sm">
                  <span className="text-muted-foreground">{row.label}</span>
                  <span className="font-medium">{row.value}</span>
                </div>
              ))}
              {card.actions && (
                <div className="flex gap-2 pt-2">
                  {card.actions.map((action, i) => (
                    <Button key={i} size="sm" variant="outline" onClick={action.onClick}>{action.label}</Button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        ))}

        {/* 元信息 + 操作 */}
        {!isUser && message.status === 'done' && (
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            {message.citations != null && <Badge variant="secondary">引用 {message.citations}</Badge>}
            {message.duration != null && <Badge variant="outline">{message.duration}s</Badge>}
            <TooltipProvider>
              <Tooltip><TooltipTrigger asChild><Button variant="ghost" size="icon" className="h-6 w-6"><Copy className="h-3 w-3" /></Button></TooltipTrigger><TooltipContent>复制</TooltipContent></Tooltip>
              <Tooltip><TooltipTrigger asChild><Button variant="ghost" size="icon" className="h-6 w-6"><RotateCcw className="h-3 w-3" /></Button></TooltipTrigger><TooltipContent>重新生成</TooltipContent></Tooltip>
              <Tooltip><TooltipTrigger asChild><Button variant="ghost" size="icon" className="h-6 w-6"><ThumbsUp className="h-3 w-3" /></Button></TooltipTrigger><TooltipContent>有帮助</TooltipContent></Tooltip>
              <Tooltip><TooltipTrigger asChild><Button variant="ghost" size="icon" className="h-6 w-6"><ThumbsDown className="h-3 w-3" /></Button></TooltipTrigger><TooltipContent>无帮助</TooltipContent></Tooltip>
            </TooltipProvider>
          </div>
        )}
      </div>
    </div>
  );
}

function FollowUpChips({ items, onClick }: { items: string[]; onClick: (q: string) => void }) {
  return (
    <div className="flex flex-wrap gap-2">
      {items.map((item, i) => (
        <Button key={i} variant="outline" size="sm" className="rounded-full text-xs" onClick={() => onClick(item)}>
          {item}
        </Button>
      ))}
    </div>
  );
}

// ---- 主组件 ----
export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [model, setModel] = useState<ModelOption | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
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

    // SSE 流式请求示例
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: content, model: model?.id }),
      });
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (reader) {
        let buffer = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          // 解析 SSE 事件并更新 assistantMsg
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
    } catch {
      setMessages(prev => prev.map(m =>
        m.id === assistantMsg.id ? { ...m, status: 'error' } : m
      ));
    } finally {
      setIsStreaming(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-screen flex-col bg-background">
      {/* 顶栏 */}
      <header className="flex items-center justify-between border-b px-4 py-3">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="sm" className="gap-2">
              <Bot className="h-4 w-4" />
              {model?.name || '选择模型'}
              <ChevronDown className="h-3 w-3" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            {/* 渲染模型列表 */}
          </DropdownMenuContent>
        </DropdownMenu>
        <Button variant="outline" size="sm" onClick={() => { setMessages([]); }}>
          + 新对话
        </Button>
      </header>

      {/* 消息区 */}
      <ScrollArea className="flex-1 px-4" ref={scrollRef}>
        <div className="mx-auto max-w-3xl space-y-6 py-6">
          {messages.length === 0 ? (
            <WelcomeSection onQuickAsk={handleSend} />
          ) : (
            messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
          )}
          {/* 最后一条消息的推荐追问 */}
          {messages.length > 0 && messages[messages.length - 1].followUps && (
            <FollowUpChips
              items={messages[messages.length - 1].followUps!}
              onClick={handleSend}
            />
          )}
        </div>
      </ScrollArea>

      {/* 输入区 */}
      <div className="border-t p-4">
        <div className="mx-auto max-w-3xl">
          <div className="rounded-2xl border-2 border-transparent bg-clip-padding p-[2px]"
               style={{
                 background: 'linear-gradient(#fff, #fff) padding-box, linear-gradient(135deg, #ffd1a3, #e6c2ff, #93c5fd, #bae6fd, #bbf7d0, #6ee7b7) border-box',
               }}>
            <div className="flex items-end gap-2 rounded-[14px] bg-background px-4 py-3">
              <Button variant="ghost" size="icon" className="shrink-0"><Paperclip className="h-4 w-4" /></Button>
              <div
                ref={inputRef}
                contentEditable={!isStreaming}
                data-placeholder="输入消息..."
                onInput={(e) => setInput((e.target as HTMLDivElement).textContent || '')}
                onKeyDown={handleKeyDown}
                className="min-h-[24px] max-h-[160px] flex-1 overflow-y-auto whitespace-pre-wrap break-words text-sm outline-none empty:before:content-[attr(data-placeholder)] empty:before:text-muted-foreground"
              />
              {isStreaming ? (
                <Button variant="destructive" size="icon" className="shrink-0" onClick={() => {/* abort */}}>
                  <Square className="h-4 w-4" />
                </Button>
              ) : (
                <Button size="icon" className="shrink-0" disabled={!input.trim()} onClick={() => handleSend()}>
                  <Send className="h-4 w-4" />
                </Button>
              )}
            </div>
          </div>
          <p className="mt-2 text-center text-xs text-muted-foreground">
            AI 可能生成不准确的内容，请注意甄别
          </p>
        </div>
      </div>
    </div>
  );
}
```

## 渐变边框方案

输入区渐变边框是 AI 对话页的标志性视觉元素，提供两种实现：

### 方案 A：双层 background-clip（推荐）

```css
.chat-input-wrapper {
  /* 渐变边框：内层白色遮盖，外层渐变透出 */
  border: 2px solid transparent;
  background:
    linear-gradient(#fff, #fff) padding-box,
    linear-gradient(135deg, #ffd1a3 0%, #e6c2ff 18%, #93c5fd 38%, #bae6fd 58%, #bbf7d0 78%, #6ee7b7 100%) border-box;
  border-radius: 16px;
  box-shadow: 0 0 24px rgba(125, 211, 168, 0.4);
}

/* 暗色模式 */
.dark .chat-input-wrapper {
  background:
    linear-gradient(hsl(var(--background)), hsl(var(--background))) padding-box,
    linear-gradient(135deg, #ffd1a3 0%, #e6c2ff 18%, #93c5fd 38%, #bae6fd 58%, #bbf7d0 78%, #6ee7b7 100%) border-box;
}
```

### 方案 B：CSS 变量 + Tailwind 自定义

```css
:root {
  --chat-border-gradient: linear-gradient(135deg, #ffd1a3, #e6c2ff, #93c5fd, #bae6fd, #bbf7d0, #6ee7b7);
}
```

```tsx
<div className="rounded-2xl p-[2px]" style={{ background: 'var(--chat-border-gradient)' }}>
  <div className="rounded-[14px] bg-background px-4 py-3">
    {/* 输入内容 */}
  </div>
</div>
```

## 气泡样式

| 角色 | 圆角 | 背景 | 文字 |
|------|------|------|------|
| AI | `rounded-2xl rounded-tl-sm` | `bg-muted` | 默认色 |
| 用户 | `rounded-2xl rounded-tr-sm` | `bg-primary text-primary-foreground` | 白色 |

## 流式加载态

| 阶段 | 表现 |
|------|------|
| 等待首字 | 三个圆点跳动动画（staggered `animation-delay`） |
| 流式输出 | Markdown 逐字渲染，光标闪烁 |
| 思考中 | 半透明边框区域 + 💭 前缀 + 斜体 |
| 工具调用 | Collapsible 折叠面板，Loader2 旋转图标 |
| 完成 | 显示元信息（引用数、耗时）+ 操作按钮 |
| 出错 | 红色边框 + 重试按钮 |

## SSE 事件处理模式

```typescript
// 统一 SSE 事件分发器
type SSEEvent =
  | { type: 'answer'; content: string }
  | { type: 'think'; content: string }
  | { type: 'toolStep'; step: ToolStep }
  | { type: 'card'; card: StructuredCard }
  | { type: 'done'; citations?: number; duration?: number; followUps?: string[] }
  | { type: 'error'; message: string };

function createSSEHandlers(messageId: string, onUpdate: (patch: Partial<ChatMessage>) => void) {
  return {
    onAnswer: (content: string) => onUpdate({ content }), // 增量追加
    onThink: (content: string) => onUpdate({ thinking: content }),
    onToolStep: (step: ToolStep) => onUpdate({ toolSteps: [step] }), // 追加到数组
    onCard: (card: StructuredCard) => onUpdate({ cards: [card] }),
    onDone: (meta: { citations?: number; duration?: number; followUps?: string[] }) =>
      onUpdate({ status: 'done', ...meta }),
    onError: (message: string) => onUpdate({ status: 'error', content: message }),
  };
}
```

## Do's & Don'ts

### Do

- **flex-reverse 布局**：消息列表用 `flex-col-reverse` 或 `overflow-anchor: auto`，新消息自动滚底
- **contentEditable 输入框**：支持多行、Shift+Enter 换行、Enter 发送，中文 IME 守卫 `e.isComposing`
- **渐变边框输入区**：AI 对话页标志元素，双层 `background-clip` 实现
- **流式 Markdown 渲染**：使用 `react-markdown` + `rehype-raw`，代码高亮 `rehype-highlight`
- **工具步骤折叠**：默认折叠，仅显示摘要（N 个工具调用），点击展开详情
- **结构化卡片**：AI 返回结构化数据时渲染为 Card，渐变顶部色条 + KV 行
- **模型选择器**：顶栏 DropdownMenu 或底部 Picker，推荐标签 `Badge variant="secondary"`
- **停止生成**：流式中显示停止按钮（Square 图标），调用 `AbortController.abort()`
- **空状态欢迎区**：新对话时显示快捷提问按钮，降低用户启动成本
- **推荐追问**：AI 回复完成后显示 FollowUpChips，引导对话深入

### Don't

- **不要用固定高度消息区**：必须 `flex-1` + `overflow-y-auto`，适配不同屏幕
- **不要忘记 IME 守卫**：`e.nativeEvent.isComposing` 检查，否则中文输入法回车误触发送
- **不要全量替换消息列表**：流式更新用 `map` + `id` 定位单条消息做 patch，避免闪烁
- **不要在气泡内放超宽内容**：`max-w-[75%]` 限制宽度，代码块用 `overflow-x-auto`
- **不要省略加载态**：等待首字时必须显示跳动圆点，而非空白
- **不要用 `<textarea>` 做输入框**：`contentEditable` 支持自适应高度和富文本粘贴
- **不要忽略暗色模式**：渐变边框内层需适配 `dark:` 变体，Markdown 渲染需 `prose-invert`
- **不要把工具步骤全展开**：超过 3 步必须折叠，否则消息区被工具日志淹没
- **不要在发送按钮上省略 disabled**：空输入 + 流式中都应禁用