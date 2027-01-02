"""Independent V2.1 contract tests. All provider traffic stays in memory."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from harness_dispatch import cli, runner
from harness_dispatch.adapters import DeepSeekAdapter, ProviderResult, resolve_binary
from harness_dispatch.config import load_config
from harness_dispatch.context_compiler import compile_build_prompt, compile_qa_prompts
from harness_dispatch.runner import HarnessRunner, detect_l1_command_syntax_error


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.path = self.root / "local-config.json"
        env = patch.dict(os.environ, DEV_HARNESS_VAULT_ROOT=str(self.root / "vault"),
                         DEV_HARNESS_VAULT_PROJECTS="", DEV_HARNESS_CODEX_EFFORT="",
                         DEV_HARNESS_BILLING_DIR=str(self.root / "billing"),
                         DEEPSEEK_API_KEY="", DEEPSEEK_BASE_URL="")
        env.start()
        self.addCleanup(env.stop)

    def config(self, **options):
        self.path.write_text(json.dumps({"deepseek": options}), encoding="utf-8")
        return load_config(config_path=str(self.path), kit_root=self.root)


class ConfigTests(Workspace):
    def test_dispatcher_and_example_defaults(self):
        config = self.config()
        self.assertEqual(config.codex_effort, "high")
        self.assertEqual(config.deepseek_qa_max_tokens, 131072)
        self.assertEqual(config.deepseek_qa_reasoning_effort, "high")
        example = json.loads((ROOT / "templates/local-config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(example["codex"]["effort"], "high")
        self.assertEqual(example["deepseek"]["qaMaxTokens"], 131072)
        self.assertEqual(example["deepseek"]["qaReasoningEffort"], "high")

    def test_token_budget_bounds_and_invalid_types(self):
        for value, expected in [
            (-1, 1024), (0, 1024), (1023, 1024), (1024, 1024), (65536, 65536),
            (393216, 393216), (393217, 393216), ("8192", 8192),
            (True, 131072), (None, 131072), (1.5, 131072), ("bad", 131072),
        ]:
            with self.subTest(value=value):
                self.assertEqual(self.config(qaMaxTokens=value).deepseek_qa_max_tokens, expected)

    def test_effort_allowlist_and_fallback(self):
        valid = ("none", "low", "high", "max")
        for value in (*valid, "medium", "xhigh", "", None, True, ["low"]):
            with self.subTest(value=value):
                config = self.config(qaReasoningEffort=value)
                self.assertEqual(config.deepseek_qa_reasoning_effort, value if value in valid else "high")


def completion(stream, text="", finish="stop", reasoning=0):
    """Keep the SSE finish event separate from the final usage-only event."""
    usage = {"prompt_tokens": 12, "prompt_cache_hit_tokens": 5,
             "completion_tokens": reasoning + (3 if text.strip() else 0),
             "completion_tokens_details": {"reasoning_tokens": reasoning}}
    if stream:
        chunks = [{"choices": [{"delta": {"reasoning_content": "分析"}}]}] if reasoning else []
        for part in (text[:3], text[3:]):
            chunks.append({"choices": [{"delta": {"content": part}}]})
        chunks.append({"choices": [{"delta": {}, "finish_reason": finish}]})
        chunks.append({"choices": [], "usage": usage})
        body = "".join("data: " + json.dumps(chunk) + "\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    else:
        choice = {"message": {"content": text}, "finish_reason": finish}
        body = json.dumps({"choices": [choice], "usage": usage})
    response = io.BytesIO(body.encode("utf-8"))
    response.headers = {"Content-Type": "text/event-stream; charset=utf-8" if stream else "application/json"}
    return response


def offline_adapter(config, responses):
    config.deepseek_api_key = "offline"
    adapter = DeepSeekAdapter(config)
    adapter.query_balance = Mock(side_effect=[{"currency": "CNY", "total_balance": n} for n in (8, 7.5)])
    opener = Mock()
    opener.open.side_effect = responses
    adapter._build_opener = Mock(return_value=opener)
    return adapter, opener


class CompletionTests(Workspace):
    def chat(self, stream, responses, **options):
        adapter, opener = offline_adapter(self.config(), responses)
        log = Mock()
        result = adapter.chat_completion(system_prompt="评审", user_prompt="契约", stream=stream,
                                         live_log=log, **options)
        payloads = [json.loads(call.args[0].data) for call in opener.open.call_args_list]
        self.assertEqual(adapter.query_balance.call_count, 2)
        self.assertEqual(result.cost.method, "balance_delta_verified")
        self.assertEqual(result.cost.amount, 0.5)
        self.assertEqual(len(payloads), len(responses))
        for payload in payloads:
            self.assertIs(payload["stream"], stream)
        return result, payloads, log

    def test_nonempty_reply_preserves_budget_and_all_valid_efforts(self):
        for stream in (True, False):
            for effort in ("none", "low", "high", "max"):
                with self.subTest(stream=stream, effort=effort):
                    result, requests, _ = self.chat(stream, [completion(stream, "中文评审通过", reasoning=4)],
                                                    max_tokens=131072, reasoning_effort=effort)
                    self.assertTrue(result.ok, result.error)
                    self.assertEqual(result.output_text, "中文评审通过")
                    self.assertEqual(requests[0]["max_tokens"], 131072)
                    self.assertEqual(requests[0]["reasoning_effort"], effort)

    def test_invalid_adapter_options_are_omitted(self):
        for budget in (0, -1, True, 1.5):
            with self.subTest(budget=budget):
                result, requests, _ = self.chat(False, [completion(False, "ok")],
                                                max_tokens=budget, reasoning_effort="medium")
                self.assertTrue(result.ok, result.error)
                self.assertNotIn("max_tokens", requests[0])
                self.assertNotIn("reasoning_effort", requests[0])

    def test_length_alone_retries_once_and_preserves_request(self):
        for stream in (True, False):
            with self.subTest(stream=stream):
                replies = [completion(stream, finish="length"), completion(stream, "完整裁决")]
                result, requests, log = self.chat(stream, replies, max_tokens=65536, reasoning_effort="max")
                self.assertTrue(result.ok, result.error)
                self.assertEqual(result.output_text, "完整裁决")
                self.assertEqual(requests[0]["reasoning_effort"], "max")
                self.assertEqual(requests[0]["max_tokens"], 65536)
                self.assertEqual(requests[1], dict(requests[0], reasoning_effort="low"))
                self.assertRegex(str(log.emit.call_args_list), r"重试.*low|low.*重试")

    def test_reasoning_alone_retries_with_default_budget_and_combines_usage(self):
        for stream in (True, False):
            with self.subTest(stream=stream):
                replies = [completion(stream, "  \n", reasoning=65536), completion(stream, "通过", reasoning=2)]
                result, requests, _ = self.chat(stream, replies)
                self.assertTrue(result.ok, result.error)
                self.assertEqual(result.output_text, "通过")
                self.assertEqual(requests[1]["reasoning_effort"], "low")
                self.assertEqual(requests[1]["max_tokens"], 131072)
                self.assertEqual(result.tokens.to_dict(), {
                    "input_total": 24, "input_cache_hit": 10, "input_cache_miss": 14,
                    "output": 65541, "reasoning_output": 65538,
                })

    def test_second_empty_completion_fails_with_reason_and_both_charges(self):
        for stream in (True, False):
            with self.subTest(stream=stream):
                replies = [completion(stream, finish="length", reasoning=n) for n in (7, 19)]
                result, requests, _ = self.chat(stream, replies, reasoning_effort="high")
                self.assertEqual([p["reasoning_effort"] for p in requests], ["high", "low"])
                self.assertFalse(result.ok)
                self.assertNotEqual(result.exit_code, 0)
                self.assertEqual(result.output_text, "")
                self.assertEqual(result.tokens.reasoning_output, 26)
                for detail in ("空正文", "length", "19", "max_tokens"):
                    self.assertIn(detail, result.error)

    def test_retry_timeout_preserves_first_attempt_usage_and_reports_failure(self):
        for stream in (True, False):
            with self.subTest(stream=stream):
                replies = [completion(stream, finish="length", reasoning=65536), TimeoutError("timeout")]
                result, requests, _ = self.chat(stream, replies, max_tokens=131072, reasoning_effort="high")
                self.assertEqual(requests[1], dict(requests[0], reasoning_effort="low"))
                self.assertFalse(result.ok)
                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("timeout", result.error)
                self.assertEqual(result.tokens.input_total, 12)
                self.assertEqual(result.tokens.reasoning_output, 65536)

    def test_low_disabled_or_unexplained_empty_never_retries(self):
        for stream in (True, False):
            for effort, allow, finish in (("low", True, "length"), ("high", False, "length"),
                                          ("high", True, "stop")):
                with self.subTest(stream=stream, effort=effort, allow=allow, finish=finish):
                    result, _, _ = self.chat(stream, [completion(stream, " \t", finish)],
                                             reasoning_effort=effort, allow_truncation_fallback=allow)
                    self.assertFalse(result.ok)
                    self.assertIn("空正文", result.error)
                    self.assertIn(finish, result.error)


class BinaryAndPromptTests(Workspace):
    def test_bare_codex_uses_path_even_with_local_namesake(self):
        local = self.root / "codex"
        local.write_text("plain text", encoding="utf-8")
        bindir = self.root / "bin"
        bindir.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        with patch.dict(os.environ, PATH=str(bindir)):
            self.assertIsNone(resolve_binary("codex"))
            installed = bindir / ("codex.cmd" if os.name == "nt" else "codex")
            installed.touch(mode=0o755)
            self.assertEqual(Path(resolve_binary("codex")).resolve(), installed)
            if os.name == "posix":
                self.assertIsNone(resolve_binary("./codex"))
                local.chmod(0o755)
                self.assertEqual(Path(resolve_binary("./codex")).resolve(), local)
                self.assertEqual(Path(resolve_binary("codex")).resolve(), installed)

    def test_separate_tests_limits_build_with_or_without_l1(self):
        common = dict(repo_name="demo", task_slug="check", plan_text="计划", pitfalls_context="", hard_rules="")
        for commands in ([], ["python check.py"]):
            with self.subTest(commands=commands):
                prompt = compile_build_prompt(**common, l1_commands=commands, separate_tests=True)
                for phrase in ("只实现 PLAN.md", "仅运行 1 次", "严禁自建临时大规模模拟脚本",
                               "反例变异套件", "无头浏览器压测", "独立测试员", *commands):
                    self.assertIn(phrase, prompt)
                self.assertNotIn("类型检查、单测与构建验证", prompt)
        regular = compile_build_prompt(**common, l1_commands=[], separate_tests=False)
        self.assertNotIn("严禁自建临时大规模模拟脚本", regular)

    def test_qa_system_prompt_limits_repetition_and_requires_verdict(self):
        system, _ = compile_qa_prompts(repo_name="demo", task_slug="check", plan_text="计划",
                                       diff_text="", l1_log_text="", pitfalls_context="")
        for phrase in ("禁止在思考过程中逐帧/逐行", "数学推导", "抄录大段源码", "可证伪证据",
                       "完整中文评审报告", "VERDICT: PASS", "VERDICT: FAIL", "VERDICT: NEEDS_REVIEW"):
            self.assertIn(phrase, system)


class CommandTests(unittest.TestCase):
    def test_redirects_respect_cmd_quotes_caret_and_platform(self):
        for cmd in ("echo <svg", "echo ok > output", "echo '<svg'"):
            with self.subTest(cmd=cmd):
                self.assertTrue(detect_l1_command_syntax_error(cmd, "", "win32"))
                self.assertEqual(detect_l1_command_syntax_error(cmd, "", "linux"), "")
        for cmd in ('python -c "print(1 < 2)"', 'echo "<svg>"', "echo ^<svg^>"):
            with self.subTest(cmd=cmd):
                self.assertEqual(detect_l1_command_syntax_error(cmd, "", "win32"), "")

    def test_shell_diagnostics_match_command_failures(self):
        for message in ("系统找不到指定的文件。", "此时不应有 )。", "'bad' 不是内部或外部命令",
                        "'bad' is not recognized as an internal or external command",
                        "bash: line 1: bad: command not found", "zsh: command not found: bad",
                        "sh: 1: bad: not found", "bad: No such file or directory"):
            with self.subTest(message=message):
                self.assertTrue(detect_l1_command_syntax_error("bad --check", message, "win32"))

    def test_business_diagnostics_are_retryable(self):
        for message in ("AssertionError: command not found", "AssertionError: 系统找不到指定的文件",
                        "AssertionError: 命令语法不正确。", "AssertionError: The syntax of the command is incorrect.",
                        "FileNotFoundError: [Errno 2] No such file or directory: 'sample.txt'",
                        "sample.txt: No such file or directory", "Expected: 'bad' 不是内部或外部命令"):
            with self.subTest(message=message):
                self.assertEqual(detect_l1_command_syntax_error("python check.py", message, "win32"), "")


class RunnerWorkspace(Workspace):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "demo"
        self.task = self.root / "task"
        self.task.mkdir()
        (self.task / "PLAN.md").write_text("验收测试", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        quota = patch.object(HarnessRunner, "_probe_agy_usage", return_value=(None, ""))
        self.quota = quota.start()
        self.addCleanup(quota.stop)


class WorkerTests(RunnerWorkspace):
    def worker(self, stage, commands, outcomes):
        # Exercise real L1 formatting, section selection, retry loop and persisted state.
        codex = Mock()
        codex.run.return_value = ProviderResult(True, "codex", "model", "subscription", "done")
        harness = HarnessRunner(self.config(), codex_adapter=codex)
        task = Path(tempfile.mkdtemp(dir=self.root, prefix=stage))
        (task / "PLAN.md").write_text("验收测试", encoding="utf-8")
        extra = {"feedback": "修复断言"} if stage == "fix" else {}
        shell = Mock(wraps=subprocess)
        shell.run.side_effect = [subprocess.CompletedProcess([], rc, b"", msg.encode("utf-8"))
                                 for rc, msg in outcomes]
        with patch.object(runner, "sys", platform="win32"), patch.object(runner, "subprocess", shell):
            result = getattr(harness, "run_" + stage)(
                task_dir=task, repo_dir=self.repo, l1_cmds=commands, max_retries=3,
                stream_stderr=False, **extra,
            )
        self.assertEqual(result["attempts"], codex.run.call_count)
        self.assertEqual(shell.run.call_count, len(commands) * codex.run.call_count)
        state = json.loads((task / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["status"], result["status"])
        return result, state["runs"][-1]

    def assert_fused(self, stage, cmd, message):
        result, run = self.worker(stage, [cmd], [(1, message)] * 3)
        self.assertFalse(result["ok"])
        self.assertEqual(result["attempts"], 1, result["failure_reason"])
        self.assertEqual(result["status"], "paused_" + stage + "_failed")
        self.assertIn("L1 命令本身存在 shell 语法或环境错误，已熔断防止无效重试", result["failure_reason"])
        self.assertEqual(run["failure_reason"], result["failure_reason"])

    def test_all_workers_stop_on_redirect_or_unknown_command(self):
        for stage in ("build", "test", "fix"):
            for cmd, message in (("echo <svg", ""),
                                 ("bad", "'bad' is not recognized as an internal or external command")):
                with self.subTest(stage=stage, cmd=cmd):
                    self.assert_fused(stage, cmd, message)

    def test_cmd_syntax_error_without_redirect_stops_immediately(self):
        for message in ("命令语法不正确。", "The syntax of the command is incorrect."):
            with self.subTest(message=message):
                self.assert_fused("test", "if", message)

    def test_all_workers_retry_business_failure_up_to_limit(self):
        for stage in ("build", "test", "fix"):
            with self.subTest(stage=stage):
                result, _ = self.worker(stage, ["python check.py"], [(1, "AssertionError: 3 != 4")] * 3)
                self.assertFalse(result["ok"])
                self.assertEqual(result["attempts"], 3)
                self.assertEqual(result["status"], "paused_" + stage + "_failed")

    def test_missing_input_argument_is_not_a_missing_command(self):
        # check.py ran and reported a missing fixture named in its arguments.
        diagnostic = "AssertionError: missing input fixture\nsample.txt: No such file or directory"
        result, _ = self.worker("test", ["python check.py sample.txt"], [(1, diagnostic), (0, "")])
        self.assertEqual(result["attempts"], 2, result["failure_reason"])
        self.assertTrue(result["ok"], result["failure_reason"])

    def test_only_failed_section_counts_and_retry_can_pass(self):
        outcomes = [(0, "command not found"), (1, "AssertionError: command not found"), (0, ""), (0, "")]
        result, _ = self.worker("build", ["echo ok > out", "python check.py"], outcomes)
        self.assertTrue(result["ok"], result["failure_reason"])
        self.assertEqual(result["attempts"], 2)


class QaTests(RunnerWorkspace):
    def test_runner_sends_defaults_config_and_clamped_overrides(self):
        for config, options, expected in [
            ({}, {}, (131072, "high")),
            ({"qaMaxTokens": 8192, "qaReasoningEffort": "none"}, {}, (8192, "none")),
            ({"qaReasoningEffort": "max"}, {"max_tokens": 0, "reasoning_effort": "low"}, (1024, "low")),
            ({}, {"max_tokens": 393217}, (393216, "high")),
        ]:
            with self.subTest(config=config, options=options):
                cfg = self.config(**config)
                adapter, opener = offline_adapter(cfg, [completion(True, "VERDICT: PASS\n完整报告")])
                harness = HarnessRunner(cfg, deepseek_adapter=adapter)
                result = harness.run_qa(task_dir=self.task, repo_dir=self.repo, stream_stderr=False, **options)
                self.assertTrue(result["ok"], result)
                self.assertEqual(result["verdict"], "PASS")
                payload = json.loads(opener.open.call_args.args[0].data)
                self.assertEqual((payload["max_tokens"], payload["reasoning_effort"]), expected)

    def test_empty_retry_pauses_qa_without_creating_report(self):
        cfg = self.config()
        adapter, opener = offline_adapter(cfg, [completion(True, finish="length") for _ in range(2)])
        harness = HarnessRunner(cfg, deepseek_adapter=adapter)
        result = harness.run_qa(task_dir=self.task, repo_dir=self.repo, stream_stderr=False)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "paused_qa_error")
        self.assertIn("空正文", result["error"])
        self.assertEqual(opener.open.call_count, 2)
        self.assertEqual(list((self.task / "runs").glob("*-qa-deepseek.md")), [])

    def test_cli_dry_run_has_no_provider_or_filesystem_effects(self):
        self.config(qaMaxTokens=2048, qaReasoningEffort="max")
        args = ["--config", str(self.path), "qa", "--task-dir", str(self.task), "--repo", str(self.repo),
                "--reasoning-effort", "low", "--max-tokens", "65536", "--dry-run"]

        def snapshot():
            return {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")
                    if ".git" not in p.parts}

        before = snapshot()
        output = io.StringIO()
        with patch.object(DeepSeekAdapter, "_build_opener") as network, redirect_stdout(output):
            self.assertEqual(cli.main(args), 0)
        preview = json.loads(output.getvalue())
        self.assertTrue(preview["ok"])
        self.assertTrue(preview["dry_run"])
        self.assertEqual(preview["verdict"], "DRY_RUN")
        self.assertEqual((preview["reasoning_effort"], preview["max_tokens"]), ("low", 65536))
        self.assertEqual(preview["report_path"], "")
        network.assert_not_called()
        self.quota.assert_not_called()
        self.assertEqual(snapshot(), before)

    def test_cli_rejects_unsupported_effort_and_non_integer_budget(self):
        for flag, value in (("--reasoning-effort", "medium"), ("--max-tokens", "1.5")):
            with self.subTest(flag=flag), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                cli.build_parser().parse_args(["qa", "--task-dir", str(self.task), flag, value])
            self.assertEqual(error.exception.code, 2)
