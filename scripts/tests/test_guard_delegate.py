"""Black-box contract tests for the PreToolUse hook and its registrations."""

from __future__ import annotations

import codecs
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path, PureWindowsPath


ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "hooks" / "guard-delegate.py"
MATCHER = "write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content"
SCRATCH = PureWindowsPath("C:/", "Users", "demo", ".gemini", "antigravity", "scratch")


def event(tool, **args):
    return {"toolCall": {"name": tool, "args": args}}


def new_source(path="scratch/demo.py"):
    return event("write_file", Path=path, Content="示例")


class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.bin_dir = self.home / "bin"
        self.bin_dir.mkdir()
        self.config = self.home / ".dev-harness" / "local-config.json"
        self.config.parent.mkdir()
        self.project = self.home / "测试 项目"
        self.project.mkdir()
        self.source = self.project / "Existing.py"
        self.source.write_text("original\n" * 60, encoding="utf-8")
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.upper().startswith(("DEV_HARNESS_", "PYTHON"))
        }
        self.env.update(
            HOME=str(self.home), USERPROFILE=str(self.home),
            PATH=str(self.bin_dir), PYTHONIOENCODING="gbk",
        )

    def configure(self, **settings):
        self.config.write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8-sig")

    def invoke(self, data, *options):
        # -S excludes site-packages. A GBK text stream must still yield UTF-8 bytes.
        proc = subprocess.run(
            [sys.executable, "-S", "-W", "error", "-B", str(GUARD), *options],
            input=data, cwd=self.home, env=self.env, capture_output=True, timeout=5,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, b"")
        return json.loads(proc.stdout.decode("utf-8"))

    def check(self, payload, expected, *, force=True, bom=False, options=()):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if bom:
            data = codecs.BOM_UTF8 + data
        if force:
            options = ("--force-enforce", *options)
        result = self.invoke(data, *options)
        if expected == "allow":
            self.assertEqual(result, {"decision": "allow"})
        else:
            self.assertEqual(result.get("decision"), expected, result)
            self.assertEqual(set(result), {"decision", "reason"})
            self.assertIsInstance(result["reason"], str)
            self.assertTrue(result["reason"].strip())
            return result["reason"]

    def test_self_test_without_codex_or_local_settings(self):
        self.assertFalse(GUARD.read_bytes().startswith(codecs.BOM_UTF8))
        self.configure(delegateGuard={"enabled": False, "maxDirectLines": 100})
        self.env["DEV_HARNESS_ALLOW_DIRECT_WRITE"] = "1"
        for options in ((), ("--force-enforce",)):
            with self.subTest(options=options):
                result = self.invoke(b"", "--self-test", *options)
                self.assertIs(result["ok"], True)
                self.assertEqual(len(result["cases"]), 4)
                self.assertCountEqual(
                    [case["actual"] for case in result["cases"]], ["deny", "deny", "allow", "allow"]
                )
                for case in result["cases"]:
                    self.assertEqual(case["actual"], case["expected"])

    def test_invalid_input_returns_empty_object(self):
        for data in (b"", b"{", b"\xff", b"[]", b"null", codecs.BOM_UTF8 + b"bad"):
            with self.subTest(data=data):
                self.assertEqual(self.invoke(data, "--force-enforce"), {})

    def test_unrelated_tool_or_unusable_path(self):
        self.check(event("read_file", Path="scratch/demo.py"), "allow")
        self.check(event("write_file", Content="x"), "allow")
        for path in (None, 1, [], "", "  ", "bad\x00name.py"):
            with self.subTest(path=path):
                self.check(new_source(path), "allow")

    def test_windows_scratch_and_actionable_reason(self):
        path = SCRATCH / "pelican-test" / "pelican.html"
        reason = self.check(event("write_file", Path=str(path), Content="<p>你好</p>"), "deny")
        for token in (
            "pelican.html", "新建源码文件", "/feature-plan", "PLAN.md", "scratch",
            "git init && git add -A && git commit -m init", "scripts/dispatch.py build --separate-tests",
            "Codex", "独立", "test", "qa", "DeepSeek", "盲审", "默认不加 --pane", "[直写]", "跳过派单",
        ):
            with self.subTest(token=token):
                self.assertIn(token, reason)

    def test_bom_chinese_and_path_aliases(self):
        path = str(SCRATCH / "中文 目录" / "新建🚲.HTML")
        for key in ("Path", "TargetFile", "file_path", "path"):
            with self.subTest(key=key):
                payload = event("WrItE_To_FiLe", **{key: path}, CodeContent="你好", Overwrite=True)
                reason = self.check(payload, "deny", bom=True)
                self.assertIn("新建🚲.HTML", reason)
                self.assertIn("新建源码文件", reason)
        for key in ("toolInput", "toolArgs"):
            with self.subTest(key=key):
                self.check({"toolName": "WRITE_FILE", key: {"path": path, "Content": ""}}, "deny")

    def test_new_source_including_empty_and_extensionless_build_files(self):
        extensions = (
            "py js jsx mjs cjs ts tsx html htm css scss less vue svelte java kt kts go rs "
            "c cc cpp h hpp cs rb php swift scala sh bash zsh ps1 bat cmd sql graphql proto tf"
        )
        names = ["sample." + ext for ext in extensions.split()] + ["Dockerfile", "Makefile"]
        for name in names:
            with self.subTest(name=name):
                reason = self.check(event("write_file", Path=name, Content=""), "deny")
                self.assertIn(name, reason)
                self.assertIn("新建源码文件", reason)
        self.check(event("write_to_file", TargetFile="new.ts", CodeContent="x"), "deny")
        self.check(event("write_file", Path="new.py", Append=True, Content="x"), "deny")

    def test_non_sources_even_in_scratch(self):
        for name in (
            "a.md", "a.markdown", "a.txt", "a.rst", "a.csv", "a.log", "a.jsonl", ".env",
            ".gitignore", "LICENSE", "app.py.txt", "Makefile.md", "Dockerfile.example", "data.json",
        ):
            with self.subTest(name=name):
                self.check(event("write_file", Path=str(SCRATCH / name), Content="行\n" * 31), "allow")

    def test_whitelisted_directories(self):
        for path in (
            r"D:\WORK-VAULT\docs\demo.js", "~/.dev-harness/a.py", "~/.codex/a.py",
            "~/.claude/a.py", r"~\.GeMiNi\Config\demo.ts", "~/.agents/a.sh",
            "~/.gemini/GEMINI.md", "~/.gemini/antigravity/brain/task/PLAN.md",
        ):
            with self.subTest(path=path):
                self.check(new_source(path), "allow")

    def test_scratch_takes_priority_and_directory_matches_are_exact(self):
        for path in (
            r"D:\WORK-VAULT\ScRaTcH\demo.js", "scratch/.agents/a.py",
            str(SCRATCH / ".codex" / "a.py"), "~/.gemini/config/../antigravity/scratch/a.ts",
            "~/.gemini/antigravity/brain/a.py", "~/.gemini/config-old/a.py", "work-vault-copy/a.py",
        ):
            with self.subTest(path=path):
                self.check(new_source(path), "deny")

    def test_config_and_environment_vault_roots(self):
        roots = [str(self.home / name) for name in ("资料", "账单", "项目甲", "项目乙")]
        self.configure(vaultRoot=roots[0], billingDir=roots[1], vaultProjectsDirs=roots[2:])
        for mode in ("config", "env"):
            if mode == "env":
                self.config.unlink()
                self.env.update(
                    DEV_HARNESS_VAULT_ROOT=roots[0], DEV_HARNESS_BILLING_DIR=roots[1],
                    DEV_HARNESS_VAULT_PROJECTS=os.pathsep.join(roots[2:]),
                )
            for root in roots:
                with self.subTest(mode=mode, root=root):
                    self.check(new_source(root + "/app.js"), "allow")
            self.check(new_source(roots[0] + "-copy/app.js"), "deny")
            self.check(new_source(roots[0] + "/scratch/app.js"), "deny")

    def test_existing_overwrite_and_append_relative_to_event_cwd(self):
        for tool, field in (("write_file", "Content"), ("write_to_file", "CodeContent")):
            for flag in ("Overwrite", "Append"):
                for count, decision in ((30, "allow"), (31, "deny")):
                    with self.subTest(tool=tool, flag=flag, count=count):
                        args = {"Path": self.source.name, field: "行\r\n" * count, flag: True}
                        payload = event(tool, **args)
                        payload["cwd"] = str(self.project)
                        reason = self.check(payload, decision)
                        if decision == "deny":
                            self.assertIn(self.source.name, reason)
                            self.assertIn("修改超 30 行", reason)
        self.assertEqual(self.source.read_text(encoding="utf-8"), "original\n" * 60)

    def test_existing_file_without_overwrite_or_append(self):
        for flags in ({}, {"Overwrite": False, "Append": False}):
            with self.subTest(flags=flags):
                payload = event("write_file", Path=str(self.source), Content="x\n" * 31, **flags)
                self.check(payload, "allow")

    def test_single_edit_uses_larger_side_including_deletions(self):
        for tool, old, new in (
            ("EdIt_FiLe", "Target", "Replacement"),
            ("REPLACE_FILE_CONTENT", "TargetContent", "ReplacementContent"),
            ("multi_replace_file_content", "TargetContent", "ReplacementContent"),
        ):
            for before, after, decision in ((30, 30, "allow"), (31, 0, "deny"), (0, 31, "deny")):
                with self.subTest(tool=tool, before=before, after=after):
                    args = {old: "old\n" * before, new: "\n".join(["new"] * after)}
                    self.check(event(tool, file_path=str(self.source), **args), decision)

    def test_batches_sum_each_change_maximum(self):
        for tool, batch, old, new in (
            ("edit_file", "Edits", "Target", "Replacement"),
            ("replace_file_content", "ReplacementChunks", "TargetContent", "ReplacementContent"),
            ("MULTI_REPLACE_FILE_CONTENT", "ReplacementChunks", "TargetContent", "ReplacementContent"),
        ):
            for count, decision in ((15, "allow"), (16, "deny")):
                with self.subTest(tool=tool, total=15 + count):
                    changes = [{old: "a\n" * 15, new: "x"}, {old: "y", new: "b\n" * count}]
                    self.check(event(tool, TargetFile=str(self.source), **{batch: changes}), decision)

    def test_limit_config_and_cli_precedence(self):
        self.configure(delegateGuard={"maxDirectLines": 2})
        for limit, options in ((2, ()), (0, ("--max-lines", "0")), (35, ("--max-lines", "35"))):
            for count, decision in ((limit, "allow"), (limit + 1, "deny")):
                with self.subTest(limit=limit, count=count):
                    payload = event("edit_file", path=str(self.source), Replacement="x\n" * count)
                    reason = self.check(payload, decision, options=options)
                    if decision == "deny":
                        self.assertIn(f"修改超 {limit} 行", reason)

    def test_only_explicit_config_or_environment_disables_guard(self):
        self.env["DEV_HARNESS_ALLOW_DIRECT_WRITE"] = "1"
        self.check(new_source(), "allow")
        self.env["DEV_HARNESS_ALLOW_DIRECT_WRITE"] = "0"
        self.configure(delegateGuard={"enabled": False})
        self.check(new_source(), "allow")
        self.configure(delegateGuard={"enabled": "false"})
        self.check(new_source(), "deny")
        self.config.write_text("{", encoding="utf-8")
        self.check(new_source(), "deny")

    def test_explicit_direct_requests(self):
        for phrase in ("[直写]", "跳过派单", "不要派单", "别派Codex", "你直接手写", "直接手写", "不走派单"):
            with self.subTest(phrase=phrase):
                self.check(dict(new_source(), lastUserInput=f"本次{phrase}，写个示例。"), "allow")
        self.check(event("write_file", Path="scratch/demo.py", Content="[直写] 跳过派单"), "deny")
        edit = event("edit_file", Path=str(self.source), Replacement="x\n" * 31)
        self.check(dict(edit, lastUserInput="[直写] 更新此文件"), "allow")

    def test_explicit_request_to_delegate_does_not_authorize_direct_writes(self):
        for message in ("请按流程派单。", "不要跳过派单，请按流程派给 Codex。", "禁止直接手写，请按流程派单。"):
            with self.subTest(message=message):
                self.check(dict(new_source(), lastUserInput=message), "deny")

    def test_large_edit_requires_affirmative_permission_with_codex_available(self):
        # Exercise executable discovery without --force-enforce or a real CLI account.
        self.configure(codex={"binary": sys.executable})
        edit = event("edit_file", Path=str(self.source), Replacement="更新\n" * 31)
        for message, expected in (
            ("修改这个文件。", "deny"),
            ("可以直接手写，修改这个文件。", "allow"),
            ("禁止直接手写，修改这个文件。", "deny"),
        ):
            with self.subTest(message=message):
                self.check(dict(edit, lastUserInput=message), expected, force=False)

    def test_existing_scratch_source_is_always_denied(self):
        scratch_file = self.home / ".gemini" / "antigravity" / "scratch" / "demo.py"
        scratch_file.parent.mkdir(parents=True, exist_ok=True)
        scratch_file.write_text("old\n", encoding="utf-8")
        for payload in (
            event("write_file", Path=str(scratch_file), Content="x"),
            event("write_file", Path=str(scratch_file), Content="x", Overwrite=True),
            event("edit_file", Path=str(scratch_file), Replacement="x"),
            event("replace_file_content", TargetFile=str(scratch_file), ReplacementContent="x"),
        ):
            with self.subTest(tool=payload["toolCall"]["name"]):
                self.check(payload, "deny")

    def test_codex_detection_and_force_enforce(self):
        self.check(new_source(), "allow", force=False)
        self.check(new_source(), "deny")
        self.configure(codex={"binary": sys.executable})
        self.check(new_source(), "deny", force=False)
        self.configure(codex={"binary": "missing-codex"})
        self.check(new_source(), "allow", force=False)
        names = ("codex.cmd", "codex.exe", "codex.bat") if os.name == "nt" else ("codex",)
        for name in names:
            with self.subTest(name=name):
                executable = self.bin_dir / name
                executable.touch(mode=0o755)
                self.check(new_source(), "deny", force=False)
                executable.unlink()


class HookTemplateTests(unittest.TestCase):
    def test_utf8_registrations_and_commands(self):
        for platform in ("windows", "macos"):
            with self.subTest(platform=platform):
                data = (ROOT / "templates" / "hooks" / f"hooks.{platform}.json").read_bytes()
                self.assertFalse(data.startswith(codecs.BOM_UTF8))
                config = json.loads(data.decode("utf-8"))
                session, = config["dev-harness-pitfalls"]["SessionStart"]
                group, = config["dev-harness-delegate-guard"]["PreToolUse"]
                self.assertEqual(group["matcher"], MATCHER)
                guard, = group["hooks"]
                for hook, script in ((session, "inject-pitfalls.py"), (guard, "guard-delegate.py")):
                    self.assertEqual(hook["type"], "command")
                    self.assertEqual(hook["timeout"], 5)
                    command = hook["command"].replace("\\", "/")
                    self.assertTrue(command.endswith("/hooks/" + script), command)
                    self.assertIn("python.exe " if platform == "windows" else "python3 ", command)


if __name__ == "__main__":
    unittest.main()
