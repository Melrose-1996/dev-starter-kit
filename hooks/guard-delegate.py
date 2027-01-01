#!/usr/bin/env python3
"""Antigravity PreToolUse guard for source changes that require delegation."""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import sys
from pathlib import Path
from typing import Mapping


WRITE_TOOLS = {"write_file", "write_to_file"}
EDIT_TOOLS = {"edit_file", "replace_file_content", "multi_replace_file_content"}
SOURCE_SUFFIXES = set("""
    .py .js .jsx .mjs .cjs .ts .tsx .html .htm .css .scss .less .vue .svelte
    .java .kt .kts .go .rs .c .cc .cpp .h .hpp .cs .rb .php .swift .scala
    .sh .bash .zsh .ps1 .bat .cmd .sql .graphql .proto .tf
""".split())
DIRECT_REQUEST = r"(?:\[直写\]|跳过派单|不要派单|别派codex|你?直接手写|不走派单)"
NEGATED_PREFIX = (
    r"(?:不|不要|不能|不可|不可以|不得|不准|不许|不允许|别|勿|禁止|严禁|避免)\s*"
    r"(?:你\s*)?(?:(?:再|擅自)\s*)?[「“\"']?"
)
# Check the whole message first so “禁止你直接手写” cannot match again at “直接手写”.
DIRECT_PERMISSION = re.compile(
    rf"(?!.*{NEGATED_PREFIX}{DIRECT_REQUEST}).*{DIRECT_REQUEST}",
    re.IGNORECASE | re.DOTALL,
)
DEFAULT_LIMIT = 30
ALLOW = {"decision": "allow"}


def as_dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def load_config() -> dict:
    try:
        path = Path.home() / ".dev-harness" / "local-config.json"
        return as_dict(json.loads(path.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, RuntimeError):
        return {}


def codex_available(config: dict) -> bool:
    binary = as_dict(config.get("codex")).get("binary")
    if isinstance(binary, str) and binary.strip():
        if shutil.which(os.path.expanduser(binary.strip())):
            return True
    names = ("codex", "codex.cmd", "codex.exe", "codex.bat") if os.name == "nt" else ("codex",)
    return any(shutil.which(name) for name in names)


def normalize(path: str, cwd: str = "") -> str:
    """Keep the original case for file checks, including on case-sensitive hosts."""
    path = os.path.expanduser(path.replace("\\", "/")).replace("\\", "/")
    if not path.startswith("/") and path[1:3] != ":/":
        base = cwd if isinstance(cwd, str) and cwd else os.getcwd()
        path = posixpath.join(base.replace("\\", "/"), path)
    return posixpath.normpath(path)


def exempt_path(path: str, config: dict, env: Mapping[str, str]) -> bool:
    if "/scratch/" in path:
        return False
    if any(part in path for part in (
        "/work-vault/", "/.dev-harness/", "/.codex/", "/.claude/", "/.gemini/config/", "/.agents/",
    )):
        return True
    if path.endswith("/.gemini/gemini.md") or (
        "/.gemini/antigravity/brain/" in path and path.endswith(".md")
    ):
        return True

    projects = config.get("vaultProjectsDirs")
    roots = [
        config.get("vaultRoot"), config.get("billingDir"),
        env.get("DEV_HARNESS_VAULT_ROOT"), env.get("DEV_HARNESS_BILLING_DIR"),
    ]
    if isinstance(projects, list):
        roots.extend(projects)
    roots.extend(env.get("DEV_HARNESS_VAULT_PROJECTS", "").split(os.pathsep))
    return any(
        path.startswith(normalize(root.strip()).lower().rstrip("/") + "/")
        for root in roots if isinstance(root, str) and root.strip()
    )


def lines(value) -> int:
    return len(value.splitlines()) if isinstance(value, str) else 0


def changed_lines(tool: str, args: dict) -> int:
    if tool in WRITE_TOOLS:
        return lines(args.get("Content", args.get("CodeContent")))
    if tool == "edit_file":
        batch, old, new = "Edits", "Target", "Replacement"
    else:
        batch, old, new = "ReplacementChunks", "TargetContent", "ReplacementContent"
    edits = args.get(batch)
    if not isinstance(edits, list) or not edits:
        edits = [args]
    return sum(
        max(lines(edit.get(old)), lines(edit.get(new)))
        for edit in edits if isinstance(edit, dict)
    )


def deny(name: str, cause: str) -> dict:
    return {
        "decision": "deny",
        "reason": (
            f"{name}：{cause}。请先按 /feature-plan 建任务目录写 PLAN.md，"
            "非 Git 目录如 scratch 也先排除敏感文件，再执行 git init && git add -A && git commit -m init。"
            "再调用 scripts/dispatch.py build --separate-tests 派给 Codex 编码，"
            "独立 test 写测试，qa 交 DeepSeek 盲审（默认不加 --pane）。"
            "仅用户明确说 [直写] 或「跳过派单」时才允许直接手写。"
        ),
    }


def decide(
    payload: dict, config: dict, env: Mapping[str, str], *, force_enforce=False, max_lines=None
) -> dict:
    call = as_dict(payload.get("toolCall"))
    tool = str(call.get("name", payload.get("toolName", ""))).lower()
    if tool not in WRITE_TOOLS and tool not in EDIT_TOOLS:
        return ALLOW
    args = as_dict(call.get("args", payload.get("toolInput", payload.get("toolArgs"))))
    for key in ("Path", "TargetFile", "file_path", "path"):
        raw = args.get(key)
        if isinstance(raw, str) and raw.strip() and "\x00" not in raw:
            break
    else:
        return ALLOW

    guard = as_dict(config.get("delegateGuard"))
    if env.get("DEV_HARNESS_ALLOW_DIRECT_WRITE") == "1" or guard.get("enabled") is False:
        return ALLOW
    message = payload.get("lastUserInput")
    if isinstance(message, str) and DIRECT_PERMISSION.match(message):
        return ALLOW
    if not force_enforce and not codex_available(config):
        return ALLOW

    path = normalize(raw, payload.get("cwd"))
    if exempt_path(path.lower(), config, env):
        return ALLOW
    name = posixpath.basename(path)
    suffix = posixpath.splitext(name)[1].lower()
    if name.lower() not in ("dockerfile", "makefile") and suffix not in SOURCE_SUFFIXES:
        return ALLOW

    if tool in WRITE_TOOLS and not os.path.exists(path):
        return deny(name, "新建源码文件")
    if "/scratch/" in path.lower():
        return deny(name, "scratch 目录下源码文件禁止直写")
    if tool in WRITE_TOOLS and not (args.get("Overwrite") or args.get("Append")):
        return ALLOW
    limit = max_lines if max_lines is not None else guard.get("maxDirectLines")
    if type(limit) is not int or limit < 0:
        limit = DEFAULT_LIMIT
    count = changed_lines(tool, args)
    if count > limit:
        return deny(name, f"修改超 {limit} 行（共 {count} 行）")
    return ALLOW


def self_test() -> dict:
    """Exercise the policy without writing files or consulting local settings."""
    new_path = rf"scratch\{os.urandom(8).hex()}.html"
    cases = [
        ("write_file", {"Path": new_path, "Content": "<p>示例</p>"}, "deny"),
        ("edit_file", {"Path": "src/demo.py", "Replacement": "x\n" * 31}, "deny"),
        ("edit_file", {"Path": "src/demo.py", "Target": "x\n" * 30}, "allow"),
        ("write_to_file", {"TargetFile": "notes.md", "CodeContent": "说明"}, "allow"),
    ]
    results = []
    for tool, args, expected in cases:
        payload = {"toolCall": {"name": tool, "args": args}}
        actual = decide(payload, {}, {}, force_enforce=True)["decision"]
        results.append({"tool": tool, "expected": expected, "actual": actual})
    return {"ok": all(r["actual"] == r["expected"] for r in results), "cases": results}


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--force-enforce", action="store_true")
    parser.add_argument("--max-lines", type=int)
    try:
        options = parser.parse_args()
    except SystemExit as exc:
        if exc.code == 0:
            raise
        return {}
    if options.self_test:
        return self_test()
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    if not isinstance(payload, dict):
        return {}
    return decide(
        payload, load_config(), os.environ,
        force_enforce=options.force_enforce, max_lines=options.max_lines,
    )


if __name__ == "__main__":
    try:
        result = main()
    except Exception:
        # A malformed event must not interrupt the host's tool loop.
        result = {}
    output = json.dumps(result, ensure_ascii=False) + "\n"
    sys.stdout.buffer.write(output.encode("utf-8", errors="backslashreplace"))
    if result.get("ok") is False:
        sys.exit(1)
