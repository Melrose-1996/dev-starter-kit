"""Cross-platform split-pane & interactive terminal launcher.

Works cleanly on BOTH:
- Company Windows 10/11: Windows Terminal (`wt.exe` split-pane / new-tab) + PowerShell window fallback
- macOS / Linux: `tmux` horizontal split-pane + macOS `Terminal.app` / `iTerm` + graceful command fallback

Zero third-party dependencies. Never crashes if no GUI/terminal multiplexer is available.
"""

from __future__ import annotations

import base64
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


VALID_BACKENDS = ("auto", "tmux", "wt", "wt-split", "wt-window", "powershell", "macos-terminal", "none")


def _ps_single_quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _encode_powershell_command(script: str) -> str:
    return base64.b64encode(script.encode("utf-16le")).decode("ascii")


def _format_shell_cmd(argv: List[str], *, platform_name: str) -> str:
    if platform_name == "win32":
        return subprocess.list2cmdline(argv)
    return " ".join(shlex.quote(arg) for arg in argv)


def detect_pane_backend(
    *,
    preferred: str = "auto",
    platform_name: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    which_fn: Callable[[str], Optional[str]] = shutil.which,
) -> str:
    """Select the best cross-platform pane backend for Windows, macOS, or Linux."""
    plat = platform_name or sys.platform
    env_map = env if env is not None else dict(os.environ)
    pref = (preferred or "auto").strip().lower()

    if pref == "none":
        return "none"
    if pref in ("tmux", "wt-split", "wt-window", "powershell", "macos-terminal"):
        return pref
    if pref == "wt":
        return "wt-split" if env_map.get("WT_SESSION") else "wt-window"

    # Auto detection
    if plat == "win32":
        if which_fn("wt") or which_fn("wt.exe"):
            return "wt-split" if env_map.get("WT_SESSION") else "wt-window"
        if which_fn("pwsh") or which_fn("powershell") or which_fn("powershell.exe"):
            return "powershell"
        return "none"

    if plat == "darwin":
        if env_map.get("TMUX") and which_fn("tmux"):
            return "tmux"
        if which_fn("osascript"):
            return "macos-terminal"
        if which_fn("tmux"):
            return "tmux-detached"
        return "none"

    # Linux / other POSIX
    if env_map.get("TMUX") and which_fn("tmux"):
        return "tmux"
    if which_fn("tmux"):
        return "tmux-detached"
    return "none"


def build_pane_launch_spec(
    *,
    command_argv: List[str],
    cwd: Path,
    title: str = "Harness Pane",
    preferred_backend: str = "auto",
    keep_open: bool = False,
    platform_name: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    which_fn: Callable[[str], Optional[str]] = shutil.which,
) -> Dict[str, Any]:
    """Build deterministic OS-native split-pane launcher argv without executing it."""
    plat = platform_name or sys.platform
    env_map = env if env is not None else dict(os.environ)
    backend = detect_pane_backend(
        preferred=preferred_backend,
        platform_name=plat,
        env=env_map,
        which_fn=which_fn,
    )
    cwd_str = str(cwd)
    fallback_cmd = _format_shell_cmd(command_argv, platform_name=plat)

    if backend == "none":
        return {
            "backend": "none",
            "launch_argv": [],
            "fallback_command": fallback_cmd,
            "note": "未检测到可用分屏终端，请在新终端标签/分屏手工执行 fallback_command。",
        }

    if backend in ("wt-split", "wt-window"):
        wt_bin = which_fn("wt") or which_fn("wt.exe") or "wt.exe"
        inner_cmd = list(command_argv)
        if keep_open:
            pwsh_bin = which_fn("pwsh") or which_fn("powershell") or "powershell.exe"
            ps_script = f"& {_ps_single_quote(command_argv[0])} " + " ".join(
                _ps_single_quote(a) for a in command_argv[1:]
            )
            inner_cmd = [pwsh_bin, "-NoProfile", "-NoExit", "-Command", ps_script]
        if backend == "wt-split":
            launch_argv = [wt_bin, "-w", "0", "split-pane", "-V", "--title", title, "-d", cwd_str, "--", *inner_cmd]
        else:
            launch_argv = [wt_bin, "new-tab", "--title", title, "-d", cwd_str, "--", *inner_cmd]
        return {
            "backend": backend,
            "launch_argv": launch_argv,
            "fallback_command": fallback_cmd,
            "note": "Windows Terminal 原生分屏/标签页（无需 tmux）。",
        }

    if backend == "powershell":
        pwsh_bin = which_fn("pwsh") or which_fn("powershell") or "powershell.exe"
        inner_script = (
            f"Set-Location -LiteralPath {_ps_single_quote(cwd_str)}; "
            f"$Host.UI.RawUI.WindowTitle = {_ps_single_quote(title)}; "
            f"& {_ps_single_quote(command_argv[0])} "
            + " ".join(_ps_single_quote(a) for a in command_argv[1:])
        )
        encoded_inner = _encode_powershell_command(inner_script)
        child_args = ["-NoProfile"]
        if keep_open:
            child_args.append("-NoExit")
        child_args.extend(["-EncodedCommand", encoded_inner])
        arg_list_ps = ", ".join(_ps_single_quote(a) for a in child_args)
        outer_script = (
            f"Start-Process -FilePath {_ps_single_quote(pwsh_bin)} "
            f"-WorkingDirectory {_ps_single_quote(cwd_str)} "
            f"-ArgumentList @({arg_list_ps})"
        )
        return {
            "backend": "powershell",
            "launch_argv": [pwsh_bin, "-NoProfile", "-EncodedCommand", _encode_powershell_command(outer_script)],
            "fallback_command": fallback_cmd,
            "note": "Windows PowerShell 独立观察窗口（兼容未安装 Windows Terminal 的公司电脑）。",
        }

    if backend == "tmux":
        tmux_bin = which_fn("tmux") or "tmux"
        posix_cmd = _format_shell_cmd(command_argv, platform_name="posix")
        if keep_open:
            posix_cmd = f"{posix_cmd}; echo ''; echo '[Harness] 按 Enter 关闭窗格'; read _"
        return {
            "backend": "tmux",
            "launch_argv": [tmux_bin, "split-window", "-h", "-c", cwd_str, posix_cmd],
            "fallback_command": fallback_cmd,
            "note": "tmux 水平分屏窗格。",
        }

    if backend == "tmux-detached":
        tmux_bin = which_fn("tmux") or "tmux"
        safe_session = "harness-" + "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")[:24]
        posix_cmd = _format_shell_cmd(command_argv, platform_name="posix")
        return {
            "backend": "tmux-detached",
            "launch_argv": [tmux_bin, "new-session", "-d", "-s", safe_session, "-c", cwd_str, posix_cmd],
            "fallback_command": f"tmux attach -t {safe_session}",
            "note": f"已建后台 tmux 会话 `{safe_session}`，执行 `tmux attach -t {safe_session}` 随时接入。",
        }

    if backend == "macos-terminal":
        posix_cmd = f"cd {shlex.quote(cwd_str)} && {_format_shell_cmd(command_argv, platform_name='posix')}"
        escaped = posix_cmd.replace("\\", "\\\\").replace('"', '\\"')
        term_prog = env_map.get("TERM_PROGRAM", "")
        if term_prog == "iTerm.app":
            apple_script = (
                'tell application "iTerm"\n'
                "  activate\n"
                "  create window with default profile\n"
                f'  tell current session of current window to write text "{escaped}"\n'
                "end tell"
            )
        else:
            apple_script = (
                'tell application "Terminal"\n'
                "  activate\n"
                f'  do script "{escaped}"\n'
                "end tell"
            )
        return {
            "backend": "macos-terminal",
            "launch_argv": ["osascript", "-e", apple_script],
            "fallback_command": fallback_cmd,
            "note": "macOS 独立 Terminal/iTerm 观察窗口。",
        }

    return {
        "backend": "none",
        "launch_argv": [],
        "fallback_command": fallback_cmd,
        "note": "回退为手工命令执行。",
    }


def launch_pane(
    *,
    command_argv: List[str],
    cwd: Path,
    title: str = "Harness Pane",
    preferred_backend: str = "auto",
    keep_open: bool = False,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Launch a split pane or side window, gracefully falling back if unavailable."""
    spec = build_pane_launch_spec(
        command_argv=command_argv,
        cwd=cwd,
        title=title,
        preferred_backend=preferred_backend,
        keep_open=keep_open,
    )
    if dry_run or not spec["launch_argv"]:
        return {
            "launched": False,
            "dry_run": dry_run,
            **spec,
        }
    try:
        proc = subprocess.run(
            spec["launch_argv"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0:
            return {"launched": True, **spec}
        err = proc.stderr.decode("utf-8", errors="replace").strip()[:300]
        return {
            "launched": False,
            "error": err or f"分屏命令退出码 {proc.returncode}",
            **spec,
        }
    except Exception as exc:
        return {
            "launched": False,
            "error": str(exc),
            **spec,
        }


def build_watch_command_argv(
    *,
    kit_root: Path,
    task_dir: Path,
    config_path: Optional[Path] = None,
    until_idle: bool = True,
    python_exe: Optional[str] = None,
) -> List[str]:
    py = python_exe or sys.executable
    dispatch_py = str((kit_root / "scripts" / "dispatch.py").resolve())
    argv = [py, "-B", dispatch_py]
    if config_path:
        argv.extend(["--config", str(config_path)])
    argv.extend(["watch", "--task-dir", str(task_dir.resolve())])
    if until_idle:
        argv.append("--until-idle")
    return argv


def build_interactive_codex_argv(
    *,
    codex_binary: str,
    exec_dir: Path,
    prompt_path: Optional[Path] = None,
    resume_thread_id: str = "",
    model: str = "",
    effort: str = "",
    sandbox: str = "workspace-write",
) -> List[str]:
    """Build native interactive `codex` TUI argv (keeps prompt short for Windows 8191-char limit)."""
    if resume_thread_id:
        argv = [codex_binary, "resume", "--include-non-interactive", resume_thread_id]
        return argv

    argv = [codex_binary, "-C", str(exec_dir), "-s", sandbox, "-a", "on-request"]
    if model:
        argv.extend(["-m", model])
    if effort:
        argv.extend(["-c", f'model_reasoning_effort="{effort}"'])
    if prompt_path is not None:
        argv.append(
            f"请先完整阅读隔离任务书文件 `{prompt_path}` 并严格按其中的 PLAN.md 与工程红线执行实现与 L1 校验。"
        )
    return argv
