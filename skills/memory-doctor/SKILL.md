---
name: memory-doctor
description: |
  Use when: User wants to audit MEMORY.md health — find stale/unused/duplicate entries, check char limits, verify referenced files exist.
  Triggers: "/memory-doctor", "memory 体检", "审计 memory", "MEMORY 健康检查", "memory checkup"
  Capability: Scans CC memory directory, statistics how often each memory file gets Read across all conversation JSONLs, reports candidates for archival.
argument-hint: "[--days=90] [--project=<project-name>]"
---

# Memory Doctor — MEMORY 健康体检

按 [[feedback_memory_discipline]] 季度体检规则跑自动化扫描，输出候选淘汰清单。

## 工作目录

CC Memory 路径（动态确定）：
```
<AGENT_PROJECTS_DIR>/<project-id>/memory/
```

对话 JSONL 路径：
```
<AGENT_PROJECTS_DIR>/<project-id>/*.jsonl
```

## 执行步骤

### Step 1: 定位项目

如果用户提供 `--project=<name>`，按名查找目录。否则用当前 cwd 推断（取 `pwd` 替换 `/` 为 `-`，前置 `-`）。

```bash
PROJECT_ID=$(pwd | sed 's|/|-|g')
MEMORY_DIR="$HOME/.claude/projects/${PROJECT_ID}/memory"
PROJECT_DIR="$HOME/.claude/projects/${PROJECT_ID}"
```

### Step 2: 收集 memory 文件清单

```bash
ls "$MEMORY_DIR"/*.md | grep -v MEMORY.md
```

每个文件提取 frontmatter `type`（feedback / project / reference / user）。

### Step 3: 统计被引用次数

扫所有对话 jsonl，统计每个 memory 文件名被 grep 命中的次数（含 Read tool input、文件名字符串）：

```bash
DAYS=${ARG:-90}
SINCE=$(date -v-${DAYS}d +%Y-%m-%d)

for f in $(ls "$MEMORY_DIR"/*.md | grep -v MEMORY.md); do
  basename=$(basename "$f")
  count=$(find "$PROJECT_DIR" -name "*.jsonl" -newermt "$SINCE" \
    -exec grep -l "$basename" {} \; 2>/dev/null | wc -l)
  echo "$count $basename"
done | sort -n
```

### Step 4: 审计 MEMORY.md 索引格式

```python
with open(f"{MEMORY_DIR}/MEMORY.md") as f:
    for i, line in enumerate(f.readlines(), 1):
        line = line.rstrip("\n")
        if not line.startswith("- "):
            continue
        # 跳过已迁移区
        if "~~" in line:
            continue
        n = len(line)
        if n > 100:
            print(f"⚠️  L{i} 超长 ({n}字): {line[:80]}...")
```

### Step 5: 验证引用文件存在

提取 MEMORY.md 索引行的 `(*.md)` 引用，检查文件是否存在：

```python
import re
with open(f"{MEMORY_DIR}/MEMORY.md") as f:
    for line in f:
        m = re.search(r'\(([^)]+\.md)\)', line)
        if m:
            ref = m.group(1)
            # 相对路径解析（相对 MEMORY.md 所在目录）
            full = os.path.normpath(os.path.join(MEMORY_DIR, ref))
            if not os.path.exists(full):
                print(f"❌ 引用不存在: {ref}")
```

### Step 6: 输出报告

```markdown
# Memory 体检报告 (YYYY-MM-DD)

## 概况
- memory 文件总数: N
- MEMORY.md 主索引行数: N
- 已迁移区行数: N

## 候选淘汰（最近 90 天 0 次引用）
- [文件名] — 类型 | 大小

## 索引格式违规
- L{N} ({n}字): ...

## 引用断裂
- [文件名] 在 MEMORY.md 索引但实际不存在

## 建议动作
- 候选淘汰：人工确认后降级到 archived_*.md
- 格式违规：按 feedback_memory_discipline.md 缩减
- 引用断裂：补文件 or 从索引删除
```

## 注意

- **只读 + 报告**，绝对不自动删除文件
- 候选淘汰名单交人审，由用户决定是 archive 还是 delete
- 报告写到 `~/Desktop/demo/用户-obsidian-wiki/projects/second-brain/YYYY-MM-DD-memory-checkup.md`（如果存在 SB），否则只输出到终端

## 相关

- 治理规则：`memory/feedback_memory_discipline.md`
- 三层存储分工：`memory/reference_second_brain.md`
