"""Comprehensive offline unit & real-git integration tests for harness_dispatch."""

from __future__ import annotations

import base64
import contextlib
import csv
import http.client
import http.server
import io
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from harness_dispatch import pane  # noqa: E402
from harness_dispatch.adapters import (  # noqa: E402
    AntigravityProbe,
    CodexAdapter,
    CostMetrics,
    DeepSeekAdapter,
    ProviderResult,
    TokenMetrics,
    parse_codex_jsonl_events,
)
from harness_dispatch.billing import append_ledger_entry, export_monthly_report, load_ledger_entries  # noqa: E402
from harness_dispatch.cli import main as cli_main  # noqa: E402
from harness_dispatch.config import HarnessConfig, load_config, write_utf8_no_bom  # noqa: E402
from harness_dispatch.context_compiler import extract_pitfall_context  # noqa: E402
from harness_dispatch.runner import HarnessRunner, parse_qa_verdict, save_task_state  # noqa: E402
from harness_dispatch.worktree import (  # noqa: E402
    capture_git_diff,
    copy_untracked_files,
    prepare_worktree,
    remove_worktree,
)


def _init_temp_git_repo(repo_dir: Path) -> None:
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=str(repo_dir), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    subprocess.run(["git", "config", "user.name", "Test Bot"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo_dir), check=True)
    write_utf8_no_bom(repo_dir / "app.py", "def add(a, b):\n    return a + b\n")
    write_utf8_no_bom(repo_dir / ".gitignore", ".env\n")
    subprocess.run(["git", "add", "."], cwd=str(repo_dir), check=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=str(repo_dir),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


class ConfigAndCompilerTests(unittest.TestCase):
    def test_bom_config_and_retry_clamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg_file = tmp_path / "local-config.json"
            payload = {
                "vaultRoot": str(tmp_path / "work-vault"),
                "maxBuildRetries": 99,
                "deepseek": {"qaModel": "deepseek-reasoner"},
                "projects": {"demo-app": {"l1Commands": ["pytest -q"]}},
            }
            # Simulate PowerShell 5.1 UTF-8 with BOM file
            cfg_file.write_text(json.dumps(payload), encoding="utf-8-sig")

            cfg = load_config(config_path=str(cfg_file), kit_root=SCRIPTS_DIR.parent)
            self.assertEqual(cfg.vault_root, tmp_path / "work-vault")
            self.assertEqual(cfg.billing_dir, tmp_path / "work-vault" / "04-billing")
            self.assertEqual(cfg.max_build_retries, 3)  # hard clamped <= 3
            self.assertEqual(cfg.project_config("DEMO-APP")["l1Commands"], ["pytest -q"])

    def test_context_compiler_extracts_matched_and_referenced_pitfalls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pitfalls = Path(tmp) / "pitfalls.md"
            write_utf8_no_bom(
                pitfalls,
                """# 防坑档案

## 开发前防坑速查
| 你要改 | 症状/现象 | 根因一句话 | 解法/卡片锚点 |
| --- | --- | --- | --- |
| OrderService.java | 金额精度丢失 | 用了 double | 改 BigDecimal，见 #1 |
| legacy_auth.ts | 过期 | 旧坑 | 见 #2 |

## 详细防坑卡片

### #1 (2026-12-01) 订单金额禁止使用浮点
- **触发器**：修改 OrderService.java 金额计算
- **症状**：分位四舍五入偏差
- **根因**：float 精度问题
- **修复**：统一使用 BigDecimal
- **状态与剪枝标记**：`active`

### #2 (2026-11-01) 已归档老坑
- **触发器**：legacy_auth.ts
- **状态与剪枝标记**：`archived`
""",
            )
            ctx = extract_pitfall_context(pitfalls, "本次改造 OrderService.java 折扣逻辑，需避开 #1。")
            self.assertIn("订单金额禁止使用浮点", ctx)
            self.assertIn("统一使用 BigDecimal", ctx)
            self.assertNotIn("已归档老坑", ctx)


class CodexAdapterTests(unittest.TestCase):
    def test_parse_multi_turn_codex_jsonl_sums_tokens(self) -> None:
        sample = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t-1"}),
                json.dumps(
                    {
                        "type": "turn.completed",
                        "usage": {"input_tokens": 10000, "cached_input_tokens": 8000, "output_tokens": 250},
                    }
                ),
                json.dumps(
                    {
                        "type": "turn.completed",
                        "usage": {"input_tokens": 12000, "cached_input_tokens": 11000, "output_tokens": 150},
                    }
                ),
                json.dumps(
                    {
                        "type": "item.completed",
                        "item": {"type": "agent_message", "text": "已完成代码修改并跑过单测。"},
                    }
                ),
            ]
        )
        tokens, msg, errors = parse_codex_jsonl_events(sample)
        self.assertEqual(tokens.input_total, 22000)
        self.assertEqual(tokens.input_cache_hit, 19000)
        self.assertEqual(tokens.input_cache_miss, 3000)
        self.assertEqual(tokens.output, 400)
        self.assertEqual(msg, "已完成代码修改并跑过单测。")
        self.assertEqual(errors, [])

    def test_codex_dry_run_builds_stdin_command_without_executing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            cfg = HarnessConfig(
                kit_root=SCRIPTS_DIR.parent,
                config_path=None,
                vault_root=p / "vault",
                vault_projects_dirs=[p / "vault" / "01-projects"],
                billing_dir=p / "vault" / "04-billing",
                codex_binary="codex",
            )
            res = CodexAdapter(cfg).run(
                prompt_text="hello",
                repo_dir=p,
                events_log_path=p / "ev.jsonl",
                last_message_path=p / "last.md",
                dry_run=True,
            )
            self.assertTrue(res.ok)
            self.assertEqual(res.command_preview[-1], "-")
            self.assertIn("--json", res.command_preview)
            self.assertIn("--model", res.command_preview)
            self.assertIn("gpt-6.3-astra", res.command_preview)
            self.assertIn("--effort", res.command_preview)
            self.assertIn("xhigh", res.command_preview)
            self.assertIn("--sandbox", res.command_preview)
            self.assertIn("workspace-write", res.command_preview)
            self.assertIn('approval_policy="never"', res.command_preview)


class DeepSeekAdapterMockServerTests(unittest.TestCase):
    def test_balance_delta_verified_and_cache_tokens(self) -> None:
        state = {"balance_calls": 0}

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/user/balance":
                    state["balance_calls"] += 1
                    bal = "100.0000" if state["balance_calls"] == 1 else "99.9550"
                    body = {
                        "is_available": True,
                        "balance_infos": [
                            {
                                "currency": "CNY",
                                "total_balance": bal,
                                "granted_balance": "0.00",
                                "topped_up_balance": bal,
                            }
                        ],
                    }
                    raw = json.dumps(body).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self) -> None:
                if self.path == "/chat/completions":
                    length = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(length)
                    body = {
                        "choices": [{"message": {"content": "VERDICT: PASS\n\n一切达标。"}}],
                        "usage": {
                            "prompt_tokens": 15000,
                            "prompt_cache_hit_tokens": 10000,
                            "prompt_cache_miss_tokens": 5000,
                            "completion_tokens": 800,
                            "completion_tokens_details": {"reasoning_tokens": 500},
                        },
                    }
                    raw = json.dumps(body).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()

        class FastHTTPServer(http.server.HTTPServer):
            def server_bind(self) -> None:
                http.server.socketserver.TCPServer.server_bind(self)
                host, port_num = self.server_address[:2]
                self.server_name = str(host)
                self.server_port = int(port_num)

        server = FastHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                cfg = HarnessConfig(
                    kit_root=SCRIPTS_DIR.parent,
                    config_path=None,
                    vault_root=p,
                    vault_projects_dirs=[p / "01-projects"],
                    billing_dir=p / "04-billing",
                    deepseek_base_url=f"http://127.0.0.1:{port}",
                    deepseek_api_key="sk-test-fake",
                )
                res = DeepSeekAdapter(cfg).chat_completion(
                    system_prompt="sys",
                    user_prompt="usr",
                    model="deepseek-reasoner",
                )
                self.assertTrue(res.ok)
                self.assertEqual(res.tokens.input_total, 15000)
                self.assertEqual(res.tokens.input_cache_hit, 10000)
                self.assertEqual(res.tokens.input_cache_miss, 5000)
                self.assertEqual(res.tokens.output, 800)
                self.assertEqual(res.tokens.reasoning_output, 500)
                self.assertEqual(res.cost.status, "known")
                self.assertEqual(res.cost.method, "balance_delta_verified")
                self.assertAlmostEqual(res.cost.amount or 0.0, 0.045, places=5)
                self.assertEqual(parse_qa_verdict(res.output_text), "PASS")
        finally:
            server.shutdown()
            server.server_close()


class WorktreeAndRunnerTests(unittest.TestCase):
    def test_worktree_prepare_copy_files_rejects_traversal_and_cleans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "sample-repo"
            _init_temp_git_repo(repo)
            write_utf8_no_bom(repo / ".env", "API_MODE=local\n")
            write_utf8_no_bom(root / "secret.txt", "DO_NOT_COPY")

            wt_path, branch, copied = prepare_worktree(
                repo_dir=repo,
                task_slug="2026-12-31-feat-a",
                copy_files=[".env", "../secret.txt", "/etc/hosts", "missing.env"],
                worktree_root=root / ".wt",
            )
            self.assertEqual(branch, "feat/2026-12-31-feat-a")
            self.assertEqual(copied, [".env"])
            self.assertEqual((wt_path / ".env").read_text(encoding="utf-8"), "API_MODE=local\n")
            self.assertFalse((wt_path / "secret.txt").exists())

            # Edit inside worktree; verify main repo remains completely untouched
            write_utf8_no_bom(wt_path / "new_mod.py", "X = 42\n")
            diff_stat, full_diff = capture_git_diff(wt_path)
            self.assertIn("new_mod.py", diff_stat)
            self.assertIn("+X = 42", full_diff)
            self.assertFalse((repo / "new_mod.py").exists())

            remove_worktree(repo, wt_path, force=True)
            self.assertFalse(wt_path.exists())

    def test_bounded_self_heal_and_billing_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "order-svc"
            _init_temp_git_repo(repo)
            vault = root / "work-vault"
            task_dir = vault / "01-projects" / "order-svc" / "tasks" / "2026-12-31-price"
            task_dir.mkdir(parents=True, exist_ok=True)
            write_utf8_no_bom(task_dir / "PLAN.md", "# PLAN\n实现折扣计算，通过单测。")

            cfg = HarnessConfig(
                kit_root=SCRIPTS_DIR.parent,
                config_path=None,
                vault_root=vault,
                vault_projects_dirs=[vault / "01-projects"],
                billing_dir=vault / "04-billing",
                max_build_retries=2,
            )

            class FakeCodex(CodexAdapter):
                def __init__(self, c: HarnessConfig) -> None:
                    super().__init__(c)
                    self.calls = 0

                def run(self, **kwargs: Any) -> ProviderResult:
                    self.calls += 1
                    write_utf8_no_bom(kwargs["events_log_path"], "{}\n")
                    write_utf8_no_bom(Path(kwargs["repo_dir"]) / "app.py", f"def add(a, b):\n    return a + b  # v{self.calls}\n")
                    return ProviderResult(
                        ok=True,
                        provider="codex",
                        model="gpt-5-codex",
                        billing_mode="subscription_usd_100",
                        output_text=f"Build attempt {self.calls} done.",
                        tokens=TokenMetrics(input_total=5000, input_cache_hit=3000, input_cache_miss=2000, output=300),
                        cost=CostMetrics(status="subscription_allocated", currency="USD"),
                    )

            class FakeDeepSeek(DeepSeekAdapter):
                def chat_completion(self, **kwargs: Any) -> ProviderResult:
                    return ProviderResult(
                        ok=True,
                        provider="deepseek",
                        model="deepseek-reasoner",
                        billing_mode="api_payg",
                        output_text="VERDICT: FAIL\n\n### P0 缺陷\n1. `app.py` 缺少负数参数校验。",
                        tokens=TokenMetrics(input_total=6000, input_cache_hit=4000, input_cache_miss=2000, output=450),
                        cost=CostMetrics(
                            status="known",
                            currency="CNY",
                            amount=0.0215,
                            method="balance_delta_verified",
                            balance_before=50.0,
                            balance_after=49.9785,
                        ),
                    )

            class FakeAgy(AntigravityProbe):
                def snapshot_usage(self) -> Dict[str, Any]:
                    return {"gemini_weekly_remaining_pct": 80, "gemini_5h_remaining_pct": 95}

            l1_calls = {"n": 0}

            def flaky_l1(cwd: Path, cmds: List[str], log_path: Path) -> Tuple[bool, str]:
                l1_calls["n"] += 1
                if l1_calls["n"] == 1:
                    msg = "FAIL: AssertionError in test_price\n"
                    write_utf8_no_bom(log_path, msg)
                    return False, msg
                msg = "PASS: all 12 tests passed\n"
                write_utf8_no_bom(log_path, msg)
                return True, msg

            fake_codex = FakeCodex(cfg)
            runner = HarnessRunner(
                cfg,
                codex_adapter=fake_codex,
                deepseek_adapter=FakeDeepSeek(cfg),
                agy_probe=FakeAgy(cfg),
                l1_runner=flaky_l1,
            )

            # Build: attempt 1 L1 fails -> auto retry attempt 2 L1 passes
            build_res = runner.run_build(task_dir=task_dir, repo_dir=repo, l1_cmds=["pytest"])
            self.assertTrue(build_res["ok"])
            self.assertEqual(build_res["attempts"], 2)
            self.assertEqual(build_res["status"], "ready_for_qa")
            self.assertEqual(fake_codex.calls, 2)

            # QA: DeepSeek returns VERDICT: FAIL -> pauses cleanly
            qa_res = runner.run_qa(task_dir=task_dir, repo_dir=repo)
            self.assertTrue(qa_res["ok"])
            self.assertEqual(qa_res["verdict"], "FAIL")
            self.assertEqual(qa_res["status"], "qa_failed")

            # Record Antigravity audit + export monthly report
            runner.record_antigravity_audit(
                repo_name="order-svc",
                task_slug="2026-12-31-price",
                stage="plan-and-retro",
                model="gemini-4-neon-high",
            )
            entries = load_ledger_entries(cfg.billing_dir)
            self.assertEqual(len(entries), 4)  # 2 codex + 1 deepseek + 1 antigravity

            month = entries[0]["timestamp"][:7]
            md_path, csv_path, summary = export_monthly_report(cfg.billing_dir, month)
            self.assertEqual(summary["records"], 4)
            self.assertAlmostEqual(summary["deepseek_known_cny"], 0.0215, places=5)
            self.assertEqual(summary["codex_total_tokens"], 10600)

            # Verify CSV starts with UTF-8 BOM for Windows Excel
            raw_bytes = csv_path.read_bytes()
            self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))
            rows = list(csv.reader(io.StringIO(raw_bytes.decode("utf-8-sig"))))
            self.assertEqual(len(rows), 5)  # header + 4 records
            self.assertIn("order-svc", md_path.read_text(encoding="utf-8"))

    def test_bounded_self_heal_stops_at_cap_on_persistent_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "fail-svc"
            _init_temp_git_repo(repo)
            vault = root / "work-vault"
            task_dir = vault / "01-projects" / "fail-svc" / "tasks" / "2026-12-31-bug"
            task_dir.mkdir(parents=True, exist_ok=True)
            write_utf8_no_bom(task_dir / "PLAN.md", "# PLAN\n修 bug。")

            cfg = HarnessConfig(
                kit_root=SCRIPTS_DIR.parent,
                config_path=None,
                vault_root=vault,
                vault_projects_dirs=[vault / "01-projects"],
                billing_dir=vault / "04-billing",
                max_build_retries=2,
            )

            class FakeCodex(CodexAdapter):
                def __init__(self, c: HarnessConfig) -> None:
                    super().__init__(c)
                    self.calls = 0

                def run(self, **kwargs: Any) -> ProviderResult:
                    self.calls += 1
                    write_utf8_no_bom(kwargs["events_log_path"], "{}\n")
                    return ProviderResult(
                        ok=True,
                        provider="codex",
                        model="gpt-5-codex",
                        billing_mode="subscription_usd_100",
                        output_text="tried",
                    )

            def always_fail_l1(cwd: Path, cmds: List[str], log_path: Path) -> Tuple[bool, str]:
                write_utf8_no_bom(log_path, "SyntaxError\n")
                return False, "SyntaxError\n"

            class NoopAgy(AntigravityProbe):
                def snapshot_usage(self) -> None:
                    return None

            fake_codex = FakeCodex(cfg)
            runner = HarnessRunner(
                cfg,
                codex_adapter=fake_codex,
                agy_probe=NoopAgy(cfg),
                l1_runner=always_fail_l1,
            )
            res = runner.run_build(task_dir=task_dir, repo_dir=repo, l1_cmds=["pytest"])
            self.assertFalse(res["ok"])
            self.assertEqual(res["status"], "paused_build_failed")
            self.assertEqual(fake_codex.calls, 2)  # strictly stopped at cap


def _snapshot_tree(root: Path) -> Dict[str, Optional[bytes]]:
    """Capture directory structure and exact file bytes for zero-side-effect assertions."""
    snap: Dict[str, Optional[bytes]] = {}
    if not root.exists():
        return snap
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root)).replace("\\", "/")
        snap[rel] = None if p.is_dir() else p.read_bytes()
    return snap


def _run_cli(argv: List[str], env_overrides: Optional[Dict[str, Optional[str]]] = None) -> Tuple[int, str, str]:
    base_env: Dict[str, str] = {}
    for k in (
        "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL",
        "DEV_HARNESS_CONFIG",
        "DEV_HARNESS_VAULT_ROOT",
        "DEV_HARNESS_VAULT_PROJECTS",
        "DEV_HARNESS_BILLING_DIR",
        "DEV_HARNESS_AGY_TIMEOUT_SEC",
        "DEV_HARNESS_CODEX_BIN",
        "DEV_HARNESS_CODEX_MODEL",
    ):
        base_env[k] = ""
    if env_overrides:
        for k, v in env_overrides.items():
            base_env[k] = "" if v is None else v

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with mock.patch.dict(os.environ, base_env, clear=False):
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            rc = cli_main(argv)
    return rc, stdout_buf.getvalue(), stderr_buf.getvalue()


class AntigravityAndDoctorTests(unittest.TestCase):
    def test_agy_timeout_sec_resolution_and_clamping(self) -> None:
        cases = [
            ("default_45", {}, None, 45),
            ("bool_true_fallback", {"antigravity": {"timeoutSec": True}}, None, 45),
            ("bool_false_fallback", {"antigravity": {"timeoutSec": False}}, None, 45),
            ("clamp_min_5", {"antigravity": {"timeoutSec": 2}}, None, 5),
            ("valid_json", {"antigravity": {"timeoutSec": 60}}, None, 60),
            ("invalid_str_json", {"antigravity": {"timeoutSec": "abc"}}, None, 45),
            ("env_overrides_and_clamps", {"antigravity": {"timeoutSec": 60}}, "3", 5),
            ("env_overrides_valid", {"antigravity": {"timeoutSec": 60}}, "90", 90),
            ("env_invalid_fallback", {"antigravity": {"timeoutSec": 60}}, "bad", 45),
        ]
        for label, cfg_extra, env_val, expected in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                cfg_file = tmp_path / "local-config.json"
                payload: Dict[str, Any] = {"vaultRoot": str(tmp_path / "vault"), **cfg_extra}
                write_utf8_no_bom(cfg_file, json.dumps(payload))
                env_patch = {"DEV_HARNESS_AGY_TIMEOUT_SEC": env_val or ""}
                with mock.patch.dict(os.environ, env_patch, clear=False):
                    cfg = load_config(config_path=str(cfg_file), kit_root=SCRIPTS_DIR.parent)
                self.assertEqual(cfg.agy_timeout_sec, expected)

    def test_probe_usage_timeout_and_cr_ansi_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            cfg = HarnessConfig(
                kit_root=SCRIPTS_DIR.parent,
                config_path=None,
                vault_root=p / "vault",
                vault_projects_dirs=[p / "vault" / "01-projects"],
                billing_dir=p / "vault" / "04-billing",
                agy_binary="agy",
                agy_timeout_sec=37,
            )
            probe = AntigravityProbe(cfg)

            with mock.patch("harness_dispatch.adapters.resolve_binary", return_value="/usr/local/bin/agy"):
                with mock.patch(
                    "harness_dispatch.adapters.subprocess.run",
                    side_effect=subprocess.TimeoutExpired(cmd=["agy", "usage"], timeout=37),
                ) as run_mock:
                    snap, err = probe.probe_usage()
                    self.assertIsNone(snap)
                    self.assertIn("37s", err)
                    self.assertIsNone(probe.snapshot_usage())
                    self.assertEqual(run_mock.call_args.kwargs.get("timeout"), 37)

                cr_ansi_output = (
                    "\x1b[?25l\x1b[2K\x1b[32mGemini Models\x1b[0m\tWeekly Limit Remaining\t82%\r"
                    "\x1b[2K\x1b[36mGemini Models\x1b[0m\tFive Hour Limit Remaining\t95%\r"
                    "\x1b[2K\x1b[33mClaude and GPT models\x1b[0m\tWeekly Limit Remaining\t64%\x1b[?25h"
                ).encode("utf-8")
                fake_proc = subprocess.CompletedProcess(
                    args=["agy", "usage"], returncode=0, stdout=cr_ansi_output, stderr=b""
                )
                with mock.patch("harness_dispatch.adapters.subprocess.run", return_value=fake_proc):
                    snap, err = probe.probe_usage()
                    self.assertEqual(err, "")
                    self.assertEqual(
                        snap,
                        {
                            "gemini_weekly_remaining_pct": 82,
                            "gemini_5h_remaining_pct": 95,
                            "third_party_weekly_remaining_pct": 64,
                        },
                    )

    def test_doctor_check_api_diagnostics_and_no_secret_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg_file = tmp_path / "local-config.json"
            write_utf8_no_bom(
                cfg_file,
                json.dumps(
                    {
                        "vaultRoot": str(tmp_path / "vault"),
                        "antigravity": {"timeoutSec": 12},
                    }
                ),
            )
            with mock.patch("harness_dispatch.adapters.resolve_binary", return_value="/usr/local/bin/agy"):
                with mock.patch(
                    "harness_dispatch.adapters.subprocess.run",
                    side_effect=subprocess.TimeoutExpired(cmd=["agy", "usage"], timeout=12),
                ):
                    rc, out, err = _run_cli(["--config", str(cfg_file), "doctor", "--check-api"])
            self.assertEqual(rc, 0)
            self.assertEqual(err, "")
            report = json.loads(out)
            self.assertFalse(report["deepseek"]["api_key_present"])
            self.assertIsNone(report["deepseek"]["balance_check"])
            self.assertTrue(report["deepseek"]["balance_error"])
            self.assertIsNone(report["antigravity"]["quota_snapshot"])
            self.assertIn("12s", report["antigravity"]["quota_error"])

            # Even if an API key is configured and the request fails, secret must never leak
            secret_key = "sk-never-leak-secret-token-998877"
            write_utf8_no_bom(
                cfg_file,
                json.dumps(
                    {
                        "vaultRoot": str(tmp_path / "vault"),
                        "deepseek": {"baseUrl": "http://127.0.0.1:1", "apiKey": secret_key},
                    }
                ),
            )
            with mock.patch("harness_dispatch.adapters.resolve_binary", return_value=None):
                rc2, out2, err2 = _run_cli(["--config", str(cfg_file), "doctor", "--check-api"])
            self.assertEqual(rc2, 0)
            self.assertNotIn(secret_key, out2)
            self.assertNotIn(secret_key, err2)
            report2 = json.loads(out2)
            self.assertTrue(report2["deepseek"]["api_key_present"])
            self.assertIsNone(report2["deepseek"]["balance_check"])
            self.assertTrue(report2["deepseek"]["balance_error"])


class DryRunAndConfigIsolationTests(unittest.TestCase):
    def _prepare_repo_and_vault(self, root: Path, *, prepopulate: bool) -> Tuple[Path, Path, Path, Path]:
        repo = root / "demo-svc"
        _init_temp_git_repo(repo)
        write_utf8_no_bom(repo / "app.py", "def add(a, b):\n    return a + b + 0\n")

        vault = root / "work-vault"
        proj_dir = vault / "01-projects" / "demo-svc"
        task_dir = proj_dir / "tasks" / "2026-12-31-smoke"
        task_dir.mkdir(parents=True, exist_ok=True)
        write_utf8_no_bom(task_dir / "PLAN.md", "# PLAN\n验证干跑与错误隔离。")

        cfg_file = root / "local-config.json"
        write_utf8_no_bom(
            cfg_file,
            json.dumps(
                {
                    "vaultRoot": str(vault),
                    "billingDir": str(vault / "04-billing"),
                    "projects": {"demo-svc": {"l1Commands": [f"{sys.executable} -c \"print('ok')\""]}},
                }
            ),
        )

        if prepopulate:
            write_utf8_no_bom(
                task_dir / "state.json",
                json.dumps({"schema_version": 1, "status": "planned", "next_seq": 4, "runs": []}, indent=2),
            )
            write_utf8_no_bom(task_dir / "progress.md", "# 已有进度\n- keep-me\n")
            write_utf8_no_bom(proj_dir / "onboard-draft.md", "# 已有 onboard 草稿\n")
            write_utf8_no_bom(vault / "04-billing" / "usage-ledger.jsonl", '{"existing":true}\n')

        return repo, vault, task_dir, cfg_file

    def test_all_five_dry_run_commands_zero_disk_side_effects(self) -> None:
        for prepopulate in (False, True):
            with self.subTest(prepopulate=prepopulate), tempfile.TemporaryDirectory() as tmp:
                repo, vault, task_dir, cfg_file = self._prepare_repo_and_vault(
                    Path(tmp), prepopulate=prepopulate
                )
                before = _snapshot_tree(vault)

                cmds = [
                    ("build", ["--config", str(cfg_file), "build", "--task-dir", str(task_dir), "--repo", str(repo), "--dry-run"]),
                    ("fix", ["--config", str(cfg_file), "fix", "--task-dir", str(task_dir), "--repo", str(repo), "--feedback", "smoke", "--dry-run"]),
                    ("qa", ["--config", str(cfg_file), "qa", "--task-dir", str(task_dir), "--repo", str(repo), "--run-l1", "--dry-run"]),
                    ("scan", ["--config", str(cfg_file), "scan", "--repo", str(repo), "--dry-run"]),
                    ("pr-draft", ["--config", str(cfg_file), "pr-draft", "--task-dir", str(task_dir), "--repo", str(repo), "--dry-run"]),
                ]
                for name, argv in cmds:
                    with self.subTest(cmd=name):
                        rc, out, err = _run_cli(argv)
                        self.assertEqual(rc, 0, msg=f"{name} stderr={err}")
                        payload = json.loads(out)
                        self.assertTrue(payload["ok"])
                        self.assertTrue(payload["dry_run"])
                        self.assertEqual(payload["status"], "dry_run")
                        self.assertEqual(_snapshot_tree(vault), before, msg=f"{name} mutated vault!")
                        self.assertFalse((task_dir / "runs").exists())

    def test_run_fix_ignores_legacy_dry_run_qa_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, vault, task_dir, cfg_file = self._prepare_repo_and_vault(Path(tmp), prepopulate=False)
            runs_dir = task_dir / "runs"
            runs_dir.mkdir(parents=True, exist_ok=True)
            write_utf8_no_bom(runs_dir / "01-qa-deepseek.md", "[DRY-RUN] 历史遗留占位 QA 报告\n")

            cfg = load_config(config_path=str(cfg_file), kit_root=SCRIPTS_DIR.parent)
            runner = HarnessRunner(cfg)

            with self.assertRaises(ValueError):
                runner.run_fix(task_dir=task_dir, repo_dir=repo, dry_run=True)

            res = runner.run_fix(task_dir=task_dir, repo_dir=repo, feedback="只采信人工真实批示", dry_run=True)
            self.assertTrue(res["ok"])
            self.assertIn("只采信人工真实批示", res["prompt_preview"])
            self.assertNotIn("历史遗留占位 QA 报告", res["prompt_preview"])

    def test_missing_deepseek_key_aborts_with_config_error_and_zero_pollution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, vault, task_dir, cfg_file = self._prepare_repo_and_vault(Path(tmp), prepopulate=False)
            before = _snapshot_tree(vault)

            for name, argv in [
                ("qa", ["--config", str(cfg_file), "qa", "--task-dir", str(task_dir), "--repo", str(repo)]),
                ("scan", ["--config", str(cfg_file), "scan", "--repo", str(repo)]),
                ("pr-draft", ["--config", str(cfg_file), "pr-draft", "--task-dir", str(task_dir), "--repo", str(repo)]),
            ]:
                with self.subTest(cmd=name):
                    rc, out, _ = _run_cli(argv)
                    self.assertEqual(rc, 1)
                    payload = json.loads(out)
                    self.assertFalse(payload["ok"])
                    self.assertEqual(payload["status"], "config_error")
                    self.assertTrue(payload["error"])
                    self.assertEqual(_snapshot_tree(vault), before, msg=f"{name} polluted vault!")

    def test_save_task_state_handles_non_int_seq_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            task_dir = Path(tmp) / "task"
            task_dir.mkdir(parents=True, exist_ok=True)
            state = {
                "schema_version": 1,
                "repo": "demo-svc",
                "task_slug": "2026-12-31-seq",
                "status": "planned",
                "runs": [
                    {"seq": "?", "stage": "qa", "provider": "deepseek", "status": "ok"},
                    {"seq": "x", "stage": "fix", "provider": "codex", "status": "ok"},
                    {"seq": True, "stage": "scan", "provider": "deepseek", "status": "ok"},
                    {"seq": None, "stage": "pr-draft", "provider": "deepseek", "status": "ok"},
                    {"seq": 7, "stage": "build", "provider": "codex", "status": "l1_passed"},
                ],
            }
            save_task_state(task_dir, state)
            progress = (task_dir / "progress.md").read_text(encoding="utf-8")
            self.assertIn("`#?`", progress)
            self.assertIn("`#x`", progress)
            self.assertIn("`#True`", progress)
            self.assertIn("`#07`", progress)


class NoCodexQaL1FallbackTests(unittest.TestCase):
    def _setup_sandbox(self, root: Path, *, l1_cmds: Optional[List[str]] = None, ds_base_url: str = "", ds_key: str = "") -> Tuple[Path, Path, Path, Path]:
        repo = root / "nocodex-svc"
        _init_temp_git_repo(repo)
        write_utf8_no_bom(repo / "app.py", "def add(a, b):\n    return a + b\n# edited\n")

        vault = root / "work-vault"
        task_dir = vault / "01-projects" / "nocodex-svc" / "tasks" / "2026-12-31-nocodex"
        task_dir.mkdir(parents=True, exist_ok=True)
        write_utf8_no_bom(task_dir / "PLAN.md", "# PLAN\n无 Codex 退路验收。")

        ds_cfg: Dict[str, Any] = {}
        if ds_base_url:
            ds_cfg["baseUrl"] = ds_base_url
        if ds_key:
            ds_cfg["apiKey"] = ds_key

        proj_cfg: Dict[str, Any] = {}
        if l1_cmds is not None:
            proj_cfg["l1Commands"] = l1_cmds

        cfg_file = root / "local-config.json"
        write_utf8_no_bom(
            cfg_file,
            json.dumps(
                {
                    "vaultRoot": str(vault),
                    "billingDir": str(vault / "04-billing"),
                    "deepseek": ds_cfg,
                    "projects": {"nocodex-svc": proj_cfg} if proj_cfg else {},
                }
            ),
        )
        return repo, vault, task_dir, cfg_file

    def test_qa_run_l1_empty_commands_aborts_config_error_zero_side_effects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, vault, task_dir, cfg_file = self._setup_sandbox(Path(tmp), l1_cmds=[])
            before = _snapshot_tree(vault)
            rc, out, _ = _run_cli(
                ["--config", str(cfg_file), "qa", "--task-dir", str(task_dir), "--repo", str(repo), "--run-l1"]
            )
            self.assertEqual(rc, 1)
            payload = json.loads(out)
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["status"], "config_error")
            self.assertEqual(_snapshot_tree(vault), before)

    def test_qa_run_l1_failure_pauses_and_skips_deepseek(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fail_cmd = f'{sys.executable} -c "import sys; print(\'L1_FAIL_MARKER\'); sys.exit(1)"'
            repo, vault, task_dir, cfg_file = self._setup_sandbox(
                Path(tmp), l1_cmds=[fail_cmd], ds_base_url="http://127.0.0.1:1", ds_key="sk-fake"
            )
            cfg = load_config(config_path=str(cfg_file), kit_root=SCRIPTS_DIR.parent)

            class SpyDeepSeek(DeepSeekAdapter):
                def __init__(self, c: HarnessConfig) -> None:
                    super().__init__(c)
                    self.called = False

                def chat_completion(self, **kwargs: Any) -> ProviderResult:
                    self.called = True
                    raise AssertionError("DeepSeek should not be called when QA L1 fails")

            spy_ds = SpyDeepSeek(cfg)
            runner = HarnessRunner(cfg, deepseek_adapter=spy_ds)
            res = runner.run_qa(task_dir=task_dir, repo_dir=repo, run_l1=True)

            self.assertFalse(res["ok"])
            self.assertEqual(res["status"], "paused_qa_l1_failed")
            self.assertFalse(res["l1_ok"])
            self.assertFalse(spy_ds.called)
            l1_log = Path(res["l1_log_path"])
            self.assertTrue(l1_log.is_file())
            self.assertIn("L1_FAIL_MARKER", l1_log.read_text(encoding="utf-8"))
            state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "paused_qa_l1_failed")
            self.assertFalse((cfg.billing_dir / "usage-ledger.jsonl").exists())

    def test_qa_l1_cmd_passes_sends_log_to_deepseek_and_exports_billing(self) -> None:
        captured: Dict[str, Any] = {"user_prompts": [], "bal_calls": 0}

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/user/balance":
                    captured["bal_calls"] += 1
                    bal = "20.0000" if captured["bal_calls"] == 1 else "19.9900"
                    raw = json.dumps(
                        {
                            "is_available": True,
                            "balance_infos": [{"currency": "CNY", "total_balance": bal}],
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self) -> None:
                if self.path == "/chat/completions":
                    length = int(self.headers.get("Content-Length", "0"))
                    req_json = json.loads(self.rfile.read(length).decode("utf-8"))
                    captured["user_prompts"].append(req_json["messages"][1]["content"])
                    raw = json.dumps(
                        {
                            "choices": [{"message": {"content": "VERDICT: PASS\n\nL1 实测证据充分。"}}],
                            "usage": {
                                "prompt_tokens": 4000,
                                "prompt_cache_hit_tokens": 2500,
                                "prompt_cache_miss_tokens": 1500,
                                "completion_tokens": 200,
                            },
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()

        class FastHTTPServer(http.server.HTTPServer):
            def server_bind(self) -> None:
                http.server.socketserver.TCPServer.server_bind(self)
                host, port_num = self.server_address[:2]
                self.server_name = str(host)
                self.server_port = int(port_num)

        server = FastHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                repo, vault, task_dir, cfg_file = self._setup_sandbox(
                    Path(tmp),
                    ds_base_url=f"http://127.0.0.1:{port}",
                    ds_key="sk-mock-valid",
                )
                pass_cmd = f'{sys.executable} -c "print(\'L1_EVIDENCE_TOKEN_987\')"'
                with mock.patch("harness_dispatch.adapters.resolve_binary", return_value=None):
                    rc, out, err = _run_cli(
                        [
                            "--config",
                            str(cfg_file),
                            "qa",
                            "--task-dir",
                            str(task_dir),
                            "--repo",
                            str(repo),
                            "--l1-cmd",
                            pass_cmd,
                        ]
                    )
                self.assertEqual(rc, 0, msg=err)
                qa_res = json.loads(out)
                self.assertTrue(qa_res["ok"])
                self.assertEqual(qa_res["verdict"], "PASS")
                self.assertEqual(qa_res["status"], "qa_passed")
                self.assertTrue(Path(qa_res["l1_log_path"]).is_file())
                self.assertEqual(len(captured["user_prompts"]), 1)
                self.assertIn("L1_EVIDENCE_TOKEN_987", captured["user_prompts"][0])

                entries = load_ledger_entries(vault / "04-billing")
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0]["stage"], "qa-l3")
                month = entries[0]["timestamp"][:7]

                rc_b, out_b, err_b = _run_cli(["--config", str(cfg_file), "billing", "--month", month])
                self.assertEqual(rc_b, 0, msg=err_b)
                summary = json.loads(out_b)
                self.assertEqual(summary["records"], 1)
                self.assertAlmostEqual(summary["deepseek_known_cny"], 0.01, places=5)
                md_report = vault / "04-billing" / "reports" / f"{month}-报销汇总.md"
                csv_report = vault / "04-billing" / "reports" / f"{month}-明细.csv"
                self.assertTrue(md_report.is_file())
                self.assertTrue(csv_report.is_file())
                self.assertTrue(csv_report.read_bytes().startswith(b"\xef\xbb\xbf"))
                self.assertIn("nocodex-svc", md_report.read_text(encoding="utf-8"))
        finally:
            server.shutdown()
            server.server_close()

    def test_qa_l1_passes_but_missing_deepseek_key_preserves_qa_l1_passed_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, vault, task_dir, cfg_file = self._setup_sandbox(Path(tmp))
            pass_cmd = f'{sys.executable} -c "print(\'L1_OK_WITHOUT_DS_KEY\')"'
            rc, out, _ = _run_cli(
                [
                    "--config",
                    str(cfg_file),
                    "qa",
                    "--task-dir",
                    str(task_dir),
                    "--repo",
                    str(repo),
                    "--l1-cmd",
                    pass_cmd,
                ]
            )
            self.assertEqual(rc, 1)
            payload = json.loads(out)
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["status"], "config_error")

            runs_dir = task_dir / "runs"
            l1_logs = list(runs_dir.glob("*-qa-l1.log"))
            self.assertEqual(len(l1_logs), 1)
            self.assertIn("L1_OK_WITHOUT_DS_KEY", l1_logs[0].read_text(encoding="utf-8"))
            self.assertEqual(list(runs_dir.glob("*-qa-deepseek.md")), [])
            self.assertFalse((vault / "04-billing" / "usage-ledger.jsonl").exists())

            state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "qa_l1_passed")
            self.assertEqual(len(state["runs"]), 1)
            self.assertEqual(state["runs"][0]["stage"], "qa-l1")
            self.assertEqual(state["runs"][0]["status"], "l1_passed")


class CodexProbeHealthTests(unittest.TestCase):
    def test_probe_health_detects_broken_codex_binary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            fake_bin = p / "broken-codex"
            write_utf8_no_bom(fake_bin, "#!/bin/sh\necho 'spawn vendor ENOENT' >&2\nexit 1\n")
            fake_bin.chmod(0o755)
            cfg = HarnessConfig(
                kit_root=SCRIPTS_DIR.parent,
                config_path=None,
                vault_root=p / "vault",
                vault_projects_dirs=[p / "vault" / "01-projects"],
                billing_dir=p / "vault" / "04-billing",
                codex_binary=str(fake_bin),
            )
            health, err = CodexAdapter(cfg).probe_health()
            self.assertIsNone(health)
            self.assertIn("退出码 1", err)
            self.assertIn("ENOENT", err)

    def test_probe_health_reports_version_and_login_status_in_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            fake_bin = p / "good-codex"
            write_utf8_no_bom(
                fake_bin,
                "#!/bin/sh\n"
                "if [ \"$1\" = \"--version\" ]; then echo 'codex-cli 0.180.0'; exit 0; fi\n"
                "if [ \"$1\" = \"login\" ] && [ \"$2\" = \"status\" ]; then echo 'Logged in using ChatGPT'; exit 0; fi\n"
                "exit 1\n",
            )
            fake_bin.chmod(0o755)
            cfg_file = p / "local-config.json"
            write_utf8_no_bom(
                cfg_file,
                json.dumps(
                    {
                        "vaultRoot": str(p / "vault"),
                        "codex": {"binary": str(fake_bin)},
                        "antigravity": {"binary": "__nonexistent_agy__"},
                    }
                ),
            )
            rc, out, err = _run_cli(["--config", str(cfg_file), "doctor", "--check-api"])
            self.assertEqual(rc, 0, msg=err)
            payload = json.loads(out)
            self.assertEqual(payload["codex"]["health_check"]["version"], "codex-cli 0.180.0")
            self.assertTrue(payload["codex"]["health_check"]["logged_in"])
            self.assertEqual(payload["codex"]["health_check"]["login_status"], "Logged in using ChatGPT")


class PaneContractTests(unittest.TestCase):
    def test_windows_terminal_preserves_argument_boundaries(self) -> None:
        cwd = Path(r"D:\研发 项目\O'Brien")
        cmd = [r"D:\程序 文件\python.exe", "watch", "--task-dir", str(cwd), "--until-idle"]
        for env, backend, prefix in [
            ({"WT_SESSION": "active"}, "wt-split", ["-w", "0", "split-pane", "-V"]),
            ({}, "wt-window", ["new-tab"]),
        ]:
            with self.subTest(backend=backend):
                spec = pane.build_pane_launch_spec(
                    command_argv=cmd, cwd=cwd, title="核对 & 观察", platform_name="win32",
                    env=env, which_fn={"wt.exe": "wt.exe", "powershell": "powershell.exe"}.get,
                )
                self.assertEqual(spec["backend"], backend)
                self.assertEqual(spec["launch_argv"], [
                    "wt.exe", *prefix, "--title", "核对 & 观察", "-d", str(cwd), "--", *cmd,
                ])

    def test_powershell_fallback_decodes_both_literal_layers(self) -> None:
        cwd = Path(r"D:\中文 路径\O'Brien")
        spec = pane.build_pane_launch_spec(
            command_argv=["python.exe", "watch", "--task-dir", str(cwd), "A & B; $name"],
            title="Test's 观察", cwd=cwd, platform_name="win32", env={}, keep_open=True,
            which_fn={"powershell.exe": "powershell.exe"}.get,
        )
        self.assertEqual(spec["backend"], "powershell")
        *prefix, payload = spec["launch_argv"]
        self.assertEqual(prefix, ["powershell.exe", "-NoProfile", "-EncodedCommand"])
        outer = base64.b64decode(payload, validate=True).decode("utf-16le")
        literal = r"'D:\中文 路径\O''Brien'"
        self.assertIn(f"-WorkingDirectory {literal}", outer)
        child = re.search(r"'-NoExit', '-EncodedCommand', '([A-Za-z0-9+/=]+)'", outer)
        self.assertIsNotNone(child, outer)
        inner = base64.b64decode(child[1], validate=True).decode("utf-16le")
        self.assertEqual(inner, (
            f"Set-Location -LiteralPath {literal}; $Host.UI.RawUI.WindowTitle = 'Test''s 观察'; "
            f"& 'python.exe' 'watch' '--task-dir' {literal} 'A & B; $name'"
        ))

    def test_mac_tmux_and_apple_script_round_trip(self) -> None:
        cwd = Path("工作 目录") / "O'Brien"
        cmd = ["python 3", "watch", "--task-dir", str(cwd), '引号 " & $name', r"a\b", ""]
        for env, tools, backend in [
            ({"TMUX": "yes"}, ["tmux", "osascript"], "tmux"),
            ({}, ["tmux"], "tmux-detached"),
            ({}, ["osascript"], "macos-terminal"),
            ({"TERM_PROGRAM": "iTerm.app"}, ["osascript"], "macos-terminal"),
        ]:
            with self.subTest(backend=backend, env=env):
                spec = pane.build_pane_launch_spec(
                    command_argv=cmd, cwd=cwd, platform_name="darwin", title="Test & pane",
                    env=env, which_fn={tool: tool for tool in tools}.get,
                )
                self.assertEqual(spec["backend"], backend)
                argv = spec["launch_argv"]
                if backend == "macos-terminal":
                    self.assertEqual(argv[:2], ["osascript", "-e"])
                    app, action = ("iTerm", "write text") if env else ("Terminal", "do script")
                    self.assertIn(f'tell application "{app}"', argv[2])
                    line = next(line for line in argv[2].splitlines() if action in line)
                    shell = json.loads(line.split(action, 1)[1].strip())
                    self.assertEqual(shlex.split(shell), ["cd", str(cwd), "&&", *cmd])
                else:
                    if backend == "tmux":
                        self.assertEqual(argv[:-1], ["tmux", "split-window", "-h", "-c", str(cwd)])
                    else:
                        self.assertEqual(argv[:4], ["tmux", "new-session", "-d", "-s"])
                        self.assertRegex(argv[4], r"^harness-[a-z0-9-]+$")
                        self.assertEqual(argv[5:-1], ["-c", str(cwd)])
                        self.assertEqual(shlex.split(spec["fallback_command"]), ["tmux", "attach", "-t", argv[4]])
                    self.assertEqual(shlex.split(argv[-1]), cmd)

    def test_launch_failure_disabled_and_preview_keep_manual_command(self) -> None:
        cmd = ["python", "watch", "--task-dir", "临时 目录"]
        with mock.patch.object(pane.sys, "platform", "darwin"), mock.patch.object(subprocess, "run") as run:
            for backend, dry in [("none", False), ("tmux", True)]:
                result = pane.launch_pane(command_argv=cmd, cwd=Path("."), preferred_backend=backend, dry_run=dry)
                self.assertFalse(result["launched"])
                self.assertEqual(shlex.split(result["fallback_command"]), cmd)
            run.assert_not_called()
            for outcome in (OSError("missing"), subprocess.TimeoutExpired("tmux", 15),
                            subprocess.CompletedProcess([], 1, stderr=b"no session")):
                with self.subTest(outcome=outcome):
                    run.side_effect = [outcome]
                    result = pane.launch_pane(command_argv=cmd, cwd=Path("."), preferred_backend="tmux")
                    self.assertFalse(result["launched"])
                    self.assertTrue(result["error"])
                    self.assertEqual(shlex.split(result["fallback_command"]), cmd)


class DispatchSandbox(unittest.TestCase):
    """Each CLI call targets a throwaway repo and an external, isolated task directory."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "sample"
        _init_temp_git_repo(self.repo)
        self.vault = self.root / "vault"
        self.project = self.vault / "01-projects" / self.repo.name
        self.task = self.project / "tasks" / "验收 v2"
        self.runs = self.task / "runs"
        self.config = self.root / "config.json"
        self.binary = self.root / ("fake.cmd" if os.name == "nt" else "fake-codex")
        self.settings = {
            "vaultRoot": str(self.vault),
            "codex": {"binary": str(self.binary), "timeoutSec": 15},
            "antigravity": {"binary": str(self.root / "absent-agy")},
            "deepseek": {"baseUrl": "http://127.0.0.1"},
        }
        self.l1 = f'''"{sys.executable}" -B -c "print('CHECK_OK')"'''
        self.configure()
        write_utf8_no_bom(self.task / "PLAN.md", "# PLAN\nDC_SAMPLE #7")
        write_utf8_no_bom(self.project / "pitfalls.md", "### #7 约束\nPITFALL_SAMPLE\n")

    def configure(self) -> None:
        write_utf8_no_bom(self.config, json.dumps(self.settings))

    def invoke(self, command: str, *args: str) -> Tuple[int, str, str]:
        argv = ["--config", str(self.config), command, "--repo", str(self.repo)]
        if command != "scan":
            argv.extend(["--task-dir", str(self.task)])
        if command != "status":
            argv.append("--quiet")
        return _run_cli([*argv, *args], {"DEV_HARNESS_CODEX_EFFORT": ""})

    def cli(self, command: str, *args: str, expected: int = 0) -> Dict[str, Any]:
        rc, out, err = self.invoke(command, *args)
        self.assertEqual(rc, expected, out + err)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertEqual(data["ok"], expected == 0)
        return data

    def state(self) -> Dict[str, Any]:
        return json.loads((self.task / "state.json").read_bytes())

    def ledger(self) -> List[Dict[str, Any]]:
        return load_ledger_entries(self.vault / "04-billing")



def _wait_for_line(path: Path, marker: str) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if path.is_file() and marker in path.read_text(encoding="utf-8"):
            return
        time.sleep(0.01)
    raise AssertionError(f"{path.name} did not contain {marker!r} while producer was active")


class CodexStreamingTests(DispatchSandbox):
    def setUp(self) -> None:
        super().setUp()
        script = self.root / "worker.py"
        write_utf8_no_bom(script, r"""
import json
import sys
import time
from pathlib import Path

root = Path(__file__).parent
args = sys.argv[1:]
prompt = sys.stdin.buffer.read().decode("utf-8") if args[0] == "exec" else ""
with (root / "calls.jsonl").open("a", encoding="utf-8") as out:
    print(json.dumps([args, prompt]), file=out)
if args[0] == "resume":
    sys.exit(0)

def emit(**event):
    print(json.dumps(event), flush=True)

emit(type="thread.started", thread_id=args[-2] if args[1] == "resume" else "fresh-id")
for gate in ("continue", "finish"):
    deadline = time.monotonic() + 10
    while (root / "pause").exists() and not (root / gate).exists():
        if time.monotonic() >= deadline:
            sys.exit(3)
        time.sleep(0.01)
    if gate == "continue":
        emit(type="item.completed", item={"type": "agent_message", "text": "阶段简报"})
emit(type="turn.completed", usage={"input_tokens": 24, "cached_input_tokens": 9, "output_tokens": 4})
""")
        if os.name == "nt":
            launcher = f'@"{sys.executable}" -B "{script}" %*\n'
        else:
            launcher = f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -B {shlex.quote(str(script))} "$@"\n'
        write_utf8_no_bom(self.binary, launcher)
        self.binary.chmod(0o755)

    def last_call(self) -> Tuple[List[str], str]:
        return json.loads((self.root / "calls.jsonl").read_bytes().splitlines()[-1])

    def test_research_persists_thread_and_events_before_exit(self) -> None:
        (self.task / "PLAN.md").unlink()
        self.settings["codex"]["extraArgs"] = ["--sandbox", "workspace-write"]
        self.configure()
        (self.root / "pause").touch()
        live = self.runs / "live.log"
        events = self.runs / "01-research-codex.jsonl"
        with ThreadPoolExecutor(max_workers=1) as pool:
            worker = pool.submit(self.invoke, "research", "--question", "定位入口")
            try:
                _wait_for_line(live, "fresh-id")
                self.assertFalse(worker.done())
                self.assertEqual(self.state()["codex_thread_id"], "fresh-id")
                self.assertEqual(self.state()["role_thread_ids"], {"research": "fresh-id"})
                self.assertEqual(json.loads(events.read_bytes()), {"type": "thread.started", "thread_id": "fresh-id"})
                (self.root / "continue").touch()
                _wait_for_line(live, "阶段简报")
                self.assertFalse(worker.done())
                self.assertEqual(json.loads(events.read_bytes().splitlines()[1])["item"]["text"], "阶段简报")
                _wait_for_line(self.runs / "live-status.json", "阶段简报")
                self.assertTrue(json.loads((self.runs / "live-status.json").read_bytes())["active"])
            finally:
                (self.root / "pause").unlink()
            rc, out, err = worker.result(timeout=20)
        self.assertEqual(rc, 0, out + err)
        argv, prompt = self.last_call()
        self.assertEqual(argv[0], "exec")
        self.assertEqual(argv[-1], "-")
        self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
        self.assertNotIn("workspace-write", argv)
        self.assertIn("定位入口", prompt)
        self.assertIn("严禁写文件", prompt)
        self.assertEqual(Path(json.loads(out)["brief_path"]).read_text(encoding="utf-8").strip(), "阶段简报")
        self.assertEqual(json.loads(events.read_bytes().splitlines()[-1])["type"], "turn.completed")
        self.assertEqual(self.ledger()[0]["tokens"], {
            "input_total": 24, "input_cache_hit": 9, "input_cache_miss": 15, "output": 4,
        })
        status = self.cli("status")
        self.assertFalse(status["live_status"]["active"])
        self.assertEqual(status["dirty_files"], [])
        self.assertEqual(err, "", err)

    def test_steer_selects_role_and_attach_runs_latest_native_resume(self) -> None:
        save_task_state(self.task, {
            "codex_thread_id": "build-id", "role_thread_ids": {"build": "build-id", "test": "test-id"},
        })
        write_utf8_no_bom(self.repo / "test_sample.py", "# TEST_DIFF\n")
        rc, out, err = self.invoke("steer", "--role", "test", "--message", "补充边界", "--l1-cmd", self.l1)
        self.assertEqual(rc, 0, out + err)
        args, prompt = self.last_call()
        self.assertEqual(args[:2], ["exec", "resume"])
        self.assertIn("--json", args)
        self.assertEqual(args[-2:], ["test-id", "-"])
        for marker in ("补充边界", "DC_SAMPLE", "严禁修改业务源码"):
            self.assertIn(marker, prompt)
        data = json.loads(out)
        self.assertIn("TEST_DIFF", Path(data["diff_path"]).read_text(encoding="utf-8"))
        self.assertIn("rc=0", Path(data["l1_log_path"]).read_text(encoding="utf-8"))
        self.assertEqual(self.ledger()[0]["stage"], "steer")
        self.assertEqual(self.state()["codex_thread_id"], "test-id")
        self.assertEqual(self.state()["role_thread_ids"]["build"], "build-id")

        def run_in_pane(*, command_argv, cwd, **options):
            subprocess.run(command_argv, cwd=cwd, check=True, timeout=10)
            return {"launched": True}

        with mock.patch("harness_dispatch.runner.launch_pane", side_effect=run_in_pane):
            attached = self.cli("attach")
        self.assertEqual(attached["status"], "awaiting_settle")
        self.assertEqual(self.last_call(), [["resume", "--include-non-interactive", "test-id"], ""])
        self.assertEqual(err, "", err)


class FastHTTPServer(http.server.HTTPServer):
    """Use connected local sockets so real HTTP requests need no listening port."""

    @contextlib.contextmanager
    def connected(self):
        requests = []

        def serve(peer, address):
            with peer:
                self.finish_request(peer, address)

        def connect(connection):
            address = (connection.host, connection.port)
            if address != self.server_address:
                raise AssertionError(f"Unexpected HTTP target {address}")
            client, peer = socket.socketpair()
            client.settimeout(connection.timeout)
            peer.settimeout(connection.timeout)
            requests.append(pool.submit(serve, peer, address))
            connection.sock = client

        with self, ThreadPoolExecutor(max_workers=2) as pool:
            with mock.patch.object(http.client.HTTPConnection, "connect", connect):
                yield
            for request in requests:
                request.result(timeout=10)


class DeepSeekStreamingTests(DispatchSandbox):
    def setUp(self) -> None:
        super().setUp()
        self.settings["deepseek"].update(apiKey="offline", timeoutSec=10)
        self.configure()
        self.posts = []
        self.balances = iter(["20.00", "19.98", "19.96", "19.95"])

    def server(self, *, stream_first=False) -> FastHTTPServer:
        case = self
        usage = {
            "prompt_tokens": 150, "prompt_cache_hit_tokens": 90, "completion_tokens": 22,
            "completion_tokens_details": {"reasoning_tokens": 7},
        }

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def send_json(self, data):
                raw = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                case.assertEqual(self.path, "/user/balance")
                self.send_json({"balance_infos": [{"currency": "CNY", "total_balance": next(case.balances)}]})

            def do_POST(self):
                case.assertEqual(self.path, "/chat/completions")
                case.posts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                if not stream_first or len(case.posts) > 1:
                    self.send_json({"choices": [{"message": {"content": "VERDICT: PASS\n旧格式"}}], "usage": usage})
                    return

                def event(data):
                    self.wfile.write(("data: " + json.dumps(data, ensure_ascii=False) + "\n\n").encode())
                    self.wfile.flush()

                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                self.wfile.write(b": heartbeat\n\ndata: malformed\n\n")
                event({"choices": [{"delta": {"reasoning_content": "审查中"}}]})
                event({"choices": [{"delta": {"content": "VERDICT: "}}]})
                event({"choices": [{"delta": {"content": "PASS\n首段证据\n"}}]})
                # Do not send the final delta or usage until the consumer has flushed.
                _wait_for_line(case.runs / "live.log", "首段证据")
                event({"choices": [{"delta": {"content": "末段"}}]})
                event({"choices": [], "usage": usage})
                self.wfile.write(b"data: [DONE]\n\n")

        return FastHTTPServer(("127.0.0.1", 80), Handler, bind_and_activate=False)

    def test_qa_sse_then_json_preserves_long_diff_l1_l2_and_usage(self) -> None:
        write_utf8_no_bom(self.repo / "app.py", "# " + "x" * 5000 + " TRACKED_END\n")
        write_utf8_no_bom(self.repo / "test_feature.py", "# " + "y" * 44000 + " TEST_END\n")
        write_utf8_no_bom(self.task / "l2-evidence.md", "AUTO_L2")
        evidence = self.root / "手工 记录.md"
        evidence.write_text("场" * 4500 + " EXPLICIT_L2", encoding="utf-8-sig")
        with self.server(stream_first=True).connected():
            first = self.cli("qa", "--l2-log", str(evidence), "--l1-cmd", self.l1)
            second = self.cli("qa")
        self.assertEqual(len(self.posts), 2)
        for post, result, expected, excluded in [
            (self.posts[0], first, "EXPLICIT_L2", "AUTO_L2"),
            (self.posts[1], second, "AUTO_L2", "EXPLICIT_L2"),
        ]:
            self.assertTrue(post["stream"])
            self.assertTrue(post["stream_options"]["include_usage"])
            self.assertEqual(post["model"], "deepseek-v4-pro")
            self.assertEqual([m["role"] for m in post["messages"]], ["system", "user"])
            packet = post["messages"][1]["content"]
            for marker in (expected, "TRACKED_END", "TEST_END", "DC_SAMPLE", "rc=0", "CHECK_OK", "PITFALL_SAMPLE"):
                self.assertIn(marker, packet)
            self.assertNotIn(excluded, packet)
            self.assertEqual(result["status"], "qa_passed")
            self.assertEqual(result["tokens"], {
                "input_total": 150, "input_cache_hit": 90, "input_cache_miss": 60,
                "output": 22, "reasoning_output": 7,
            })
        self.assertEqual(Path(first["report_path"]).read_text(encoding="utf-8"), "VERDICT: PASS\n首段证据\n末段\n")
        self.assertIn("旧格式", Path(second["report_path"]).read_text(encoding="utf-8"))
        live = (self.runs / "live.log").read_text(encoding="utf-8")
        for marker in ("审查中", "首段证据", "末段", "reasoning=7"):
            self.assertIn(marker, live)
        self.assertEqual([e["cost"]["amount"] for e in self.ledger()], [0.02, 0.01])

    def test_fast_roles_write_separate_live_logs_and_ledger(self) -> None:
        with self.server().connected():
            scan = self.cli("scan")
            draft = self.cli("pr-draft")
        self.assertEqual([post["model"] for post in self.posts], ["deepseek-flash"] * 2)
        self.assertEqual([entry["stage"] for entry in self.ledger()], ["onboard-scan", "pr-draft"])
        for result, directory, stage in [(scan, self.project, "scan"), (draft, self.task, "pr-draft")]:
            self.assertIn("旧格式", Path(result["draft_path"]).read_text(encoding="utf-8"))
            runs = directory / "runs"
            self.assertIn("VERDICT: PASS", (runs / "live.log").read_text(encoding="utf-8"))
            status = json.loads((runs / "live-status.json").read_bytes())
            self.assertEqual(status["stage"], stage)
            self.assertFalse(status["active"])

    def test_new_chinese_test_file_reaches_blind_review(self) -> None:
        subprocess.run(["git", "config", "core.quotePath", "true"], cwd=self.repo, check=True)
        write_utf8_no_bom(self.repo / "test_边界.py", "# NEW_BOUNDARY_CASE\n")
        with self.server().connected():
            self.cli("qa")
        self.assertIn("NEW_BOUNDARY_CASE", self.posts[0]["messages"][1]["content"])

    def test_qa_includes_last_small_test_after_twenty_new_modules(self) -> None:
        for index in range(20):
            write_utf8_no_bom(self.repo / f"mod_{index:02}.py", f"VALUE = {index}\n")
        write_utf8_no_bom(self.repo / "test_last.py", "import mod_19\nassert mod_19.VALUE == 19\n")
        with self.server().connected():
            self.cli("qa")
        packet = self.posts[0]["messages"][1]["content"]
        self.assertIn("+VALUE = 19", packet)
        self.assertIn("+assert mod_19.VALUE == 19", packet)

    def test_qa_new_file_preview_limit_is_inclusive_and_marks_overflow(self) -> None:
        module = self.repo / "boundary.py"
        body = "#" + "x" * 44995 + "EDGE"
        with self.server().connected():
            for suffix in ("", "!"):
                write_utf8_no_bom(module, body + suffix)
                self.cli("qa")
        exact, overflow = (post["messages"][1]["content"] for post in self.posts)
        self.assertIn("EDGE", exact)
        self.assertNotIn("TRUNCATED", exact)
        self.assertIn("EDGE", overflow)
        self.assertNotIn("EDGE!", overflow)
        self.assertIn("TRUNCATED: showed 45000/45001 chars of boundary.py", overflow)


class BalanceReportTests(unittest.TestCase):
    def report(self, currency: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            for day, start, end in [("01", 20, 19.98), ("15", 19.96, 19.95)]:
                append_ledger_entry(Path(tmp), {
                    "timestamp": f"2027-01-{day}", "provider": "deepseek",
                    "cost": {"status": "known", "currency": currency, "amount": round(start - end, 2),
                             "balance_before": start, "balance_after": end},
                })
            md, _, _ = export_monthly_report(Path(tmp), "2027-01")
            return md.read_text(encoding="utf-8")

    def test_lagged_balance_deducted_once_and_subtotal_visible(self) -> None:
        report = self.report("CNY")
        headline = next(line for line in report.splitlines() if "DeepSeek API" in line)
        for marker in ("¥20.00→¥19.95", "¥0.0500", "¥0.0300"):
            self.assertIn(marker, headline)
        self.assertNotIn("¥0.0800", headline)

    def test_usd_balance_delta_is_never_reported_as_yuan(self) -> None:
        report = self.report("USD")
        self.assertNotIn("¥0.0500", report)
        self.assertNotIn("¥20.00→¥19.95", report)


class RoleCliTests(DispatchSandbox):
    def test_latest_research_stays_read_only_for_both_resume_commands(self) -> None:
        save_task_state(self.task, {
            "codex_thread_id": "research-id",
            "role_thread_ids": {"build": "build-id", "research": "research-id"},
        })
        self.settings["codex"]["extraArgs"] = ["--sandbox", "workspace-write"]
        self.configure()
        steer = self.cli("steer", "--message", "复查调用链", "--dry-run")
        argv = steer["command_preview"]
        self.assertEqual(argv[1:3], ["exec", "resume"])
        self.assertEqual(argv[-2:], ["research-id", "-"])
        self.assertIn('sandbox_mode="read-only"', argv)
        self.assertNotIn("workspace-write", argv)
        self.assertIn("严禁写文件", steer["prompt_preview"])
        attach = self.cli("attach", "--current-tty", "--dry-run")
        self.assertEqual(attach["command_preview"][1:], [
            "resume", "--include-non-interactive", "research-id", "--sandbox", "read-only",
        ])

    def test_missing_worktree_stops_before_using_dirty_main(self) -> None:
        missing = self.root / "removed-worktree"
        save_task_state(self.task, {"worktree_path": str(missing)})
        write_utf8_no_bom(self.repo / "app.py", "# MAIN_ONLY\n")
        before = _snapshot_tree(self.vault)
        for command in ("test", "settle", "qa"):
            with self.subTest(command=command):
                rc, out, err = self.invoke(command, "--dry-run")
                self.assertEqual(rc, 1, out)
                self.assertIn(str(missing), json.loads(err)["error"])
                self.assertEqual(before, _snapshot_tree(self.vault))

    def test_legacy_deepseek_signature_receives_l2_without_stream_kwargs(self) -> None:
        packets = []

        def legacy_chat(adapter, *, system_prompt, user_prompt, model, dry_run):
            packets.append((model, dry_run, user_prompt))
            return ProviderResult(True, "deepseek", model, "api_payg", "VERDICT: NEEDS_REVIEW")

        write_utf8_no_bom(self.task / "l2-evidence.md", "LEGACY_L2")
        self.settings["deepseek"]["apiKey"] = "offline"
        self.configure()
        with mock.patch.object(DeepSeekAdapter, "chat_completion", legacy_chat):
            result = self.cli("qa")
        self.assertEqual(result["verdict"], "NEEDS_REVIEW")
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0][:2], ("deepseek-v4-pro", False))
        self.assertIn("LEGACY_L2", packets[0][2])
        self.assertEqual(self.state()["runs"][-1]["status"], "needs_review")

    def test_dispatch_effort_default_template_and_override_order(self) -> None:
        template = SCRIPTS_DIR.parent / "templates" / "local-config.example.json"
        self.assertEqual(json.loads(template.read_bytes())["codex"]["effort"], "high")
        for configured, flags, expected in [
            ("", [], "high"), ("medium", [], "medium"), ("medium", ["--effort", "xhigh"], "xhigh"),
        ]:
            with self.subTest(configured=configured, flags=flags):
                if configured:
                    self.settings["codex"]["effort"] = configured
                    self.configure()
                argv = self.cli("build", "--dry-run", *flags)["command_preview"]
                self.assertEqual(argv[argv.index("--effort") + 1], expected)

    def test_dry_run_no_workers_windows_checks_or_writes(self) -> None:
        save_task_state(self.task, {
            "codex_thread_id": "last", "role_thread_ids": {"research": "first", "test": "last"},
        })
        write_utf8_no_bom(self.runs / "live.log", "PREVIOUS\n")
        evidence = self.root / "L2.md"
        write_utf8_no_bom(evidence, "MANUAL_EVIDENCE")
        before = _snapshot_tree(self.root)
        commands = [
            ("research", "--question", "调用链"),
            ("build", "--worktree", "--separate-tests", "--interactive"),
            ("build", "--worktree", "--separate-tests"),
            ("test", "--interactive"), ("test", "--l1-cmd", self.l1),
            ("steer", "--role", "research", "--message", "复查"),
            ("attach", "--role", "test"), ("fix", "--feedback", "复测"),
            ("qa", "--l2-log", str(evidence), "--l1-cmd", self.l1),
            ("settle", "--l1-cmd", self.l1),
        ]
        with mock.patch("harness_dispatch.runner.launch_pane") as launch, \
                mock.patch("harness_dispatch.runner.run_l1_checks") as l1, \
                mock.patch.object(AntigravityProbe, "probe_usage") as probe, \
                mock.patch.object(DeepSeekAdapter, "_build_opener") as http_open:
            for command, *flags in commands:
                with self.subTest(command=command, flags=flags):
                    if command != "settle":
                        flags.extend(["--pane", "--pane-backend", "wt"])
                    data = self.cli(command, "--dry-run", *flags)
                    self.assertTrue(data["dry_run"])
                    self.assertEqual(data["status"], "dry_run")
                    if command == "steer":
                        self.assertEqual(data["command_preview"][-2:], ["first", "-"])
                        self.assertIn('sandbox_mode="read-only"', data["command_preview"])
                    if command == "attach":
                        self.assertEqual(data["command_preview"][1:], ["resume", "--include-non-interactive", "last"])
                    self.assertEqual(before, _snapshot_tree(self.root))
            for spy in (launch, l1, probe, http_open):
                spy.assert_not_called()

    def test_missing_role_or_l2_never_falls_back_to_other_evidence(self) -> None:
        save_task_state(self.task, {"codex_thread_id": "other", "role_thread_ids": {"test": "other"}})
        write_utf8_no_bom(self.task / "l2-evidence.md", "DEFAULT")
        before = _snapshot_tree(self.vault)
        for command, flags, marker in [
            ("steer", ["--role", "build", "--message", "复查"], "build"),
            ("attach", ["--role", "fix"], "fix"),
            ("steer", ["--message", "  "], "不能为空"),
            ("qa", ["--l2-log", str(self.root / "missing.md")], "missing.md"),
        ]:
            with self.subTest(command=command, flags=flags):
                rc, out, err = self.invoke(command, "--dry-run", *flags)
                self.assertEqual(rc, 1, out)
                self.assertFalse(json.loads(err)["ok"])
                self.assertIn(marker, json.loads(err)["error"])
                self.assertEqual(before, _snapshot_tree(self.vault))

    def test_dirty_main_build_test_fix_and_status_use_only_the_worktree(self) -> None:
        write_utf8_no_bom(self.repo / "app.py", "# PRIVATE_MAIN_EDIT\n")
        packets = []

        def worker(adapter, **kwargs):
            target = kwargs["repo_dir"]
            self.assertNotEqual(target, self.repo)
            self.assertFalse(kwargs["resume_thread_id"])
            packets.append(kwargs["prompt_text"])
            if len(packets) == 1:
                write_utf8_no_bom(target / "app.py", "# WORKTREE_IMPLEMENTATION\n")
            elif len(packets) == 2:
                write_utf8_no_bom(target / "test_sample.py", "# INDEPENDENT_TEST\n")
            tid = f"thread-{len(packets)}"
            kwargs["on_thread_id"](tid)
            write_utf8_no_bom(kwargs["events_log_path"], json.dumps({"type": "thread.started", "thread_id": tid}))
            return ProviderResult(True, "codex", "offline", "subscription", "PRIVATE_SUMMARY", thread_id=tid)

        with mock.patch.object(CodexAdapter, "run", autospec=True, side_effect=worker):
            build = self.cli("build", "--worktree", "--separate-tests", "--note", "BUILD_ONLY_NOTE",
                             "--l1-cmd", self.l1, "--pane", "--pane-backend", "none")
            self.assertEqual(build["status"], "ready_for_test")
            test = self.cli("test", "--l1-cmd", self.l1)
            self.assertEqual(test["status"], "ready_for_qa")
            fix = self.cli("fix", "--feedback", "FIX_NOTE", "--l1-cmd", self.l1)
            self.assertEqual(fix["status"], "ready_for_test")
        self.assertEqual(len(packets), 3)
        for packet in (packets[0], packets[2]):
            self.assertIn("严禁新增、修改、删除或弱化独立验收测试", packet)
        self.assertIn("BUILD_ONLY_NOTE", packets[0])
        self.assertIn("FIX_NOTE", packets[2])
        for marker in ("严禁修改业务源码", "正常、边界和反例", "DC_SAMPLE", "PITFALL_SAMPLE",
                       "WORKTREE_IMPLEMENTATION", self.l1):
            self.assertIn(marker, packets[1])
        for private in ("PRIVATE_MAIN_EDIT", "PRIVATE_SUMMARY", "BUILD_ONLY_NOTE", "thread-1"):
            self.assertNotIn(private, packets[1])
        self.assertIn("INDEPENDENT_TEST", Path(test["diff_path"]).read_text(encoding="utf-8"))
        self.assertEqual((self.repo / "app.py").read_text(encoding="utf-8"), "# PRIVATE_MAIN_EDIT\n")
        self.assertFalse((self.repo / "test_sample.py").exists())
        status = self.cli("status")
        self.assertEqual(status["exec_dir"], build["exec_dir"])
        self.assertEqual(status["exec_dir"], test["exec_dir"])
        self.assertEqual(status["dirty_files"], [" M app.py", "?? test_sample.py"])
        self.assertEqual(status["state"]["role_thread_ids"], {
            "build": "thread-1", "test": "thread-2", "fix": "thread-3",
        })
        progress = (self.task / "progress.md").read_text(encoding="utf-8")
        for marker in ("thread-1", "thread-2", "thread-3", "dispatch.py watch", "dispatch.py steer", "dispatch.py attach"):
            self.assertIn(marker, progress)
        self.assertEqual([e["stage"] for e in self.ledger()], ["build", "test", "fix"])

    def test_tester_retries_capped_with_real_failed_l1_and_legacy_signature(self) -> None:
        packets = []

        def legacy_run(adapter, *, prompt_text, events_log_path, repo_dir, last_message_path, model, effort, dry_run):
            packets.append(prompt_text)
            write_utf8_no_bom(events_log_path, "{}\n")
            return ProviderResult(True, "codex", "offline", "subscription", "done")

        fail = f'''"{sys.executable}" -B -c "raise SystemExit(9)"'''
        with mock.patch.object(CodexAdapter, "run", legacy_run):
            data = self.cli("test", "--l1-cmd", fail, "--max-retries", "99", expected=1)
        self.assertEqual(data["status"], "paused_test_failed")
        self.assertEqual(data["attempts"], 3)
        self.assertEqual(len(packets), 3)
        self.assertEqual(len(self.ledger()), 3)
        self.assertEqual([r["status"] for r in self.state()["runs"]], ["l1_failed"] * 3)
        for packet in packets[1:]:
            self.assertIn("rc=9", packet)
            self.assertIn("严禁修改业务源码", packet)
        self.assertIn("rc=9", Path(data["l1_log_path"]).read_text(encoding="utf-8"))

    def test_interactive_build_and_test_settle_reuse_checks_and_save_diff(self) -> None:
        for role, flags, expected, marker in [
            ("build", ["--separate-tests"], "ready_for_test", "独立验收测试"),
            ("test", [], "ready_for_qa", "严禁修改业务源码"),
        ]:
            with self.subTest(role=role), mock.patch(
                "harness_dispatch.runner.launch_pane", return_value={"launched": True}
            ) as launch:
                data = self.cli(role, "--interactive", "--pane-backend", "tmux", "--l1-cmd", self.l1, *flags)
                self.assertEqual(data["status"], "awaiting_settle")
                kwargs = launch.call_args.kwargs
                self.assertEqual(kwargs["preferred_backend"], "tmux")
                argv = kwargs["command_argv"]
                self.assertNotIn("resume", argv)
                self.assertEqual(argv[1:3], ["-C", str(self.repo)])
                prompt, = self.runs.glob(f"*-{role}-prompt.md")
                self.assertIn(str(prompt), argv[-1])
                self.assertIn(marker, prompt.read_text(encoding="utf-8"))
                write_utf8_no_bom(self.repo / f"{role}.txt", f"CHANGE_{role}\n")
                settled = self.cli("settle")
                self.assertTrue(settled["l1_ok"])
                self.assertEqual(settled["status"], expected)
                self.assertIn("rc=0", Path(settled["l1_log_path"]).read_text(encoding="utf-8"))
                self.assertIn(f"CHANGE_{role}", Path(settled["diff_path"]).read_text(encoding="utf-8"))
                self.assertIn(expected, (self.task / "progress.md").read_text(encoding="utf-8"))
                self.assertNotIn("interactive_role", self.state())
                self.assertNotIn("interactive_l1", self.state())
        self.assertEqual(self.ledger(), [])

    def test_settle_without_commands_cannot_claim_pass_and_failure_keeps_patch(self) -> None:
        write_utf8_no_bom(self.repo / "new.py", "# PENDING\n")
        missing = self.cli("settle")
        self.assertEqual(missing["status"], "l1_skipped")
        self.assertIsNone(missing["l1_ok"])
        fail = f'''"{sys.executable}" -B -c "raise SystemExit(7)"'''
        failed = self.cli("settle", "--l1-cmd", fail, expected=1)
        self.assertFalse(failed["l1_ok"])
        self.assertEqual(self.state()["status"], "paused_settle_failed")
        self.assertIn("PENDING", Path(failed["diff_path"]).read_text(encoding="utf-8"))
        self.assertIn("rc=7", Path(failed["l1_log_path"]).read_text(encoding="utf-8"))

    def test_watch_follows_append_until_idle_and_status_returns_last_15(self) -> None:
        lines = [f"进度-{n:02}" for n in range(30)]
        log = self.runs / "live.log"
        status = self.runs / "live-status.json"
        write_utf8_no_bom(log, "\n".join(lines) + "\n")
        write_utf8_no_bom(status, '{"active":true}')
        before = _snapshot_tree(self.vault)

        def tick(interval):
            if tick_count.call_count == 1:
                with log.open("a", encoding="utf-8") as stream:
                    stream.write("最后一行\n")
                write_utf8_no_bom(status, '{"active":false,"final_status":"finished"}')

        with mock.patch("harness_dispatch.live.time.sleep", side_effect=tick) as tick_count:
            rc, out, err = _run_cli(["--config", str(self.config), "watch", "--task-dir", str(self.task),
                                     "--from-start", "--until-idle", "--max-seconds", "2"])
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("final_status=finished", out)
        self.assertIn(lines[0], out)
        self.assertEqual(out.count("最后一行"), 1)
        after = _snapshot_tree(self.vault)
        snapshot = self.cli("status")
        self.assertEqual(snapshot["live_tail"], lines[-14:] + ["最后一行"])
        self.assertEqual(snapshot["live_status"], {"active": False, "final_status": "finished"})
        self.assertEqual(_snapshot_tree(self.vault), after)
        self.assertEqual(before.keys(), after.keys())


if __name__ == "__main__":
    unittest.main()
