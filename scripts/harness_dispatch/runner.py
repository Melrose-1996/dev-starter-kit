"""Task state machine and bounded semi-auto self-healing runner.

Design lineage:
- Deterministic L1 loop boundary with hard `max_iterations` cap
- Explicit human pause boundary (persist `state.json` & exit cleanly on failure)
"""

from __future__ import annotations

import inspect
import json
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from .adapters import AntigravityProbe, CodexAdapter, DeepSeekAdapter, ProviderResult, resolve_binary
from .billing import append_ledger_entry, now_iso
from .config import HarnessConfig, clamp_qa_max_tokens, read_utf8_sig, write_utf8_no_bom
from .context_compiler import (
    BUILD_ONLY,
    collect_repo_snapshot,
    compile_build_prompt,
    compile_fix_prompt,
    compile_pr_draft_prompts,
    compile_qa_prompts,
    compile_research_prompt,
    compile_scan_prompts,
    compile_steer_prompt,
    compile_test_prompt,
    extract_hard_rules,
    extract_pitfall_context,
)
from .live import LiveLog, read_live_status, read_live_tail
from .pane import build_interactive_codex_argv, build_watch_command_argv, launch_pane
from .worktree import (
    capture_git_diff,
    current_branch,
    ensure_git_repo,
    prepare_worktree,
    status_porcelain,
)


def parse_qa_verdict(report_text: str) -> str:
    """Deterministically parse `VERDICT: PASS|FAIL|NEEDS_REVIEW` from QA output."""
    for line in report_text.splitlines()[:15]:
        m = re.search(r"VERDICT\s*[:：]\s*(PASS|FAIL|NEEDS_REVIEW)\b", line, flags=re.IGNORECASE)
        if m:
            return m.group(1).upper()
    # Fallback search anywhere in the document
    m_any = re.search(r"VERDICT\s*[:：]\s*(PASS|FAIL|NEEDS_REVIEW)\b", report_text, flags=re.IGNORECASE)
    if m_any:
        return m_any.group(1).upper()
    return "NEEDS_REVIEW"


def _default_state(repo_name: str, repo_dir: Path, task_dir: Path) -> Dict[str, Any]:
    return {
        "schema_version": 1,
        "repo": repo_name,
        "repo_dir": str(repo_dir),
        "task_slug": task_dir.name,
        "task_dir": str(task_dir),
        "status": "planned",
        "branch": "",
        "worktree_path": "",
        "codex_thread_id": "",
        "role_thread_ids": {},
        "next_seq": 1,
        "runs": [],
        "updated_at": now_iso(),
    }


def load_task_state(task_dir: Path, repo_name: str, repo_dir: Path) -> Dict[str, Any]:
    state_file = task_dir / "state.json"
    if state_file.is_file():
        try:
            data = json.loads(read_utf8_sig(state_file))
            if isinstance(data, dict):
                return {**_default_state(repo_name, repo_dir, task_dir), **data}
        except Exception:
            pass
    return _default_state(repo_name, repo_dir, task_dir)


def save_task_state(task_dir: Path, state: Dict[str, Any], next_step_hint: str = "") -> None:
    state["updated_at"] = now_iso()
    # A watcher or a steering process may read state as soon as thread.started arrives.
    task_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=task_dir, delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        write_utf8_no_bom(pending, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        pending.replace(task_dir / "state.json")
    finally:
        pending.unlink(missing_ok=True)

    runs_lines: List[str] = []
    for run in state.get("runs", [])[-12:]:
        raw_seq = run.get("seq")
        if isinstance(raw_seq, int) and not isinstance(raw_seq, bool):
            seq_str = f"{raw_seq:02d}"
        elif raw_seq is None:
            seq_str = "?"
        else:
            seq_str = str(raw_seq)
        runs_lines.append(
            f"- `#{seq_str}` [{run.get('stage')}] "
            f"provider=`{run.get('provider')}` status=`{run.get('status')}` "
            f"artifact=`{run.get('artifact', '-')}`"
        )
    runs_block = "\n".join(runs_lines) if runs_lines else "- （尚未有派单执行记录）"
    sessions = " / ".join(f"{role}=`{tid}`" for role, tid in state.get("role_thread_ids", {}).items())
    task_arg = f'--task-dir "{task_dir}"'
    target = f'{task_arg} --repo "{state.get("repo_dir") or "."}"'

    progress_md = f"""# 任务断点接力快照（自动维护）

- **仓库**：`{state.get('repo')}`
- **任务**：`{state.get('task_slug')}`
- **当前状态**：`{state.get('status')}`
- **工作分支**：`{state.get('branch') or '-'}`
- **隔离 Worktree**：`{state.get('worktree_path') or '（未启用，使用当前工作区）'}`
- **最新 Codex 会话**：`{state.get('codex_thread_id') or '-'}`
- **角色会话**：{sessions or '-'}
- **最后更新时间**：`{state.get('updated_at')}`

## 观察与干预（默认最近会话，可用 --role 指定角色）
```text
dispatch.py watch {task_arg} --until-idle
dispatch.py steer {target} --message "补充纠偏指令"
dispatch.py attach {target} --pane
dispatch.py settle {target}
```

## 执行轨迹（只追加留档，不覆盖现场）
{runs_block}

## 下一步建议动作
{next_step_hint or '回到 Antigravity 主对话核对最新产物并决定下一步。'}
"""
    write_utf8_no_bom(task_dir / "progress.md", progress_md)


def _execution_dir(state: Dict[str, Any], repo: Path) -> Path:
    path = Path(state.get("worktree_path") or repo)
    if not path.is_dir():
        raise FileNotFoundError(f"任务工作区不存在，已停止以免误用主仓库：{path}")
    return path


def get_task_status(task_dir: Path, repo_dir: Optional[Path] = None) -> Dict[str, Any]:
    task_dir = task_dir.resolve()
    repo = repo_dir.resolve() if repo_dir else Path.cwd()
    state = load_task_state(task_dir, repo.name, repo)
    target = Path(state.get("worktree_path") or repo_dir or state["repo_dir"]).resolve()
    return {
        "ok": True, "status": state["status"], "state": state,
        "live_status": read_live_status(task_dir), "live_tail": read_live_tail(task_dir, 15),
        "exec_dir": str(target), "dirty_files": status_porcelain(target) if target.is_dir() else [],
    }


def _session_thread(state: Dict[str, Any], role: str) -> Tuple[str, str]:
    threads = state["role_thread_ids"]
    tid = threads.get(role) if role else state["codex_thread_id"]
    if not tid or str(tid).startswith("-"):
        raise ValueError(f"未找到可恢复的 Codex 会话（{role or '最新'}），请先检查 status。")
    return role or next((r for r, value in threads.items() if value == tid), ""), tid


def _supported_kwargs(method: Callable[..., Any], **options: Any) -> Dict[str, Any]:
    params = inspect.signature(method).parameters
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return options
    return {k: v for k, v in options.items() if k in params and params[k].kind != inspect.Parameter.POSITIONAL_ONLY}


def _next_seq(state: Dict[str, Any]) -> int:
    seq = int(state.get("next_seq", 1) or 1)
    state["next_seq"] = seq + 1
    return seq


def detect_l1_command_syntax_error(cmd: str, l1_log: str, platform_name: str = sys.platform) -> str:
    """Identify shell diagnostics without treating test fixture errors as missing commands."""
    if platform_name.lower().startswith("win"):
        # cmd.exe uses double quotes and a caret escape outside quotes.
        quoted = escaped = False
        for char in cmd:
            if escaped:
                escaped = False
            elif char == '"':
                quoted = not quoted
            elif not quoted and char == "^":
                escaped = True
            elif not quoted and char in "<>":
                return f"Windows 命令含未转义的重定向符 {char}，请改用独立脚本"

    first_token = cmd.strip().split()[0].strip("'\"") if cmd.strip() else ""
    for raw in l1_log.splitlines():
        line = raw.strip()
        if re.match(r"^(?:AssertionError|FileNotFoundError|Error|FAIL|Expected|Actual):", line, re.I):
            continue
        if re.match(
            r"^(?:系统找不到指定的文件|此时不应有|命令语法不正确|The system cannot find the file specified|The syntax of the command is incorrect)",
            line,
            re.I,
        ):
            return "shell 找不到指定文件或命令语法有误"
        if re.match(
            r"""^(?:'[^']+'|"[^"]+"|[^\s:]+)?\s*"""
            r"(?:is not recognized as an internal or external command|不是内部或外部命令)", line, re.I,
        ):
            return "shell 无法识别命令，请核对命令名及 PATH"
        # Strip only shell prefixes. A traceback such as FileNotFoundError:
        # [Errno 2] No such file or directory must still reach the worker.
        diagnostic = re.sub(r"^(?:.*/)?(?:ba|z|da|k)?sh:\s*(?:(?:line )?\d+:\s*)?", "", line, flags=re.I)
        if re.fullmatch(r"(?:\S+:\s*)?command not found(?::\s*.+)?", diagnostic, re.I):
            return "shell 找不到命令，请核对命令名及 PATH"
        missing = re.fullmatch(r"(.+?):\s*(?:not found|No such file or directory)", diagnostic, re.I)
        if missing and (diagnostic != line or (first_token and missing[1].strip("'\"") == first_token)):
            return "shell 找不到 L1 命令或脚本，请核对路径"
        if re.fullmatch(r".*?python[\d.]*(?:\.exe)?: can't open file .+: \[Errno 2\] No such file or directory",
                        line, re.I):
            return "Python 找不到 L1 脚本，请核对路径"
    return ""


def _decode_l1_output(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        # Localized cmd.exe errors may use the Windows OEM code page.
        return data.decode("oem" if sys.platform == "win32" else "utf-8", errors="replace")


def run_l1_checks(
    cwd: Path,
    commands: List[str],
    log_path: Path,
    *,
    timeout_sec: int = 300,
) -> Tuple[bool, str]:
    """Run deterministic L1 shell commands sequentially; exit 0 for all = pass."""
    if not commands:
        msg = "L1_SKIPPED: 未配置项目的 L1 确定性校验命令（请通过 --l1-cmd 或 local-config.json 的 projects.<repo>.l1Commands 配置）。"
        write_utf8_no_bom(log_path, msg + "\n")
        return True, msg

    sections: List[str] = []
    all_passed = True

    for idx, cmd in enumerate(commands, start=1):
        started = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=str(cwd),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout_sec,
                check=False,
            )
            rc = proc.returncode
            out = _decode_l1_output(proc.stdout)
            err = _decode_l1_output(proc.stderr)
        except subprocess.TimeoutExpired:
            rc = 124
            out = ""
            err = f"Command timed out after {timeout_sec}s"
        elapsed = time.monotonic() - started

        sections.append(
            f"=== L1 [{idx}/{len(commands)}] rc={rc} ({elapsed:.2f}s) :: {cmd} ===\n"
            + (f"[STDOUT]\n{out.strip()}\n" if out.strip() else "")
            + (f"[STDERR]\n{err.strip()}\n" if err.strip() else "")
        )
        if rc != 0:
            all_passed = False
            break

    full_log = "\n".join(sections).strip() + "\n"
    write_utf8_no_bom(log_path, full_log)
    return all_passed, full_log


def _resolve_l1_commands(config: HarnessConfig, repo_name: str, cli_cmds: List[str]) -> List[str]:
    if cli_cmds:
        return [c.strip() for c in cli_cmds if c.strip()]
    proj_cfg = config.project_config(repo_name)
    cfg_cmds = proj_cfg.get("l1Commands", [])
    if isinstance(cfg_cmds, list):
        return [str(c).strip() for c in cfg_cmds if str(c).strip()]
    return []


def _rel_artifact(vault_root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(vault_root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def _is_dry_run_qa_file(path: Path) -> bool:
    try:
        return read_utf8_sig(path).lstrip().startswith("[DRY-RUN]")
    except OSError:
        return False


def _latest_real_qa_report(runs_dir: Path) -> Optional[Path]:
    if not runs_dir.is_dir():
        return None
    for candidate in reversed(sorted(runs_dir.glob("*-qa-deepseek.md"))):
        if not _is_dry_run_qa_file(candidate):
            return candidate
    return None


class HarnessRunner:
    """Orchestrates isolated Codex & DeepSeek stages over a shared work-vault task dir."""

    def __init__(
        self,
        config: HarnessConfig,
        *,
        codex_adapter: Optional[CodexAdapter] = None,
        deepseek_adapter: Optional[DeepSeekAdapter] = None,
        agy_probe: Optional[AntigravityProbe] = None,
        l1_runner: Optional[Callable[[Path, List[str], Path], Tuple[bool, str]]] = None,
    ) -> None:
        self.config = config
        self.codex = codex_adapter or CodexAdapter(config)
        self.deepseek = deepseek_adapter or DeepSeekAdapter(config)
        self.agy_probe = agy_probe or AntigravityProbe(config)
        self.l1_runner = l1_runner or run_l1_checks

    def _probe_agy_usage(self) -> Tuple[Optional[Dict[str, Any]], str]:
        if type(self.agy_probe).probe_usage is not AntigravityProbe.probe_usage:
            return self.agy_probe.probe_usage()
        if type(self.agy_probe).snapshot_usage is not AntigravityProbe.snapshot_usage:
            snap = self.agy_probe.snapshot_usage()
            return snap, ("" if snap is not None else "agy usage 未返回配额数据")
        return self.agy_probe.probe_usage()

    def _record_usage(
        self,
        *,
        repo_name: str,
        task_slug: str,
        stage: str,
        result: ProviderResult,
        artifact_path: Path,
        quota_snapshot: Optional[Dict[str, Any]] = None,
        note: str = "",
    ) -> None:
        append_ledger_entry(
            self.config.billing_dir,
            {
                "repo": repo_name,
                "task_slug": task_slug,
                "stage": stage,
                "provider": result.provider,
                "model": result.model,
                "billing_mode": result.billing_mode,
                "tokens": result.tokens.to_dict(),
                "cost": result.cost.to_dict(),
                "quota_snapshot": quota_snapshot,
                "duration_ms": result.duration_ms,
                "ok": result.ok,
                "artifact": _rel_artifact(self.config.vault_root, artifact_path),
                "note": note,
            },
        )

    def _load_plan_and_pitfalls(self, task_dir: Path, repo_name: str) -> Tuple[str, str]:
        plan_path = task_dir / "PLAN.md"
        if not plan_path.is_file():
            raise FileNotFoundError(
                f"未找到 {plan_path}。按铁律必须先运行 `/feature-plan` 落盘 PLAN.md 并通过拍板门 #1。"
            )
        plan_text = read_utf8_sig(plan_path)
        proj_vault_dir = self.config.resolve_project_vault_dir(repo_name)
        pitfalls_ctx = extract_pitfall_context(proj_vault_dir / "pitfalls.md", plan_text)
        return plan_text, pitfalls_ctx

    get_task_status = staticmethod(get_task_status)

    @contextmanager
    def _live(
        self, task_dir: Path, stage: str, provider: str, model: str, outcome: Dict[str, Any],
        open_pane: bool, pane_backend: str, stream_stderr: bool,
    ) -> Iterator[LiveLog]:
        live = LiveLog(task_dir / "runs", stage=stage, provider=provider, model=model, echo_stderr=stream_stderr)
        try:
            live.emit(provider, f"开始 {stage}" + (f" | {model}" if model else ""))
            if open_pane:
                argv = build_watch_command_argv(
                    kit_root=self.config.kit_root, task_dir=task_dir, config_path=self.config.config_path,
                )
                pane = launch_pane(command_argv=argv, cwd=self.config.kit_root,
                                   title=f"Harness {stage}", preferred_backend=pane_backend)
                live.emit("pane", pane.get("error") or pane["note"])
                if not pane["launched"] or pane["backend"] == "tmux-detached":
                    live.emit("watch", pane["fallback_command"])
            yield live
        except BaseException as exc:
            live.close(status="interrupted" if isinstance(exc, KeyboardInterrupt) else "error")
            raise
        else:
            live.close(status=outcome.get("status", "done"))

    def _call_codex(
        self, *, live_log: Optional[LiveLog] = None, on_thread_id: Optional[Callable[[str], None]] = None,
        resume_thread_id: str = "", sandbox: str = "workspace-write", **kwargs: Any,
    ) -> ProviderResult:
        adapter = self.codex
        if sandbox == "read-only" and type(adapter).run is CodexAdapter.run:
            # The adapter allows extraArgs to override --sandbox. Never inherit
            # those overrides for research. exec resume takes config overrides.
            args = ["-c", 'sandbox_mode="read-only"', "-c", 'approval_policy="never"'] if resume_thread_id else []
            adapter = CodexAdapter(replace(adapter.config, codex_extra_args=args))
        options = _supported_kwargs(adapter.run, live_log=live_log, on_thread_id=on_thread_id,
                                    resume_thread_id=resume_thread_id, sandbox=sandbox)
        if resume_thread_id and "resume_thread_id" not in options:
            raise ValueError("当前适配器不支持恢复会话")
        if sandbox == "read-only" and "sandbox" not in options:
            raise ValueError("当前适配器不支持只读沙箱")
        return adapter.run(**kwargs, **options)

    def _call_deepseek(self, *, live_log: Optional[LiveLog] = None, **kwargs: Any) -> ProviderResult:
        chat = self.deepseek.chat_completion
        return chat(**_supported_kwargs(chat, live_log=live_log, stream=True, **kwargs))

    def _deepseek_ready(self) -> bool:
        return bool(self.config.deepseek_api_key or
                    type(self.deepseek).chat_completion is not DeepSeekAdapter.chat_completion)

    def _draft(
        self, *, task_dir: Path, stage: str, model: str, dry_run: bool, open_pane: bool,
        pane_backend: str, stream_stderr: bool, **kwargs: Any,
    ) -> ProviderResult:
        if dry_run or not self._deepseek_ready():
            return self._call_deepseek(model=model, dry_run=dry_run, **kwargs)
        outcome: Dict[str, Any] = {}
        with self._live(task_dir, stage, "deepseek", model, outcome, open_pane, pane_backend, stream_stderr) as live:
            result = self._call_deepseek(model=model, dry_run=False, live_log=live, **kwargs)
            outcome["status"] = "done" if result.ok else "error"
            return result

    def _interactive(
        self, *, task_dir: Path, state: Dict[str, Any], exec_dir: Path, role: str,
        pane_backend: str, dry_run: bool, prompt: str = "", thread_id: str = "",
        model: str = "", effort: str = "", stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        stage = "attach" if thread_id else role
        seq = state["next_seq"]
        path = task_dir / "runs" / f"{seq:02d}-{stage}-prompt.md"
        argv = build_interactive_codex_argv(
            codex_binary=resolve_binary(self.config.codex_binary) or self.config.codex_binary,
            exec_dir=exec_dir, prompt_path=path if prompt else None, resume_thread_id=thread_id,
            model=model or self.config.codex_model, effort=effort or self.config.codex_effort,
        )
        if role == "research":
            argv.extend(["--sandbox", "read-only"])
        preview = {"command_preview": argv, "exec_dir": str(exec_dir), "thread_id": thread_id,
                   "prompt_chars": len(prompt), "prompt_preview": prompt[:500]}
        if dry_run:
            return {**preview, "ok": True, "dry_run": True, "status": "dry_run"}
        if prompt:
            write_utf8_no_bom(path, prompt)
        outcome: Dict[str, Any] = {}
        with self._live(task_dir, stage, "codex", model or self.config.codex_model, outcome,
                        False, pane_backend, stream_stderr) as live:
            if thread_id:
                live.set_thread_id(thread_id)
            pane = launch_pane(command_argv=argv, cwd=exec_dir, title=f"Harness {stage}", preferred_backend=pane_backend)
            ok = pane["launched"]
            if not ok and sys.stdin.isatty() and sys.stdout.isatty():
                live.emit("codex", "在当前终端启动交互会话")
                try:
                    rc = subprocess.run(argv, cwd=str(exec_dir), check=False).returncode
                    ok = rc == 0
                    if not ok:
                        pane["error"] = f"Codex 交互会话退出码 {rc}"
                except OSError as exc:
                    pane["error"] = str(exc)
            outcome["status"] = "awaiting_settle" if ok else "interactive_failed"
            hint = "退出交互会话后运行 dispatch.py settle 补跑 L1 并保存 diff。"
            if not ok:
                hint = pane.get("error") or pane["note"]
            else:
                state["interactive_role"] = role
                if thread_id:
                    state["codex_thread_id"] = thread_id
            state["status"] = outcome["status"]
            state["runs"].append({"seq": _next_seq(state), "stage": stage, "provider": "codex",
                                  "status": state["status"], "artifact": path.name if prompt else thread_id})
            save_task_state(task_dir, state, hint)
            return {**preview, **outcome, "ok": ok, "pane": pane, "next_step": hint}

    def _check_and_capture(
        self, *, exec_dir: Path, runs_dir: Path, state: Dict[str, Any], seq: int,
        stage: str, commands: List[str], live: LiveLog,
    ) -> Tuple[bool, str, Path, Path]:
        prefix = f"{seq:02d}-{stage}"
        l1_path = runs_dir / f"{prefix}-l1.log"
        live.emit("L1", f"校验 {len(commands)} 条命令")
        ok, log = self.l1_runner(exec_dir, commands, l1_path)
        stat, diff = capture_git_diff(exec_dir)
        patch = runs_dir / f"{prefix}-diff.patch"
        write_utf8_no_bom(patch, diff or "# empty diff\n")
        status = "l1_skipped" if log.startswith("L1_SKIPPED:") else ("l1_passed" if ok else "l1_failed")
        live.emit("L1", f"{status} | {l1_path.name} | {patch.name}")
        state["runs"].append({
            "seq": seq, "stage": stage, "provider": "l1" if stage == "settle" else "codex",
            "status": status, "artifact": patch.name, "l1_log": l1_path.name,
            "diff_stat_lines": len(stat.splitlines()),
        })
        return ok, log, patch, l1_path

    def _run_worker(
        self, *, stage: str, task_dir: Path, exec_dir: Path, state: Dict[str, Any],
        prompt: str, model: str, effort: str, dry_run: bool, open_pane: bool,
        pane_backend: str, stream_stderr: bool, commands: Optional[List[str]] = None,
        max_retries: Optional[int] = 1, interactive: bool = False,
        resume_thread_id: str = "", role: str = "",
    ) -> Dict[str, Any]:
        """Use one fresh Codex invocation per attempt. Only steer may resume."""
        runs = task_dir / "runs"
        role = role or stage
        research = role == "research"
        if interactive:
            state["interactive_l1"] = commands or []
            return self._interactive(
                task_dir=task_dir, state=state, exec_dir=exec_dir, role=role, prompt=prompt,
                model=model, effort=effort, dry_run=dry_run, pane_backend=pane_backend, stream_stderr=stream_stderr,
            )
        cap = max(1, min(3, self.config.max_build_retries if max_retries is None else max_retries))
        base = {"repo": state["repo"], "exec_dir": str(exec_dir), "branch": state["branch"]}
        failure = ""
        patch: Optional[Path] = None
        l1_path: Optional[Path] = None
        last_log = ""
        passed = False

        def remember(tid: str) -> None:
            if tid:
                state["codex_thread_id"] = tid
                state["role_thread_ids"][role] = tid
                save_task_state(task_dir, state)

        def invoke(packet: str, prefix: str, live: Optional[LiveLog]) -> ProviderResult:
            return self._call_codex(
                prompt_text=packet, repo_dir=exec_dir, events_log_path=runs / f"{prefix}-codex.jsonl",
                last_message_path=runs / f"{prefix}-{'brief' if research else 'summary'}.md",
                model=model, effort=effort, dry_run=dry_run, live_log=live,
                sandbox="read-only" if research else "workspace-write",
                resume_thread_id=resume_thread_id, on_thread_id=None if dry_run else remember,
            )

        if dry_run:
            res = invoke(prompt, f"{state['next_seq']:02d}-{stage}", None)
            return {
                **base, "ok": res.ok, "dry_run": True, "status": "dry_run", "attempts": 0,
                "prompt_chars": len(prompt), "prompt_preview": prompt[:500], "command_preview": res.command_preview,
                "summary": res.output_text[:1200], "diff_path": "", "failure_reason": res.error,
                "thread_id": resume_thread_id, "next_step": "干跑预览完成，未写入状态与账本。",
            }

        state["status"] = {"build": "building", "fix": "fixing", "test": "testing",
                           "research": "researching", "steer": "steering"}[stage]
        with self._live(task_dir, stage, "codex", model or self.config.codex_model, state,
                        open_pane, pane_backend, stream_stderr) as live:
            if resume_thread_id:
                live.set_thread_id(resume_thread_id)
            quota = self._probe_agy_usage()[0] if stage == "build" else None
            for attempt in range(1, cap + 1):
                seq = _next_seq(state)
                name = stage if attempt == 1 else f"{stage}-retry-{attempt - 1}"
                prefix = f"{seq:02d}-{name}"
                packet = prompt
                if attempt > 1:
                    packet += (f"\n## 第 {attempt} 轮，上一轮 L1 失败\n{last_log[:12000]}\n"
                               "在原角色权限内修复问题，禁止删测试、跳过校验或吞异常。")
                write_utf8_no_bom(runs / f"{prefix}-prompt.md", packet)
                save_task_state(task_dir, state)
                res = invoke(packet, prefix, live)
                if res.thread_id and (state["codex_thread_id"] != res.thread_id
                                      or state["role_thread_ids"].get(role) != res.thread_id):
                    remember(res.thread_id)
                    live.set_thread_id(res.thread_id)
                events = runs / f"{prefix}-codex.jsonl"
                self._record_usage(repo_name=state["repo"], task_slug=task_dir.name, stage=name,
                                   result=res, artifact_path=events, quota_snapshot=quota if attempt == 1 else None)
                if not res.ok:
                    failure = res.error or "Codex 执行失败"
                    state["runs"].append({"seq": seq, "stage": name, "provider": "codex",
                                          "status": "error", "artifact": events.name, "error": failure})
                    live.emit("codex", failure)
                    break
                if research:
                    brief = runs / f"{prefix}-brief.md"
                    write_utf8_no_bom(brief, res.output_text.rstrip() + "\n")
                    base["brief_path"] = str(brief)
                    if stage == "research":
                        state["runs"].append({"seq": seq, "stage": name, "provider": "codex",
                                              "status": "done", "artifact": brief.name})
                        passed = True
                        break
                passed, last_log, patch, l1_path = self._check_and_capture(
                    exec_dir=exec_dir, runs_dir=runs, state=state, seq=seq, stage=name,
                    commands=commands or [], live=live,
                )
                if passed or load_task_state(task_dir, state["repo"], exec_dir)["next_seq"] > state["next_seq"]:
                    break
                if stage in ("build", "test", "fix"):
                    # run_l1_checks stops at the first failure. Ignore all earlier successful sections.
                    sections = re.split(r"(?m)^=== L1 \[\d+/\d+\] rc=\S+ .*? :: (.*) ===$", last_log)
                    cmd, log = sections[-2:] if len(sections) > 1 else ("\n".join(commands or []), last_log)
                    problem = detect_l1_command_syntax_error(cmd, log, sys.platform)
                    if problem:
                        failure = f"L1 命令本身存在 shell 语法或环境错误，已熔断防止无效重试（{problem}）"
                        state["runs"][-1]["failure_reason"] = failure
                        live.emit("L1", failure)
                        break
            # A long-running invocation can finish after a steer/attach command.
            # Keep sequence reservations and completed runs from both processes.
            latest = load_task_state(task_dir, state["repo"], exec_dir)
            seen = {entry["seq"] for entry in state["runs"] if "seq" in entry}
            state["runs"].extend(entry for entry in latest["runs"] if entry.get("seq") not in seen)
            if latest["next_seq"] > state["next_seq"]:
                state.update({key: value for key, value in latest.items() if key != "runs"})
                hint = "执行期间有新的会话介入，请核对最新状态和校验记录。"
            elif not passed:
                failure = failure or f"L1 连续 {attempt} 轮未通过，已熔断"
                state["status"] = f"paused_{stage}_failed"
                hint = f"{failure}。请在 Antigravity 核对 runs/ 下的执行记录。"
            elif research:
                state["status"] = "research_done"
                hint = "调研简报已保存，请在 Antigravity 核对后完善 PLAN.md。"
            elif last_log.startswith("L1_SKIPPED:") and stage in ("test", "steer"):
                state["status"] = "l1_skipped"
                hint = "未配置 L1。请运行 dispatch.py settle --l1-cmd 补跑确定性校验。"
            elif role in ("build", "fix") and state.get("separate_tests"):
                state["status"] = "ready_for_test"
                hint = "运行 dispatch.py test，由独立测试员验证实现。"
            else:
                state["status"] = "ready_for_qa"
                hint = "请在 Antigravity 完成 L2 实测，再运行 dispatch.py qa。"
            save_task_state(task_dir, state, hint)
            return {
                **base, "ok": passed, "status": state["status"], "attempts": attempt,
                "diff_path": str(patch or ""), "l1_log_path": str(l1_path or ""),
                "summary": res.output_text[:1200], "failure_reason": failure, "next_step": hint,
                "thread_id": res.thread_id or resume_thread_id or state["role_thread_ids"].get(role, ""),
            }

    def run_build(
        self,
        *,
        task_dir: Path,
        repo_dir: Path,
        use_worktree: bool = False,
        branch_name: Optional[str] = None,
        base_branch: Optional[str] = None,
        allow_dirty: bool = False,
        l1_cmds: Optional[List[str]] = None,
        max_retries: Optional[int] = None,
        model: str = "",
        effort: str = "",
        extra_instructions: str = "",
        dry_run: bool = False,
        interactive: bool = False,
        separate_tests: bool = False,
        open_pane: bool = False,
        pane_backend: str = "auto",
        stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        """Run isolated Codex Build + deterministic L1 bounded self-heal loop."""
        repo_root = ensure_git_repo(repo_dir)
        repo_name = repo_root.name
        task_dir = task_dir.resolve()

        plan_text, pitfalls_ctx = self._load_plan_and_pitfalls(task_dir, repo_name)
        hard_rules = extract_hard_rules(self.config.kit_root)
        state = load_task_state(task_dir, repo_name, repo_root)
        resolved_l1 = _resolve_l1_commands(self.config, repo_name, l1_cmds or [])

        state["separate_tests"] = separate_tests
        exec_dir = repo_root
        copied_files: List[str] = []
        if dry_run:
            state["branch"] = (branch_name or f"feat/{task_dir.name}") if use_worktree else current_branch(repo_root)
        elif use_worktree:
            proj_cfg = self.config.project_config(repo_name)
            copy_files = list(proj_cfg.get("worktreeCopyFiles", self.config.worktree_copy_files))
            wt_root_raw = proj_cfg.get("worktreeRoot")
            wt_root = Path(wt_root_raw) if isinstance(wt_root_raw, str) and wt_root_raw.strip() else None
            exec_dir, branch, copied_files = prepare_worktree(
                repo_dir=repo_root,
                task_slug=task_dir.name,
                copy_files=copy_files,
                branch_name=branch_name,
                base_branch=base_branch,
                worktree_root=wt_root,
            )
            state["worktree_path"] = str(exec_dir)
            state["branch"] = branch
        else:
            if not allow_dirty and status_porcelain(repo_root):
                raise RuntimeError(
                    "当前工作区存在未提交改动。请先提交/暂存，或显式传 `--allow-dirty`，或加 `--worktree` 开启物理隔离。"
                )
            state["branch"] = current_branch(repo_root)
            state["worktree_path"] = ""
        prompt = compile_build_prompt(
            repo_name=repo_name, task_slug=task_dir.name, plan_text=plan_text, pitfalls_context=pitfalls_ctx,
            hard_rules=hard_rules, l1_commands=resolved_l1, extra_instructions=extra_instructions,
            separate_tests=separate_tests,
        )
        result = self._run_worker(
            stage="build", task_dir=task_dir, exec_dir=exec_dir, state=state, prompt=prompt,
            commands=resolved_l1, max_retries=max_retries, model=model, effort=effort, dry_run=dry_run,
            interactive=interactive, open_pane=open_pane, pane_backend=pane_backend, stream_stderr=stream_stderr,
        )
        return {**result, "copied_files": copied_files}

    def run_research(
        self, *, task_dir: Path, repo_dir: Path, question: str = "", model: str = "", effort: str = "",
        dry_run: bool = False, open_pane: bool = False, pane_backend: str = "auto", stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        repo = ensure_git_repo(repo_dir)
        task_dir = task_dir.resolve()
        state = load_task_state(task_dir, repo.name, repo)
        target = _execution_dir(state, repo)
        state["branch"] = current_branch(target)
        # Research may precede the first PLAN.md.
        plan = read_utf8_sig(task_dir / "PLAN.md") if (task_dir / "PLAN.md").is_file() else ""
        pitfalls = self.config.resolve_project_vault_dir(repo.name) / "pitfalls.md"
        prompt = compile_research_prompt(
            repo_name=repo.name, task_slug=task_dir.name, plan_text=plan, question=question,
            hard_rules=extract_hard_rules(self.config.kit_root),
            pitfalls_context=extract_pitfall_context(pitfalls, plan + "\n" + question),
        )
        return self._run_worker(
            stage="research", task_dir=task_dir, exec_dir=target, state=state, prompt=prompt,
            model=model, effort=effort, dry_run=dry_run, open_pane=open_pane,
            pane_backend=pane_backend, stream_stderr=stream_stderr,
        )

    def run_test(
        self, *, task_dir: Path, repo_dir: Path, l1_cmds: Optional[List[str]] = None,
        max_retries: Optional[int] = None, model: str = "", effort: str = "", dry_run: bool = False,
        interactive: bool = False, open_pane: bool = False, pane_backend: str = "auto", stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        repo = ensure_git_repo(repo_dir)
        task_dir = task_dir.resolve()
        state = load_task_state(task_dir, repo.name, repo)
        target = _execution_dir(state, repo)
        state["branch"] = current_branch(target)
        state["separate_tests"] = True
        plan, pitfalls = self._load_plan_and_pitfalls(task_dir, repo.name)
        commands = _resolve_l1_commands(self.config, repo.name, l1_cmds or [])
        prompt = compile_test_prompt(
            repo_name=repo.name, task_slug=task_dir.name, plan_text=plan, pitfalls_context=pitfalls,
            hard_rules=extract_hard_rules(self.config.kit_root), diff_text=capture_git_diff(target)[1],
            l1_commands=commands,
        )
        return self._run_worker(
            stage="test", task_dir=task_dir, exec_dir=target, state=state, prompt=prompt,
            commands=commands, max_retries=max_retries, model=model, effort=effort, dry_run=dry_run,
            interactive=interactive, open_pane=open_pane, pane_backend=pane_backend, stream_stderr=stream_stderr,
        )

    def run_steer(
        self, *, task_dir: Path, repo_dir: Path, message: str, role: str = "",
        l1_cmds: Optional[List[str]] = None, model: str = "", effort: str = "", dry_run: bool = False,
        open_pane: bool = False, pane_backend: str = "auto", stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        repo = ensure_git_repo(repo_dir)
        task_dir = task_dir.resolve()
        state = load_task_state(task_dir, repo.name, repo)
        role, thread = _session_thread(state, role)
        plan = read_utf8_sig(task_dir / "PLAN.md") if (task_dir / "PLAN.md").is_file() else ""
        prompt = compile_steer_prompt(
            repo_name=repo.name, task_slug=task_dir.name, plan_text=plan, message=message, role=role,
        )
        if role in ("build", "fix") and state.get("separate_tests"):
            prompt += "\n" + BUILD_ONLY
        return self._run_worker(
            stage="steer", role=role, resume_thread_id=thread, task_dir=task_dir,
            exec_dir=_execution_dir(state, repo), state=state, prompt=prompt,
            commands=_resolve_l1_commands(self.config, repo.name, l1_cmds or []),
            model=model, effort=effort, dry_run=dry_run, open_pane=open_pane,
            pane_backend=pane_backend, stream_stderr=stream_stderr,
        )

    def run_attach(
        self, *, task_dir: Path, repo_dir: Path, role: str = "", dry_run: bool = False,
        open_pane: bool = True, pane_backend: str = "auto", stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        repo = ensure_git_repo(repo_dir)
        task_dir = task_dir.resolve()
        state = load_task_state(task_dir, repo.name, repo)
        role, thread = _session_thread(state, role)
        return self._interactive(
            task_dir=task_dir, exec_dir=_execution_dir(state, repo), state=state, role=role,
            thread_id=thread, dry_run=dry_run, pane_backend=pane_backend if open_pane else "none",
            stream_stderr=stream_stderr,
        )

    def run_settle(
        self, *, task_dir: Path, repo_dir: Path, l1_cmds: Optional[List[str]] = None,
        dry_run: bool = False, stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        repo = ensure_git_repo(repo_dir)
        task_dir = task_dir.resolve()
        state = load_task_state(task_dir, repo.name, repo)
        target = _execution_dir(state, repo)
        commands = _resolve_l1_commands(self.config, repo.name, l1_cmds or state.get("interactive_l1") or [])
        if dry_run:
            return {"ok": True, "dry_run": True, "status": "dry_run", "exec_dir": str(target),
                    "l1_commands": commands}
        state["branch"] = current_branch(target)
        with self._live(task_dir, "settle", "l1", "", state, False, "none", stream_stderr) as live:
            ok, details, patch, log = self._check_and_capture(
                exec_dir=target, runs_dir=task_dir / "runs", state=state, seq=_next_seq(state),
                stage="settle", commands=commands, live=live,
            )
            state["status"] = "ready_for_qa" if ok else "paused_settle_failed"
            hint = "核对差异与独立测试覆盖情况，再执行 L2 / L3。" if ok else "请检查 L1 日志并修复后重新 settle。"
            skipped = details.startswith("L1_SKIPPED:")
            if skipped:
                state["status"] = "l1_skipped"
                hint = "已保存 diff。请用 --l1-cmd 或项目配置指定命令后重新 settle。"
            elif ok:
                role = state.pop("interactive_role", "")
                state.pop("interactive_l1", None)
                if role in ("build", "fix") and state.get("separate_tests"):
                    state["status"] = "ready_for_test"
                    hint = "运行 dispatch.py test，由独立测试员验证实现。"
            save_task_state(task_dir, state, hint)
            return {"ok": ok, "status": state["status"], "exec_dir": str(target), "l1_ok": None if skipped else ok,
                    "diff_path": str(patch), "l1_log_path": str(log), "next_step": hint}

    def run_qa(
        self,
        *,
        task_dir: Path,
        repo_dir: Path,
        model: str = "",
        max_tokens: Optional[int] = None,
        reasoning_effort: str = "",
        dry_run: bool = False,
        run_l1: bool = False,
        l1_cmds: Optional[List[str]] = None,
        l1_log_path: Optional[Path] = None,
        l2_log_path: Optional[Path] = None,
        open_pane: bool = False,
        pane_backend: str = "auto",
        stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        """Run physically read-only cross-family DeepSeek L3 blind QA review."""
        task_dir = task_dir.resolve()
        runs_dir = task_dir / "runs"

        repo_root = ensure_git_repo(repo_dir)
        repo_name = repo_root.name
        state = load_task_state(task_dir, repo_name, repo_root)

        # If task ran inside a worktree, inspect that worktree
        inspect_dir = _execution_dir(state, repo_root)

        plan_text, pitfalls_ctx = self._load_plan_and_pitfalls(task_dir, repo_name)
        diff_stat, full_diff = capture_git_diff(inspect_dir)

        l2_path = Path(l2_log_path) if l2_log_path is not None else task_dir / "l2-evidence.md"
        if l2_log_path is not None and not l2_path.is_file():
            raise FileNotFoundError(f"指定的 L2 证据文件不存在：{l2_path}")
        l2_text = read_utf8_sig(l2_path) if l2_path.is_file() else ""

        want_l1 = bool(run_l1 or l1_cmds) and l1_log_path is None
        resolved_l1 = _resolve_l1_commands(self.config, repo_name, l1_cmds or [])
        l1_warning = ""
        qa_l1_log_path: Optional[Path] = None
        if want_l1 and not resolved_l1:
            l1_warning = "已启用 QA 前检但未配置 L1 命令，请传 --l1-cmd 或配置 projects.<repo>.l1Commands。"
            if not dry_run:
                return {"ok": False, "status": "config_error", "error": l1_warning}
        run_checks = want_l1 and not dry_run
        l1_text = ""
        if l1_log_path is not None:
            ext_log = Path(l1_log_path)
            if not ext_log.is_file():
                raise FileNotFoundError(f"指定的 L1 日志文件不存在：{ext_log}")
            l1_text = read_utf8_sig(ext_log)
        elif not run_checks:
            logs = sorted(runs_dir.glob("*-l1.log"), key=lambda path: path.stat().st_mtime_ns)
            if logs:
                l1_text = read_utf8_sig(logs[-1])
            elif want_l1:
                l1_text = f"[DRY-RUN] 待执行 L1 命令：{'; '.join(resolved_l1)}"

        chosen_model = model or self.config.deepseek_qa_model
        token_budget = self.config.deepseek_qa_max_tokens if max_tokens is None else clamp_qa_max_tokens(max_tokens)
        qa_effort = reasoning_effort or self.config.deepseek_qa_reasoning_effort
        ready = self._deepseek_ready()
        session = self._live(task_dir, "qa", "deepseek", chosen_model, state, open_pane, pane_backend, stream_stderr)
        with session if not dry_run and (ready or run_checks) else nullcontext() as live:
            if run_checks and live is not None:
                l1_seq = _next_seq(state)
                qa_l1_log_path = runs_dir / f"{l1_seq:02d}-qa-l1.log"
                live.emit("L1", "运行 QA 前置校验")
                l1_ok, l1_text = self.l1_runner(inspect_dir, resolved_l1, qa_l1_log_path)
                state["runs"].append({
                    "seq": l1_seq, "stage": "qa-l1", "provider": "l1",
                    "status": "l1_passed" if l1_ok else "l1_failed", "artifact": qa_l1_log_path.name,
                })
                if not l1_ok:
                    state["status"] = "paused_qa_l1_failed"
                    hint = f"QA 前置 L1 失败，已跳过盲审。请核对 {qa_l1_log_path} 并修复后重跑 dispatch.py qa --run-l1。"
                    save_task_state(task_dir, state, hint)
                    return {
                        "ok": False, "status": state["status"], "l1_ok": False, "l1_log_path": str(qa_l1_log_path),
                        "diff_stat": diff_stat, "error": hint, "next_step": hint,
                    }
                live.emit("L1", "QA 前置校验通过")

            sys_prompt, user_prompt = compile_qa_prompts(
                repo_name=repo_name,
                task_slug=task_dir.name,
                plan_text=plan_text,
                diff_text=full_diff,
                l1_log_text=l1_text,
                l2_evidence_text=l2_text,
                pitfalls_context=pitfalls_ctx,
            )

            quota_snap = self._probe_agy_usage()[0] if not dry_run and ready else None
            res = self._call_deepseek(
                system_prompt=sys_prompt, user_prompt=user_prompt, model=chosen_model,
                max_tokens=token_budget, reasoning_effort=qa_effort,
                dry_run=dry_run, live_log=live,
            )
            if dry_run:
                preview_seq = int(state.get("next_seq", 1) or 1)
                out: Dict[str, Any] = {
                    "ok": True,
                    "dry_run": True,
                    "verdict": "DRY_RUN",
                    "max_tokens": token_budget,
                    "reasoning_effort": qa_effort,
                    "status": "dry_run",
                    "report_path": "",
                    "target_path": str(runs_dir / f"{preview_seq:02d}-qa-deepseek.md"),
                    "diff_stat": diff_stat,
                    "prompt_chars": len(sys_prompt) + len(user_prompt),
                    "prompt_preview": user_prompt[:500],
                    "tokens": res.tokens.to_dict(),
                    "cost": res.cost.to_dict(),
                    "next_step": "干跑预览完成，未写入状态与账本。",
                }
                if l1_warning:
                    out["warning"] = l1_warning
                return out

            if not res.ok and res.exit_code == 2:
                if run_checks:
                    state["status"] = "qa_l1_passed"
                    save_task_state(
                        task_dir,
                        state,
                        next_step_hint=f"QA 前置 L1 已通过并留痕，但 DeepSeek 配置缺失：{res.error}",
                    )
                return {"ok": False, "status": "config_error", "error": res.error}

            runs_dir.mkdir(parents=True, exist_ok=True)
            seq = _next_seq(state)
            diff_snapshot = runs_dir / f"{seq:02d}-qa-diff.patch"
            write_utf8_no_bom(diff_snapshot, full_diff or "# empty diff\n")
            prompt_dump = runs_dir / f"{seq:02d}-qa-prompt.md"
            write_utf8_no_bom(prompt_dump, f"# SYSTEM\n{sys_prompt}\n\n# USER\n{user_prompt}")
            report_path = runs_dir / f"{seq:02d}-qa-deepseek.md"

            self._record_usage(
                repo_name=repo_name,
                task_slug=task_dir.name,
                stage="qa-l3",
                result=res,
                artifact_path=report_path,
                quota_snapshot=quota_snap,
            )

            if not res.ok:
                state["status"] = "paused_qa_error"
                state["runs"].append(
                    {
                        "seq": seq,
                        "stage": "qa-l3",
                        "provider": "deepseek",
                        "status": "error",
                        "artifact": prompt_dump.name,
                        "error": res.error,
                    }
                )
                save_task_state(task_dir, state, next_step_hint=f"DeepSeek QA 调用失败：{res.error}")
                return {"ok": False, "status": state["status"], "error": res.error}

            write_utf8_no_bom(report_path, res.output_text + "\n")
            verdict = parse_qa_verdict(res.output_text)
            state["status"] = "qa_passed" if verdict == "PASS" else "qa_failed"
            state["runs"].append(
                {
                    "seq": seq,
                    "stage": "qa-l3",
                    "provider": "deepseek",
                    "status": verdict.lower(),
                    "artifact": report_path.name,
                }
            )
            hint = (
                "L3 盲审 PASS！回到 Antigravity 核对 L2 真跑证据并汇总终审裁决，进入人工拍板门 #2 提 PR。"
                if verdict == "PASS"
                else (
                    f"L3 盲审裁决 `{verdict}`，已暂停落盘至 `{report_path.name}`。"
                    "请回到 Antigravity 拍板：有 Codex 时运行 `dispatch.py fix` 返工；无 Codex 时由 Antigravity 修复后重跑 `dispatch.py qa --run-l1`。"
                )
            )
            save_task_state(task_dir, state, next_step_hint=hint)

            out_ok: Dict[str, Any] = {
                "ok": True,
                "verdict": verdict,
                "status": state["status"],
                "report_path": str(report_path),
                "diff_stat": diff_stat,
                "tokens": res.tokens.to_dict(),
                "cost": res.cost.to_dict(),
                "next_step": hint,
            }
            if qa_l1_log_path is not None:
                out_ok["l1_log_path"] = str(qa_l1_log_path)
            return out_ok

    def run_fix(
        self,
        *,
        task_dir: Path,
        repo_dir: Path,
        feedback: str = "",
        l1_cmds: Optional[List[str]] = None,
        max_retries: Optional[int] = None,
        model: str = "",
        effort: str = "",
        dry_run: bool = False,
        open_pane: bool = False,
        pane_backend: str = "auto",
        stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        """Dispatch targeted Codex Fix from latest DeepSeek QA report or manual feedback."""
        task_dir = task_dir.resolve()
        runs_dir = task_dir / "runs"

        repo_root = ensure_git_repo(repo_dir)
        repo_name = repo_root.name
        state = load_task_state(task_dir, repo_name, repo_root)

        exec_dir = _execution_dir(state, repo_root)

        latest_qa = _latest_real_qa_report(runs_dir)
        failure_details = feedback.strip()
        failure_source = "人工批示返工"
        if latest_qa is not None:
            qa_text = read_utf8_sig(latest_qa)
            failure_source = f"L3 DeepSeek 盲审打回（{latest_qa.name}）"
            failure_details = (
                f"{qa_text}\n\n## 补充人工批示\n{failure_details}" if failure_details else qa_text
            )
        if not failure_details:
            raise ValueError("未找到有效历史 QA 报告且未提供 `--feedback`，无法构建返工任务书。")

        plan_text, pitfalls_ctx = self._load_plan_and_pitfalls(task_dir, repo_name)
        hard_rules = extract_hard_rules(self.config.kit_root)
        resolved_l1 = _resolve_l1_commands(self.config, repo_name, l1_cmds or [])

        if state.get("separate_tests"):
            hard_rules += "\n" + BUILD_ONLY
        prompt = compile_fix_prompt(
            repo_name=repo_name, task_slug=task_dir.name, plan_text=plan_text, pitfalls_context=pitfalls_ctx,
            hard_rules=hard_rules, failure_source=failure_source, failure_details=failure_details,
            attempt_index=1, l1_commands=resolved_l1,
        )
        return self._run_worker(
            stage="fix", task_dir=task_dir, exec_dir=exec_dir, state=state, prompt=prompt,
            commands=resolved_l1, max_retries=max_retries, model=model, effort=effort, dry_run=dry_run,
            open_pane=open_pane, pane_backend=pane_backend, stream_stderr=stream_stderr,
        )

    def run_scan(
        self, *, repo_dir: Path, model: str = "", dry_run: bool = False,
        open_pane: bool = False,
        pane_backend: str = "auto",
        stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        """Low-cost DeepSeek read-only repository onboarding scan."""
        repo_root = repo_dir.resolve()
        repo_name = repo_root.name
        proj_vault_dir = self.config.resolve_project_vault_dir(repo_name)
        draft_path = proj_vault_dir / "onboard-draft.md"

        snapshot = collect_repo_snapshot(repo_root)
        sys_p, user_p = compile_scan_prompts(repo_name, snapshot)
        res = self._draft(
            task_dir=proj_vault_dir, stage="scan", open_pane=open_pane,
            pane_backend=pane_backend, stream_stderr=stream_stderr,
            system_prompt=sys_p,
            user_prompt=user_p,
            model=model or self.config.deepseek_fast_model,
            dry_run=dry_run,
        )
        if dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "status": "dry_run",
                "target_path": str(draft_path),
                "prompt_chars": len(sys_p) + len(user_p),
                "prompt_preview": user_p[:500],
                "tokens": res.tokens.to_dict(),
                "cost": res.cost.to_dict(),
                "next_step": "干跑预览完成，未写入状态与账本。",
            }
        if not res.ok and res.exit_code == 2:
            return {"ok": False, "status": "config_error", "error": res.error}

        self._record_usage(
            repo_name=repo_name,
            task_slug="repo-onboard",
            stage="onboard-scan",
            result=res,
            artifact_path=draft_path,
        )
        if not res.ok:
            return {"ok": False, "error": res.error}
        proj_vault_dir.mkdir(parents=True, exist_ok=True)
        write_utf8_no_bom(draft_path, res.output_text + "\n")
        return {
            "ok": True,
            "draft_path": str(draft_path),
            "tokens": res.tokens.to_dict(),
            "cost": res.cost.to_dict(),
        }

    def run_pr_draft(
        self,
        *,
        task_dir: Path,
        repo_dir: Path,
        model: str = "",
        dry_run: bool = False,
        open_pane: bool = False,
        pane_backend: str = "auto",
        stream_stderr: bool = True,
    ) -> Dict[str, Any]:
        """Generate PR description + 3-5 line stakeholder sync draft via DeepSeek."""
        task_dir = task_dir.resolve()
        runs_dir = task_dir / "runs"

        repo_root = ensure_git_repo(repo_dir)
        repo_name = repo_root.name
        state = load_task_state(task_dir, repo_name, repo_root)
        inspect_dir = _execution_dir(state, repo_root)

        plan_text, _ = self._load_plan_and_pitfalls(task_dir, repo_name)
        diff_stat, _ = capture_git_diff(inspect_dir)
        qa_path = task_dir / "qa-report.md"
        if qa_path.is_file():
            qa_text = read_utf8_sig(qa_path)
        else:
            latest_qa = _latest_real_qa_report(runs_dir)
            qa_text = read_utf8_sig(latest_qa) if latest_qa else ""

        sys_p, user_p = compile_pr_draft_prompts(
            repo_name=repo_name,
            task_slug=task_dir.name,
            plan_text=plan_text,
            diff_stat=diff_stat,
            qa_report_text=qa_text,
        )
        res = self._draft(
            task_dir=task_dir, stage="pr-draft", open_pane=open_pane,
            pane_backend=pane_backend, stream_stderr=stream_stderr,
            system_prompt=sys_p,
            user_prompt=user_p,
            model=model or self.config.deepseek_fast_model,
            dry_run=dry_run,
        )
        if dry_run:
            preview_seq = int(state.get("next_seq", 1) or 1)
            return {
                "ok": True,
                "dry_run": True,
                "status": "dry_run",
                "target_path": str(runs_dir / f"{preview_seq:02d}-pr-draft.md"),
                "diff_stat": diff_stat,
                "prompt_chars": len(sys_p) + len(user_p),
                "prompt_preview": user_p[:500],
                "tokens": res.tokens.to_dict(),
                "cost": res.cost.to_dict(),
                "next_step": "干跑预览完成，未写入状态与账本。",
            }
        if not res.ok and res.exit_code == 2:
            return {"ok": False, "status": "config_error", "error": res.error}

        runs_dir.mkdir(parents=True, exist_ok=True)
        seq = _next_seq(state)
        out_path = runs_dir / f"{seq:02d}-pr-draft.md"
        self._record_usage(
            repo_name=repo_name,
            task_slug=task_dir.name,
            stage="pr-draft",
            result=res,
            artifact_path=out_path,
        )
        if not res.ok:
            return {"ok": False, "error": res.error}
        write_utf8_no_bom(out_path, res.output_text + "\n")
        state["runs"].append(
            {"seq": seq, "stage": "pr-draft", "provider": "deepseek", "status": "done", "artifact": out_path.name}
        )
        save_task_state(task_dir, state, next_step_hint="PR 与交付短稿已落盘，请在 Antigravity 核对后过拍板门 #2。")
        return {
            "ok": True,
            "draft_path": str(out_path),
            "tokens": res.tokens.to_dict(),
            "cost": res.cost.to_dict(),
        }

    def record_antigravity_audit(
        self,
        *,
        repo_name: str,
        task_slug: str,
        stage: str,
        model: str,
        artifact: str = "",
        note: str = "",
    ) -> Dict[str, Any]:
        """Record an honest Antigravity audit entry + live `agy usage` quota snapshot."""
        quota, quota_error = self._probe_agy_usage()
        entry = {
            "repo": repo_name,
            "task_slug": task_slug,
            "stage": stage,
            "provider": "antigravity",
            "model": model,
            "billing_mode": "subscription_gemini_pro",
            "tokens": {"input_total": 0, "input_cache_hit": 0, "input_cache_miss": 0, "output": 0},
            "cost": {
                "status": "unavailable",
                "method": "interactive_quota_snapshot",
                "note": "Antigravity 交互式主对话不暴露逐轮精确 Token，以配额快照与业务产物留证",
            },
            "quota_snapshot": quota,
            "ok": True,
            "artifact": artifact,
            "note": note,
        }
        target = append_ledger_entry(self.config.billing_dir, entry)
        out: Dict[str, Any] = {"ok": True, "ledger_path": str(target), "quota_snapshot": quota}
        if quota is None and quota_error:
            out["quota_error"] = quota_error
        return out
