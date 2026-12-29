---
trigger: model_decision
description: 当进行代码评审、架构抽象取舍、异常处理设计、跨进程状态变更或测试可复现性审查需要对照 8 条通用工程原则反例时激活。
---

> 来源同步自 `rules/anti-patterns.md`

# 通用工程原则 — 反例参考

8 条通用工程原则的 ✅/❌ 代码对比。强模型（Opus 4.7 / Sonnet 4.6）通常无需读取本文；弱模型（DeepSeek、GLM、本地小模型）按需查阅。

每个原则结构：原则陈述 → ❌ 反例 → ✅ 正例 → 判定线（什么时候算违反）。

---

## KISS — 简单控制流优于元编程

**原则**：偏好直接的 if/else、显式类型、显眼的错误路径。避免装饰器、反射、动态派发隐藏控制流。

**❌ 反例**：用装饰器静默吞掉异常
```typescript
function retry(target, key, descriptor) {
  const original = descriptor.value;
  descriptor.value = async function (...args) {
    try {
      return await original.apply(this, args);
    } catch {
      return null;  // 静默吞掉，调用方看不到任何错误
    }
  };
}

class UserService {
  @retry
  async fetchUser(id: string) { ... }
}
```

**✅ 正例**：显式控制流
```typescript
async function fetchUser(id: string): Promise<User> {
  try {
    return await api.get(`/users/${id}`);
  } catch (err) {
    logger.error('user.fetch_failed', { id, err });
    throw err;  // 让调用方决定怎么处理
  }
}
```

**判定线**：写 decorator / metaclass / 动态 import 之前，问"这能用普通函数+条件分支表达吗？" 能就用普通的。

---

## YAGNI — 有调用方再抽象

**原则**：不要为"以后可能会用"的需求写代码。新增配置项、接口方法、feature flag、workflow 分支必须有当前的具体使用场景。

**❌ 反例**：预想未来的可扩展性
```typescript
interface Notifier {
  send(message: string): Promise<void>;
  sendBatch(messages: string[]): Promise<void>;   // 当前没有批量场景
  sendDelayed(message: string, delayMs: number): Promise<void>;  // 当前没有延迟场景
  schedule(message: string, cron: string): Promise<void>;        // 当前没有定时场景
}
```

**✅ 正例**：从最小可用开始
```typescript
interface Notifier {
  send(message: string): Promise<void>;
}
// 等真正出现批量需求时再加 sendBatch
```

**判定线**：每加一个方法/字段/分支，必须能指出"哪个文件、哪一行、什么时候调用它"。说不出来就删掉。

---

## DRY — 三次重复后再提取

**原则**：两次相似代码先复制，第三次出现且形态稳定再抽取。过早抽取的工具会被首个用例的形状绑死。

**❌ 反例**：两次相似就抽 shared/
```typescript
// shared/format-date.ts (写于第二个调用方出现时)
export function formatDate(d: Date, locale: 'zh' | 'en'): string {
  return locale === 'zh'
    ? `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`
    : d.toLocaleDateString('en-US');
}

// 三个月后第三个调用方需要 "MM-DD" 短格式 → shared 函数被迫加 format 参数
// 第四个调用方需要相对时间("3 天前") → 抽象彻底炸裂
```

**✅ 正例**：等到第三次再抽，且只抽稳定形态
```typescript
// 三个调用方都用同样的 "YYYY-MM-DD" 格式，再抽
export function toIsoDate(d: Date): string {
  return d.toISOString().slice(0, 10);
}
// 中文长格式、相对时间等保持各自实现，因为它们的形态不一样
```

**判定线**：第二次复制时心里数一下"我能预测第三次的形态吗?"——预测不准就先重复。

---

## SRP + ISP — 窄接口优于胖接口

**原则**：单一职责 + 接口隔离。一个模块只关注一件事；新增能力优先实现现有窄接口（`IPlatformAdapter`、`IAgentProvider`、`IDatabase`、`IWorkflowStore`），而不是给老接口加方法。

**❌ 反例**：上帝接口
```typescript
interface PlatformAdapter {
  // 消息收发
  sendMessage(...): Promise<void>;
  receiveMessage(...): Promise<Message>;
  // 权限
  checkAuth(userId: string): boolean;
  grantPermission(userId: string, role: Role): void;
  // 存储
  saveConversation(c: Conversation): Promise<void>;
  loadConversation(id: string): Promise<Conversation>;
  // 监控
  logMetric(name: string, value: number): void;
  // ... 20 个方法
}
```

**✅ 正例**：按职责拆分
```typescript
interface IMessageTransport {
  send(msg: Message): Promise<void>;
  receive(): AsyncIterable<Message>;
}

interface IAuth {
  isAuthorized(userId: string): boolean;
}

// 各平台 adapter 各自组合需要的接口
class SlackAdapter implements IMessageTransport, IAuth { ... }
```

**判定线**：一个接口超过 5 个方法，或者实现类中有方法是空实现/抛 NotImplementedError——拆。

---

## Fail Fast — 不支持的状态早抛错

**原则**：在 agent runtime 中，silent fallback 可能导致不安全或代价高昂的行为。遇到不支持的状态立即抛错，不要静默返回默认值。

**❌ 反例**：吞掉错误返回默认值
```typescript
function parseModel(name: string): Model {
  try {
    return MODELS[name];
  } catch {
    return MODELS['default'];  // 用户输错的模型名静默变成 default，账单可能爆炸
  }
}

async function callProvider(req: Request) {
  try {
    return await provider.send(req);
  } catch {
    return { content: '', cost: 0 };  // 调用失败被掩盖，上层以为成功
  }
}
```

**✅ 正例**：早抛 + 显式记录
```typescript
function parseModel(name: string): Model {
  const m = MODELS[name];
  if (!m) throw new Error(`Unknown model: ${name}. Available: ${Object.keys(MODELS).join(', ')}`);
  return m;
}

async function callProvider(req: Request) {
  try {
    return await provider.send(req);
  } catch (err) {
    logger.error('provider.call_failed', { req, err });
    throw err;  // 上层显式决定 retry 还是冒泡给用户
  }
}
```

**判定线**：`catch { return ... }` 必须配 logger + 注释说明为什么"静默"在这里是安全的。否则改成 `catch (err) { throw err; }`。

---

## No Autonomous Lifecycle Mutation — 跨进程边界不猜用户意图

**原则**：当一个进程无法区分"另一个进程在跑"和"另一个进程崩了留下孤儿"时（典型场景：CLI/web/cron 启动的工作），不能靠定时器或陈旧度判断把状态自动标记为 failed/cancelled/abandoned。把模糊状态报告给用户，提供一键操作。

**❌ 反例**：定时清理"看起来卡住"的任务
```typescript
async function cleanupStale() {
  const stale = await db.query(`
    SELECT * FROM workflow_runs
    WHERE status = 'running' AND updated_at < NOW() - INTERVAL '1 hour'
  `);
  for (const run of stale) {
    await db.update(run.id, { status: 'failed', reason: 'stale' });
    // 实际上这个 run 可能正在另一台机器上跑得好好的
  }
}
```

**✅ 正例**：暴露给用户决定
```typescript
async function listSuspectStale() {
  const suspect = await db.query(`
    SELECT * FROM workflow_runs
    WHERE status = 'running' AND updated_at < NOW() - INTERVAL '1 hour'
  `);
  return suspect.map(r => ({
    ...r,
    hint: '此任务超过 1 小时无更新。如确认已停止，请运行 /workflow abandon <id>',
  }));
}
```

**判定线**：要修改一个"我没启动的"任务状态前停下来。引用：典型多进程任务编排实践。

---

## Determinism — 测试和构建必须可复现

**原则**：CI 敏感路径用锁定版本依赖；测试不能依赖墙钟时间、网络可达、随机数种子。

**❌ 反例**：测试里直接用 `new Date()`
```typescript
test('expires after 24h', () => {
  const token = createToken();
  // 1 天后过期？现在是几点？测试明天再跑还过吗？
  expect(token.expiresAt > new Date()).toBe(true);
});
```

**✅ 正例**：注入时钟
```typescript
test('expires after 24h', () => {
  const now = new Date('2026-01-01T00:00:00Z');
  const token = createToken({ now });
  const expectedExpiry = new Date('2026-01-02T00:00:00Z');
  expect(token.expiresAt).toEqual(expectedExpiry);
});
```

**判定线**：测试代码中出现 `Date.now()` / `new Date()` / `Math.random()` / `fetch()` 无 mock —— 必须重构。

---

## Reversibility — 所有改动必须容易回滚

**原则**：小范围、显眼的爆炸半径。风险高的改动先想好回滚路径。避免混合大补丁（schema 改 + 业务逻辑改 + 配置改）打包一起。

**❌ 反例**：只写 up 不写 down 的 migration
```sql
-- migrations/0042_add_user_role.sql
ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user';
CREATE INDEX idx_users_role ON users(role);
-- 没有 down migration，回滚时只能手写 SQL
```

**✅ 正例**：up + down 配套
```sql
-- migrations/0042_add_user_role.up.sql
ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user';
CREATE INDEX idx_users_role ON users(role);

-- migrations/0042_add_user_role.down.sql
DROP INDEX idx_users_role;
ALTER TABLE users DROP COLUMN role;
```

**判定线**：高风险改动（schema、auth、计费、并发原语）合并前先在 PR 描述里写"如何回滚"的具体命令。

---

## 怎么用这份文档

- **写代码时遇到这 8 类决策**（要不要抽工具？要不要 catch？要不要清理过期数据？）回这里查反例
- **代码评审时怀疑某段代码违反原则**，把对应章节链接贴到 review comment 里
- **本文档应该足够长**，让弱模型能从反例代码中提取出模式；不要为了精简删掉示例代码

## 相关

- `项目级规则文件` Engineering Principles 章节 — 原则一句话表 + Agent 编排平台 特有约束
- 反例的灵感来源 / 业界讨论：Mitchell Hashimoto (Ghostty)、John Ousterhout (A Philosophy of Software Design)
