"""Cross-platform real-time progress stream (`live.log`) and watch dashboard.

Zero external dependencies: works identically on Windows (CMD/PowerShell/WT),
macOS (Terminal/iTerm/tmux), and Linux without relying on Unix `tail`.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import emit_text, read_utf8_sig, write_json_no_bom


LIVE_LOG_FILENAME = "live.log"
LIVE_STATUS_FILENAME = "live-status.json"


def _clock() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _single_line(text: str, limit: int = 160) -> str:
    compact = " ".join(text.replace("\r", " ").replace("\n", " ").split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


class LiveLog:
    """Append-only real-time progress logger for a task's `runs/live.log`."""

    def __init__(
        self,
        runs_dir: Path,
        *,
        stage: str,
        provider: str,
        model: str = "",
        echo_stderr: bool = True,
    ) -> None:
        self.runs_dir = runs_dir
        self.log_path = runs_dir / LIVE_LOG_FILENAME
        self.status_path = runs_dir / LIVE_STATUS_FILENAME
        self.stage = stage
        self.provider = provider
        self.model = model
        self.echo_stderr = echo_stderr
        self.started_mono = time.monotonic()
        self.started_at = datetime.now().astimezone().isoformat(timespec="seconds")
        self.thread_id = ""
        self.last_event = ""
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self._write_status(active=True)

    def _write_status(self, *, active: bool, extra: Optional[Dict[str, Any]] = None) -> None:
        payload: Dict[str, Any] = {
            "active": active,
            "stage": self.stage,
            "provider": self.provider,
            "model": self.model,
            "pid": os.getpid(),
            "thread_id": self.thread_id,
            "started_at": self.started_at,
            "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "elapsed_sec": round(time.monotonic() - self.started_mono, 1),
            "last_event": self.last_event,
        }
        if extra:
            payload.update(extra)
        try:
            write_json_no_bom(self.status_path, payload)
        except OSError:
            pass

    def emit(self, tag: str, message: str) -> None:
        clean = message.rstrip("\r\n")
        if not clean:
            return
        line = f"[{_clock()}] [{tag}] {clean}"
        self.last_event = line
        try:
            with self.log_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(line + "\n")
                fh.flush()
        except OSError:
            pass
        if self.echo_stderr:
            emit_text(line, err=True)
        self._write_status(active=True)

    def set_thread_id(self, thread_id: str) -> None:
        if thread_id and thread_id != self.thread_id:
            self.thread_id = thread_id
            self.emit("codex|会话", f"thread_id={thread_id}（可用 dispatch.py steer / attach 随时介入）")

    def close(self, *, status: str = "done", note: str = "") -> None:
        elapsed = round(time.monotonic() - self.started_mono, 1)
        summary = f"阶段 {self.stage} 结束：{status}（耗时 {elapsed}s）"
        if note:
            summary += f" — {note}"
        self.emit(self.provider, summary)
        self._write_status(active=False, extra={"final_status": status})


def format_codex_event(event: Dict[str, Any]) -> Optional[tuple[str, str]]:
    """Map one official `codex exec --json` event object into `(tag, message)`."""
    ev_type = str(event.get("type", ""))
    if ev_type == "thread.started":
        tid = str(event.get("thread_id", "") or "").strip()
        if tid:
            return ("codex|会话", f"已启动 thread_id={tid}")
        return None
    if ev_type == "turn.started":
        return ("codex|轮次", "开始思考与执行...")
    if ev_type == "turn.completed":
        usage = event.get("usage")
        if isinstance(usage, dict):
            inp = int(usage.get("input_tokens", 0) or 0)
            cached = int(usage.get("cached_input_tokens", 0) or 0)
            out = int(usage.get("output_tokens", 0) or 0)
            reason = int(usage.get("reasoning_output_tokens", 0) or 0)
            return (
                "codex|用量",
                f"本轮完成 in={inp:,} (cache={cached:,}) out={out:,} reasoning={reason:,}",
            )
        return ("codex|轮次", "本轮完成")
    if ev_type in ("error", "turn.failed"):
        msg = event.get("message") or event.get("error")
        if isinstance(msg, dict):
            msg = msg.get("message") or json.dumps(msg, ensure_ascii=False)
        return ("codex|错误", _single_line(str(msg or "未知错误"), 200))

    item = event.get("item")
    if not isinstance(item, dict):
        return None
    item_type = str(item.get("type", ""))

    if ev_type == "item.completed" and item_type in ("agent_message", "message"):
        text = str(item.get("text", "") or "").strip()
        if text:
            return ("codex|说明", _single_line(text, 180))
    elif ev_type == "item.completed" and item_type == "reasoning":
        text = str(item.get("text", "") or "").strip()
        if text:
            return ("codex|思考", _single_line(text, 160))
    elif item_type == "command_execution":
        cmd_raw = str(item.get("command", "") or "")
        cmd_short = _single_line(cmd_raw, 120)
        if ev_type == "item.started":
            return ("codex|命令", f"运行: {cmd_short}")
        if ev_type == "item.completed":
            rc = item.get("exit_code")
            return ("codex|命令", f"完成(exit={rc}): {cmd_short}")
    elif item_type == "file_change":
        changes = item.get("changes")
        if isinstance(changes, list) and changes:
            parts: List[str] = []
            for ch in changes[:6]:
                if isinstance(ch, dict):
                    kind = str(ch.get("kind", "mod"))
                    raw_path = str(ch.get("path", ""))
                    short_name = Path(raw_path).name if raw_path else "?"
                    parts.append(f"{kind}:{short_name}")
            prefix = "正在写入" if ev_type == "item.started" else "已更新"
            return ("codex|文件", f"{prefix} {', '.join(parts)}")
    elif ev_type == "item.started" and item_type == "mcp_tool_call":
        server = str(item.get("server", ""))
        tool = str(item.get("tool", ""))
        return ("codex|工具", f"调用 {server}.{tool}")

    return None


class DeepSeekStreamRelay:
    """Buffers SSE token deltas into readable live.log progress lines."""

    def __init__(self, live_log: Optional[LiveLog], *, flush_interval_sec: float = 1.2) -> None:
        self.live_log = live_log
        self.flush_interval_sec = flush_interval_sec
        self._channel = ""
        self._buf = ""
        self._last_flush = time.monotonic()
        self._reasoning_chars = 0
        self._content_chars = 0

    def feed(self, channel: str, chunk: str) -> None:
        if not chunk:
            return
        if channel == "reasoning":
            self._reasoning_chars += len(chunk)
        else:
            self._content_chars += len(chunk)

        if self.live_log is None:
            return

        if self._channel and self._channel != channel:
            self.flush()
        self._channel = channel
        self._buf += chunk

        while "\n" in self._buf:
            head, self._buf = self._buf.split("\n", 1)
            self._emit_line(channel, head)
            self._last_flush = time.monotonic()

        now = time.monotonic()
        if len(self._buf) >= 120 or (self._buf and now - self._last_flush >= self.flush_interval_sec):
            self._emit_line(channel, self._buf)
            self._buf = ""
            self._last_flush = now

    def _emit_line(self, channel: str, text: str) -> None:
        if self.live_log is None:
            return
        cleaned = _single_line(text, 180)
        if not cleaned:
            return
        tag = "deepseek|思考" if channel == "reasoning" else "deepseek|输出"
        self.live_log.emit(tag, cleaned)

    def flush(self) -> None:
        if self._buf and self._channel:
            self._emit_line(self._channel, self._buf)
        self._buf = ""
        self._last_flush = time.monotonic()


def read_live_tail(task_dir: Path, max_lines: int = 20) -> List[str]:
    log_path = task_dir / "runs" / LIVE_LOG_FILENAME
    if not log_path.is_file():
        return []
    lines = read_utf8_sig(log_path).splitlines()
    return lines[-max_lines:]


def read_live_status(task_dir: Path) -> Dict[str, Any]:
    status_path = task_dir / "runs" / LIVE_STATUS_FILENAME
    if not status_path.is_file():
        return {}
    try:
        data = json.loads(read_utf8_sig(status_path))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def watch_task_stream(
    task_dir: Path,
    *,
    poll_interval: float = 0.25,
    until_idle: bool = False,
    from_start: bool = False,
    max_seconds: float = 0.0,
) -> int:
    """Cross-platform live tail viewer for `<task_dir>/runs/live.log`."""
    task_dir = task_dir.resolve()
    runs_dir = task_dir / "runs"
    log_path = runs_dir / LIVE_LOG_FILENAME
    state_path = task_dir / "state.json"

    header = [
        "=" * 72,
        f"Harness 实时进度看板 | 任务: {task_dir.name}",
        f"目录: {task_dir}",
        "快捷键: Ctrl+C 退出观察（不影响后台执行）",
    ]
    if state_path.is_file():
        try:
            st = json.loads(read_utf8_sig(state_path))
            tid = st.get("codex_thread_id") or ""
            wt = st.get("worktree_path") or "(主工作区)"
            header.append(f"状态: {st.get('status', '?')} | 分支: {st.get('branch', '-')} | Worktree: {wt}")
            if tid:
                header.append(f"Codex 会话: {tid}（随时可用 dispatch.py steer / attach 干预）")
        except Exception:
            pass
    header.append("=" * 72)
    emit_text("\n".join(header))

    offset = 0
    if log_path.is_file():
        raw = log_path.read_bytes()
        if from_start:
            text = raw.decode("utf-8", errors="replace")
            if text.strip():
                emit_text(text.rstrip("\n"))
        else:
            lines = raw.decode("utf-8", errors="replace").splitlines()
            if lines:
                emit_text("\n".join(lines[-25:]))
        offset = len(raw)
    else:
        emit_text(f"[{_clock()}] [watch] 等待任务输出 {log_path.name} ...")

    started = time.monotonic()
    idle_ticks = 0
    seen_active = False

    try:
        while True:
            if log_path.is_file():
                size = log_path.stat().st_size
                if size < offset:
                    offset = 0
                if size > offset:
                    with log_path.open("rb") as fh:
                        fh.seek(offset)
                        chunk = fh.read()
                        offset = fh.tell()
                    decoded = chunk.decode("utf-8", errors="replace").rstrip("\r\n")
                    if decoded:
                        emit_text(decoded)

            live_st = read_live_status(task_dir)
            is_active = bool(live_st.get("active"))
            if is_active:
                seen_active = True
                idle_ticks = 0
            else:
                idle_ticks += 1

            if until_idle and (seen_active or live_st) and not is_active and idle_ticks >= 3:
                emit_text(f"[{_clock()}] [watch] 当前阶段已结束（final_status={live_st.get('final_status', 'done')}），自动退出观察。")
                return 0

            if max_seconds > 0 and (time.monotonic() - started) >= max_seconds:
                return 0

            time.sleep(poll_interval)
    except KeyboardInterrupt:
        emit_text(f"\n[{_clock()}] [watch] 已退出实时观察（后台任务不受影响）。")
        return 0
