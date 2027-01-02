"""CLI router for `scripts/dispatch.py`."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from . import __version__
from .adapters import AntigravityProbe, CodexAdapter, DeepSeekAdapter, resolve_binary
from .billing import export_monthly_report
from .config import DEEPSEEK_REASONING_EFFORTS, HarnessConfig, emit_text, load_config
from .live import watch_task_stream
from .pane import VALID_BACKENDS
from .runner import HarnessRunner, get_task_status, load_task_state, save_task_state
from .worktree import ensure_git_repo, remove_worktree


def _cmd_doctor(config: HarnessConfig, *, check_api: bool = False) -> int:
    codex_path = resolve_binary(config.codex_binary)
    agy_path = resolve_binary(config.agy_binary)
    ds_adapter = DeepSeekAdapter(config)
    if check_api:
        codex_health, codex_err = CodexAdapter(config).probe_health()
        ds_bal, ds_err = ds_adapter.query_balance_detailed()
        agy_snap, agy_err = AntigravityProbe(config).probe_usage()
    else:
        codex_health, codex_err = None, ""
        ds_bal, ds_err = None, ""
        agy_snap, agy_err = None, ""

    codex_info = {
        "binary": config.codex_binary,
        "resolved": codex_path or "NOT_FOUND",
        "default_model": config.codex_model or "(cli-default)",
        "default_effort": config.codex_effort or "(cli-default)",
        "health_check": codex_health if check_api else "(pass --check-api to probe codex --version & login status)",
    }
    if check_api and codex_health is None:
        codex_info["health_error"] = codex_err

    deepseek_info = {
        "base_url": config.deepseek_base_url,
        "qa_model": config.deepseek_qa_model,
        "fast_model": config.deepseek_fast_model,
        "api_key_env": config.deepseek_api_key_env,
        "api_key_present": bool(config.deepseek_api_key),
        "balance_check": ds_bal if check_api else "(pass --check-api to probe live balance)",
    }
    if check_api and ds_bal is None:
        deepseek_info["balance_error"] = ds_err

    agy_info = {
        "binary": config.agy_binary,
        "resolved": agy_path or "NOT_FOUND",
        "timeout_sec": config.agy_timeout_sec,
        "quota_snapshot": agy_snap if check_api else "(pass --check-api to probe agy usage)",
    }
    if check_api and agy_snap is None:
        agy_info["quota_error"] = agy_err

    report = {
        "version": __version__,
        "python": sys.version.split()[0],
        "config_path": str(config.config_path) if config.config_path else "(defaults/env only)",
        "vault_root": str(config.vault_root),
        "vault_root_exists": config.vault_root.is_dir(),
        "billing_dir": str(config.billing_dir),
        "proxy_configured": bool(config.proxy),
        "max_build_retries": config.max_build_retries,
        "codex": codex_info,
        "deepseek": deepseek_info,
        "antigravity": agy_info,
    }
    emit_text(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dispatch.py",
        description="Multi-model harness dispatcher (Antigravity control plane + isolated Codex/DeepSeek workers)",
    )
    parser.add_argument("--config", default=None, help="Optional path to local-config.json")
    sub = parser.add_subparsers(dest="command", required=True)

    # doctor
    p_doc = sub.add_parser("doctor", help="Read-only environment & billing readiness check (no secrets printed)")
    p_doc.add_argument("--check-api", action="store_true", help="Also probe DeepSeek balance API and agy usage")

    def task_command(name: str, help_text: str) -> argparse.ArgumentParser:
        cmd = sub.add_parser(name, help=help_text)
        if name != "scan":
            cmd.add_argument("--task-dir", required=True, type=Path, help="Path to work-vault task directory")
        cmd.add_argument("--repo", dest="repo_dir", default=Path("."), type=Path, help="Target repository")
        cmd.add_argument("--dry-run", action="store_true", help="Preview without running or writing artifacts")
        cmd.add_argument("--quiet", dest="stream_stderr", action="store_false", help="Disable live stderr echo")
        if name != "settle":
            cmd.add_argument("--pane", dest="open_pane", action="store_true", help="Open a side window")
            cmd.add_argument("--pane-backend", choices=VALID_BACKENDS, default="auto")
        return cmd

    research = task_command("research", "Compile a read-only Codex architecture brief")
    research.add_argument("--question", "--note", default="", help="Research question or area of interest")
    build = task_command("build", "Dispatch isolated Codex Build + L1 bounded self-heal")
    build.add_argument("--worktree", dest="use_worktree", action="store_true", help="Create/reuse isolated worktree")
    build.add_argument("--branch", dest="branch_name", help="Branch name when using --worktree")
    build.add_argument("--base-branch", help="Optional base branch for new worktree")
    build.add_argument("--allow-dirty", action="store_true", help="Allow running in a dirty current worktree")
    build.add_argument("--note", dest="extra_instructions", default="", help="Extra build instructions")
    build.add_argument("--separate-tests", action="store_true", help="Reserve acceptance tests for the test role")

    test = task_command("test", "Start an independent Codex tester with PLAN.md and current diff")
    fix = task_command("fix", "Dispatch targeted Codex Fix from latest QA report or manual feedback")
    fix.add_argument("--feedback", default="", help="Manual feedback / extra fix instructions")
    steer = task_command("steer", "Resume an isolated Codex thread with a correction")
    steer.add_argument("--message", "--instruction", "--feedback", required=True, help="Correction to send")
    attach = task_command("attach", "Resume Codex in a pane or the current TTY")
    attach.add_argument("--current-tty", dest="open_pane", action="store_false", help="Use the current TTY")
    attach.set_defaults(open_pane=True)
    settle = task_command("settle", "Run L1 and capture the diff after an interactive session")

    qa = task_command("qa", "Run physically read-only DeepSeek L3 blind QA review")
    qa.add_argument("--reasoning-effort", choices=DEEPSEEK_REASONING_EFFORTS, default="",
                    help="Override DeepSeek QA reasoning effort (default: high)")
    qa.add_argument("--max-tokens", type=int, help="Override QA token budget (default: 131072, clamped 1024..393216)")
    qa.add_argument("--run-l1", action="store_true", help="Run deterministic L1 checks before DeepSeek QA")
    qa.add_argument("--l1-log", type=Path, dest="l1_log_path", help="Path to an existing external L1 log")
    qa.add_argument("--l2-log", type=Path, dest="l2_log_path", help="L2 evidence (default: task l2-evidence.md)")
    scan = task_command("scan", "Low-cost DeepSeek read-only repository onboarding scan")
    pr = task_command("pr-draft", "Generate structured PR description and sync draft via DeepSeek")

    for cmd in (research, build, test, fix, steer, qa, scan, pr):
        cmd.add_argument("--model", default="", help="Override model id")
    for cmd in (research, build, test, fix, steer):
        cmd.add_argument("--effort", default="", help="Override Codex reasoning effort (default: high)")
    for cmd in (build, test, fix, steer, settle, qa):
        cmd.add_argument("--l1-cmd", dest="l1_cmds", action="append", default=[],
                         help="Repeatable L1 check command (implies --run-l1 for QA)")
    for cmd in (build, test, fix):
        cmd.add_argument("--max-retries", type=int, help="Bounded self-heal cap (clamped 1..3)")
    for cmd in (build, test):
        cmd.add_argument("--interactive", action="store_true", help="Open native Codex TUI, then run settle on exit")
    for cmd in (steer, attach):
        cmd.add_argument("--role", choices=("build", "test", "research", "fix"), help="Default: latest thread")

    watch = sub.add_parser("watch", help="Follow live.log across Windows and macOS")
    watch.add_argument("--task-dir", required=True, type=Path)
    watch.add_argument("--until-idle", action="store_true")
    watch.add_argument("--from-start", action="store_true")
    watch.add_argument("--poll-interval", type=float, default=0.25)
    watch.add_argument("--max-seconds", type=float, default=0.0)
    status = sub.add_parser("status", help="Show state, live status, dirty files and recent output")
    status.add_argument("--task-dir", required=True, type=Path)
    status.add_argument("--repo", dest="repo_dir", type=Path)

    # record-agy
    p_agy = sub.add_parser("record-agy", help="Append honest Antigravity task audit record + quota snapshot")
    p_agy.add_argument("--repo", required=True, help="Repository name")
    p_agy.add_argument("--task-slug", required=True, help="Task slug (e.g. 2026-12-31-order-refactor)")
    p_agy.add_argument("--stage", default="plan-and-retro", help="Stage label (default: plan-and-retro)")
    p_agy.add_argument("--model", default="gemini-4-neon-high", help="Antigravity model tier used")
    p_agy.add_argument("--artifact", default="", help="Related vault artifact path")
    p_agy.add_argument("--note", default="", help="Optional summary note")

    # billing
    p_bill = sub.add_parser("billing", help="Export monthly reimbursement Markdown summary + Excel-safe CSV")
    p_bill.add_argument(
        "--month",
        default=datetime.now().strftime("%Y-%m"),
        help="Target month in YYYY-MM format (default: current month)",
    )

    # worktree-clean
    p_wt = sub.add_parser("worktree-clean", help="Safely remove isolated git worktree recorded in task state.json")
    p_wt.add_argument("--task-dir", required=True, help="Path to work-vault task directory")
    p_wt.add_argument("--repo", default=".", help="Main git repository path")
    p_wt.add_argument("--force", action="store_true", help="Pass --force to git worktree remove")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(config_path=args.config)
        if args.command == "doctor":
            return _cmd_doctor(config, check_api=args.check_api)

        if args.command == "billing":
            md_path, csv_path, summary = export_monthly_report(config.billing_dir, args.month)
            emit_text(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0

        runner = HarnessRunner(config)

        options = {k: v for k, v in vars(args).items() if k not in ("command", "config")}
        if args.command == "watch":
            return watch_task_stream(**options)

        handlers = {
            "research": runner.run_research, "build": runner.run_build, "test": runner.run_test,
            "fix": runner.run_fix, "steer": runner.run_steer, "attach": runner.run_attach,
            "settle": runner.run_settle, "qa": runner.run_qa, "scan": runner.run_scan,
            "pr-draft": runner.run_pr_draft, "status": get_task_status,
        }
        if args.command in handlers:
            result = handlers[args.command](**options)
            emit_text(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result.get("ok") else 1

        if args.command == "record-agy":
            result = runner.record_antigravity_audit(
                repo_name=args.repo,
                task_slug=args.task_slug,
                stage=args.stage,
                model=args.model,
                artifact=args.artifact,
                note=args.note,
            )
            emit_text(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        if args.command == "worktree-clean":
            task_dir = Path(args.task_dir).resolve()
            repo_root = ensure_git_repo(Path(args.repo))
            state = load_task_state(task_dir, repo_root.name, repo_root)
            wt_raw = str(state.get("worktree_path", "") or "").strip()
            if not wt_raw:
                emit_text(json.dumps({"ok": True, "message": "state.json 未记录 worktree，无需清理"}, ensure_ascii=False))
                return 0
            remove_worktree(repo_root, Path(wt_raw), force=args.force)
            state["worktree_path"] = ""
            save_task_state(task_dir, state, next_step_hint="隔离 worktree 已安全清理。")
            emit_text(json.dumps({"ok": True, "removed": wt_raw}, ensure_ascii=False))
            return 0

        return 2
    except Exception as exc:
        emit_text(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), err=True)
        return 1
