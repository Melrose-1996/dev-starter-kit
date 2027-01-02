"""Context Compiler: assemble clean, isolated disk-contract prompt packets.

Design lineage: disk-contract artifact pointer compilation (zero session noise).
Workers never inherit chat history; they receive only compiled disk artifacts:
PLAN.md + matched pitfall cards + hard engineering guardrails + evidence logs.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Tuple

from .config import read_utf8_sig


DEFAULT_HARD_RULES = """\
1. 严格按 PLAN.md 的 In Scope 实现，禁止擅自扩张需求或重写无关模块。
2. 严禁运行 `git clean -fd`，严禁擅自 `git push` 或合并主干分支。
3. 严禁在任何 Commit Message 中加入 `Co-Authored-By`。
4. 严禁把公司业务代码、密钥或本地 work-vault 文件写入无关仓库或混入工作区。
5. 修改代码后必须保持类型检查/单测/构建通过，不得留调试残留或命令式空壳（stub）。
"""

SCAN_SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "target",
    "out",
    ".next",
    ".nuxt",
    "__pycache__",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
    "coverage",
    ".gradle",
}

SCAN_KEY_FILES = [
    "README.md",
    "package.json",
    "pnpm-workspace.yaml",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "pyproject.toml",
    "requirements.txt",
    "go.mod",
    "Cargo.toml",
    "Makefile",
    "Dockerfile",
    "AGENTS.md",
    "CLAUDE.md",
    ".env.example",
]


def _truncate(text: str, max_chars: int, label: str = "内容") -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + f"\n\n...（{label}过长，已截断至 {max_chars} 字符）"


def extract_pitfall_context(pitfalls_path: Path, plan_text: str, max_chars: int = 6000) -> str:
    """Extract matched 7-field pitfall cards referenced by PLAN.md, plus summary table."""
    if not pitfalls_path.is_file():
        return "（当前项目尚未建立 pitfalls.md 防坑档案）"

    raw = read_utf8_sig(pitfalls_path)
    if not raw.strip():
        return "（pitfalls.md 为空）"

    parts: List[str] = []

    # 1. Extract quick-lookup table section
    table_match = re.search(
        r"^## .{0,4}开发前防坑速查[^\n]*\n(.*?)(?=\n## |\Z)",
        raw,
        re.DOTALL | re.MULTILINE,
    )
    if table_match:
        table_body = table_match.group(1).strip()
        if table_body:
            parts.append("### 开发前防坑速查表\n" + _truncate(table_body, 2200, "速查表"))

    # 2. Extract 7-field cards (`### #N ...`) referenced in PLAN.md or matching keywords
    card_pattern = re.compile(r"(^###\s+#(\d+)[^\n]*\n.*?)(?=\n###\s+#\d+|\n## |\Z)", re.DOTALL | re.MULTILINE)
    cards = list(card_pattern.finditer(raw))
    referenced_ids = set(re.findall(r"#(\d+)", plan_text))

    matched_cards: List[str] = []
    plan_lower = plan_text.lower()
    for match in cards:
        card_text = match.group(1).strip()
        card_id = match.group(2)
        if "archived" in card_text.lower() and "`archived`" in card_text.lower():
            continue
        if card_id in referenced_ids:
            matched_cards.append(card_text)
            continue
        # Match trigger line tokens (e.g. file names or identifiers) against PLAN.md
        trigger_m = re.search(r"\*\*触发器\*\*\s*[:：]\s*(.+)", card_text)
        if trigger_m:
            tokens = re.findall(r"[A-Za-z0-9_./-]{4,}", trigger_m.group(1))
            if any(tok.lower() in plan_lower for tok in tokens):
                matched_cards.append(card_text)

    if matched_cards:
        parts.append("### 本次任务命中的详细防坑卡片\n\n" + "\n\n".join(matched_cards))

    if not parts:
        return "（未在 pitfalls.md 中匹配到有效防坑条目）"
    return _truncate("\n\n".join(parts), max_chars, "防坑上下文")


def extract_hard_rules(kit_root: Path) -> str:
    """Read Git & safety hard constraints from GLOBAL_RULES.md if available."""
    global_rules = kit_root / "rules" / "GLOBAL_RULES.md"
    if not global_rules.is_file():
        return DEFAULT_HARD_RULES
    raw = read_utf8_sig(global_rules)
    m = re.search(r"^## 三、Git、目录与安全红线[^\n]*\n(.*?)(?=\n## |\Z)", raw, re.DOTALL | re.MULTILINE)
    if not m:
        return DEFAULT_HARD_RULES
    return DEFAULT_HARD_RULES + "\n### 来自 GLOBAL_RULES.md 的附加红线\n" + m.group(1).strip()


BUILD_ONLY = "启用独立测试员模式。只实现业务代码，严禁新增、修改、删除或弱化独立验收测试。"
TEST_ONLY = "只允许编写或修改独立测试文件，严禁修改业务源码、跳过失败用例或弱化既有断言。"
READ_ONLY = "只读调研，严禁写文件、修改仓库或执行会产生副作用的命令。"


def compile_research_prompt(
    *, repo_name: str, task_slug: str, plan_text: str = "", pitfalls_context: str = "",
    hard_rules: str = DEFAULT_HARD_RULES, question: str = "",
) -> str:
    return f"""# 只读调研员 Research · {repo_name} / {task_slug}
{READ_ONLY} 以下需求仅供定位，禁止实施。
{question.strip() or "梳理相关模块、入口与依赖。"}

## 工程红线与防坑记录
{hard_rules.strip()}
{pitfalls_context.strip()}

## PLAN.md
{plan_text.strip()}

只输出精简中文简报，列出架构边界、入口到关键符号的调用链、雷区和待确认项。
附文件与符号定位，区分已核实事实和推测。简报由派单器保存。
"""


def compile_test_prompt(
    *, repo_name: str, task_slug: str, plan_text: str, pitfalls_context: str,
    hard_rules: str, diff_text: str, l1_commands: List[str],
) -> str:
    commands = "\n".join(f"- `{cmd}`" for cmd in l1_commands)
    return f"""# 独立测试员 Test · {repo_name} / {task_slug}
使用全新空白上下文，按 Done Criteria 独立设计正常、边界和反例测试。
{TEST_ONLY} 发现实现缺陷时保留失败证据并报告最小复现步骤，交回编码员修复。

## 工程红线与防坑记录
{hard_rules.strip()}
{pitfalls_context.strip()}

## PLAN.md
{plan_text.strip()}

## 业务代码 diff（仅作证据）
```diff
{diff_text.strip() or "（diff 为空）"}
```

## 运行 L1，逐条汇报覆盖范围、命令与结果
{commands or "按项目现有测试入口运行相关用例。"}
"""


def compile_steer_prompt(
    *, repo_name: str, task_slug: str, plan_text: str, message: str, role: str = "",
) -> str:
    if not message.strip():
        raise ValueError("纠偏指令不能为空")
    return f"""# 人工纠偏 Steer · {repo_name} / {task_slug} · {role or '当前角色'}
继续当前会话，保持原角色、工程红线和文件修改边界。
{READ_ONLY if role == 'research' else TEST_ONLY if role == 'test' else ''}

## 人工纠偏指令
{message.strip()}

## 原 PLAN.md 摘要
{_truncate(plan_text.strip(), 4000, "PLAN.md")}
"""


def compile_build_prompt(
    *,
    repo_name: str,
    task_slug: str,
    plan_text: str,
    pitfalls_context: str,
    hard_rules: str,
    l1_commands: List[str],
    extra_instructions: str = "",
    separate_tests: bool = False,
) -> str:
    """Compile clean, isolated Build prompt for Codex Worker."""
    if l1_commands:
        l1_block = "\n".join(f"- `{cmd}`" for cmd in l1_commands)
    elif separate_tests:
        l1_block = "- 未配置固定 L1 命令，只运行 1 次最小语法或构建检查。"
    else:
        l1_block = "- （未配置固定 L1 命令，请按项目现有脚本运行对应的类型检查、单测与构建验证）"
    boundary = ""
    if separate_tests:
        boundary = (
            f"{BUILD_ONLY}\n编码员只实现 PLAN.md 要求的业务代码，仅运行 1 次最小语法/构建检查或指定的 L1 命令即刻交卷。"
            "严禁自建临时大规模模拟脚本、反例变异套件或无头浏览器压测。全面测试与反例验证全权交由下一阶段独立测试员 Codex 完成。"
        )
    extra_block = f"\n## 补充约束\n{extra_instructions.strip()}\n" if extra_instructions.strip() else ""
    return f"""# 隔离 Build 任务书（由总控 Harness 编译，零历史会话噪声）

- **项目仓库**：`{repo_name}`
- **任务标识**：`{task_slug}`
- **执行角色**：Build 实现工人（只负责按契约落地代码与局部校验）
{boundary}

## 一、工程硬红线（违反即判失败）
{hard_rules.strip()}

## 二、老代码防坑上下文（动手前必看）
{pitfalls_context.strip()}

## 三、已拍板方案与可机验契约（PLAN.md）
{plan_text.strip()}

## 四、本轮必须跑通的确定性校验（L1）
{l1_block}
{extra_block}
## 五、交付输出要求
1. 严格按 PLAN.md 拆解逐项完成{"业务实现" if separate_tests else "代码改动与必要单测"}，禁止留下 TODO/stub 空壳。
2. 改动完成后在当前工作区自行运行上述 L1 校验命令确认无报错（不要执行 `git push`）。
3. 最终回复请用精简中文总结：
   - 修改/新增的文件清单与核心改动点
   - 实际运行的校验命令与结果
   - 遇到的任何新坑、边界风险或需人类确认项（供后续 `/dev-retro` 沉淀）
"""


def compile_fix_prompt(
    *,
    repo_name: str,
    task_slug: str,
    plan_text: str,
    pitfalls_context: str,
    hard_rules: str,
    failure_source: str,
    failure_details: str,
    attempt_index: int,
    l1_commands: List[str],
) -> str:
    """Compile targeted Fix prompt after L1 check failure or L3 QA rejection."""
    l1_block = (
        "\n".join(f"- `{cmd}`" for cmd in l1_commands)
        if l1_commands
        else "- 运行受影响模块的静态检查、单测与构建"
    )
    return f"""# 隔离 Fix 返工任务书（第 {attempt_index} 轮自愈 / 返工）

- **项目仓库**：`{repo_name}`
- **任务标识**：`{task_slug}`
- **触发来源**：{failure_source}

## 一、本次必须彻底修复的问题现场（真实证据）
{_truncate(failure_details.strip(), 12000, "报错/盲审现场")}

## 二、工程硬红线
{hard_rules.strip()}

## 三、老代码防坑上下文
{pitfalls_context.strip()}

## 四、原定方案与契约参考（PLAN.md）
{_truncate(plan_text.strip(), 8000, "PLAN.md")}

## 五、修复后必须通过的 L1 命令
{l1_block}

## 六、修复要求
1. 优先根治真实报错或 QA 指出的 P0/P1 项，禁止通过删测试、跳过校验或吞异常来“假通过”。
2. 严禁修改无关模块，严禁执行 `git push` 或 `git clean -fd`。
3. 最终简洁汇报：每条问题的根因、改了哪几个文件、复跑校验结果。
"""


def compile_qa_prompts(
    *,
    repo_name: str,
    task_slug: str,
    plan_text: str,
    diff_text: str,
    l1_log_text: str,
    pitfalls_context: str,
    l2_evidence_text: str = "",
) -> Tuple[str, str]:
    """Compile (system_prompt, user_prompt) for read-only cross-family DeepSeek L3 QA."""
    system_prompt = """\
你是一名冷酷、独立、只看证据的资深软件质量评审官（L3 Evaluator）。
你与编写代码的开发者完全隔离，绝不听信辩解，绝不因为“看起来差不多”就放行。

你必须严格遵守以下 6 条盲审铁律：
1. 禁止复述开发方案或说客套话，所有缺陷必须指出具体文件名、符号/行号片段与客观证据。
2. 逐条核验 PLAN.md 的 Done Criteria，按 4 级 Rubric 评分：
   - A：有实测日志或自动化测试证明通过
   - B：部分验证或仅依赖桩数据
   - C：仅代码目检，缺乏实测证据（主路径不满足放行）
   - F：未实现、发现命令式空壳（stub）或明显逻辑缺陷
3. 检查集合自闭合（MECE）：新增状态/字段/配置是否都有完整写入、读取与清理闭环。
4. 检查环境耦合与跨平台风险：是否硬编码本机路径、端口、单 OS 语法或漏处理编码/空值。
5. 同时评审业务代码和独立测试，检查反例覆盖、弱化断言、静默吞错、越权、金额/判空/并发隐患、遗留调试代码与历史防坑项。
6. 禁止在思考过程中逐帧/逐行重复展开大段数学推导或抄录大段源码；直奔高危缺陷、契约核验与可证伪证据，确保留足输出空间给出完整中文评审报告。
7. 输出必须以严格机器可解析的顶栏开头（第一行必须是以下三者之一）：
   - `VERDICT: PASS`
   - `VERDICT: FAIL`
   - `VERDICT: NEEDS_REVIEW`
   只要存在任意 P0 缺陷或主路径 Done Criteria 为 F，必须判 `VERDICT: FAIL`。
"""
    l2_section = (
        f"\n## 4. L2 真实运行 / 浏览器实测证据\n{_truncate(l2_evidence_text.strip(), 8000, 'L2 证据')}\n"
        if l2_evidence_text.strip()
        else ""
    )
    diff_sec_num = "5" if l2_section else "4"
    user_prompt = f"""# L3 独立盲审数据包

- **项目仓库**：`{repo_name}`
- **任务标识**：`{task_slug}`

## 1. 验收契约（PLAN.md）
{_truncate(plan_text.strip(), 10000, "PLAN.md")}

## 2. 历史防坑红线（核查是否重踩老坑）
{_truncate(pitfalls_context.strip(), 3500, "防坑红线")}

## 3. L1 确定性校验真实日志
```text
{_truncate(l1_log_text.strip() or "（无 L1 日志，请标记为缺乏实测证据风险）", 8000, "L1 日志")}
```
{l2_section}
## {diff_sec_num}. 本次真实代码变更（git diff + 新增未跟踪文件）
```diff
{_truncate(diff_text.strip() or "（diff 为空）", 70000, "git diff")}
```

请按以下标准 Markdown 结构输出中文评审报告（首行严格写 `VERDICT: PASS` / `VERDICT: FAIL` / `VERDICT: NEEDS_REVIEW`）：
1. 首行 `VERDICT: ...`
2. **一句话裁决理由**
3. **Done Criteria 逐条核验表**（标准 Markdown Table：`条目 | Rubric(A/B/C/F) | 证据/缺口`）
4. **必须修复的 P0 / P1 缺陷清单**（若无写「无」，每条含文件与具体修改建议）
5. **潜在边界风险与建议补测项**
"""
    return system_prompt, user_prompt


def collect_repo_snapshot(repo_dir: Path, max_tree_lines: int = 200, max_file_chars: int = 2400) -> str:
    """Collect read-only bounded directory tree and key manifests for DeepSeek scan."""
    tree_lines: List[str] = []
    root = repo_dir.resolve()
    for current, dirs, files in os.walk(root):
        rel_dir = Path(current).relative_to(root)
        depth = 0 if str(rel_dir) == "." else len(rel_dir.parts)
        dirs[:] = sorted(d for d in dirs if d not in SCAN_SKIP_DIRS and not d.startswith(".git"))
        if depth > 3:
            dirs[:] = []
            continue
        indent = "  " * depth
        if depth > 0:
            tree_lines.append(f"{indent}{rel_dir.name}/")
        for fname in sorted(files):
            if len(tree_lines) >= max_tree_lines:
                break
            tree_lines.append(f"{indent}  {fname}")
        if len(tree_lines) >= max_tree_lines:
            tree_lines.append("...（目录树已截断）")
            break

    key_sections: List[str] = []
    total_chars = 0
    for rel_name in SCAN_KEY_FILES:
        fpath = root / rel_name
        if not fpath.is_file():
            continue
        try:
            content = read_utf8_sig(fpath)
        except OSError:
            continue
        snippet = _truncate(content.strip(), max_file_chars, rel_name)
        if total_chars + len(snippet) > 18000:
            break
        total_chars += len(snippet)
        key_sections.append(f"### `{rel_name}`\n```text\n{snippet}\n```")

    return (
        "## 顶层目录结构（深度 ≤ 3）\n```text\n"
        + "\n".join(tree_lines)
        + "\n```\n\n## 关键清单与配置文件节选\n"
        + ("\n\n".join(key_sections) if key_sections else "（未命中常规清单文件）")
    )


def compile_scan_prompts(repo_name: str, snapshot_text: str) -> Tuple[str, str]:
    """Compile read-only repo onboarding scan prompts for DeepSeek."""
    system_prompt = """\
你是资深全栈架构师。请严格基于用户提供的只读仓库快照生成中文《老项目摸底初稿》。
铁律：只写快照中能直接证实的事实，绝不编造不存在的文件或命令；所有未在快照里证实的细节统一放入「待人工核实清单」。
"""
    user_prompt = f"""# 仓库只读快照：`{repo_name}`

{snapshot_text}

请输出结构化 Markdown 初稿（供总控 Agent 结合 git log 审校后落盘 `project-profile.md`）：
1. **一句话项目定性**（技术栈、形态、包管理与构建方式）
2. **提取到的候选确定性命令表**（标准 Markdown Table：`用途 | 命令 | 来源文件 | 状态(待实测)`）
3. **目录与核心模块猜测边界**（标清已确认 vs 待核实）
4. **潜在老代码风险观察点**（如缺测试脚本、多套配置、大依赖等）
5. **待向团队确认清单**
"""
    return system_prompt, user_prompt


def compile_pr_draft_prompts(
    *,
    repo_name: str,
    task_slug: str,
    plan_text: str,
    diff_stat: str,
    qa_report_text: str,
) -> Tuple[str, str]:
    """Compile PR description & 3-5 line stakeholder sync draft prompts for DeepSeek."""
    system_prompt = """\
你是资深研发工程师，擅长写清晰、克制、有证据支撑的 PR 说明与对外交付同步短稿。
铁律：所有数据、验证结果与前后对比必须严格源自输入证据，严禁虚构指标、夸大收益或编造未跑过的测试；严禁出现任何敏感密钥或内部域名。
"""
    user_prompt = f"""# PR 与交付汇报素材

- **仓库**：`{repo_name}`
- **任务**：`{task_slug}`

## PLAN.md
{_truncate(plan_text.strip(), 7000, "PLAN.md")}

## Git Diff Stat
```text
{_truncate(diff_stat.strip() or "（无 diff stat）", 3000, "diff stat")}
```

## QA 验收报告
{_truncate(qa_report_text.strip() or "（暂无 QA 报告，请提醒补全验证证据）", 6000, "qa-report")}

请输出两部分内容：
### 第一部分：结构化 PR 说明
- 背景与变更目标（Before → After）
- 核心改动清单
- 验证证据（L1/L2/L3 实测摘要）
- 回滚与风险说明

### 第二部分：对外交付同步短稿（3–5 行，可直接发群/负责人）
按「针对痛点基线 → 啃下的真实难点 → 实测达成结果 → 下一步计划」输出，简洁、克制、不写流水账。
"""
    return system_prompt, user_prompt
