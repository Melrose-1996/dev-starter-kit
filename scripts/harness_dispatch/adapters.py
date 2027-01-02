"""Provider adapters: Codex CLI subprocess, DeepSeek HTTP API, Antigravity probe.

Design lineage: isolated provider adapter abstraction (Codex CLI & HTTP API).
Security invariants:
- CodexAdapter NEVER reads or forwards `~/.codex/auth.json`; it strictly invokes
  the official local `codex exec --json` binary via subprocess.
- DeepSeekAdapter uses Python stdlib `urllib.request` with optional proxy support
  and verifies actual billing delta via `GET /user/balance` before/after calls.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .config import DEEPSEEK_REASONING_EFFORTS, HarnessConfig, read_utf8_sig
from .live import DeepSeekStreamRelay, LiveLog, format_codex_event


ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


@dataclass
class TokenMetrics:
    input_total: int = 0
    input_cache_hit: int = 0
    input_cache_miss: int = 0
    output: int = 0
    reasoning_output: int = 0

    def to_dict(self) -> Dict[str, int]:
        data = {
            "input_total": self.input_total,
            "input_cache_hit": self.input_cache_hit,
            "input_cache_miss": self.input_cache_miss,
            "output": self.output,
        }
        if self.reasoning_output > 0:
            data["reasoning_output"] = self.reasoning_output
        return data


@dataclass
class CostMetrics:
    status: str  # known | estimated | subscription_allocated | unavailable
    currency: str = ""
    amount: Optional[float] = None
    method: str = ""
    balance_before: Optional[float] = None
    balance_after: Optional[float] = None
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"status": self.status}
        if self.currency:
            out["currency"] = self.currency
        if self.amount is not None:
            out["amount"] = round(self.amount, 6)
        if self.method:
            out["method"] = self.method
        if self.balance_before is not None:
            out["balance_before"] = round(self.balance_before, 6)
        if self.balance_after is not None:
            out["balance_after"] = round(self.balance_after, 6)
        if self.note:
            out["note"] = self.note
        return out


@dataclass
class ProviderResult:
    ok: bool
    provider: str
    model: str
    billing_mode: str
    output_text: str
    tokens: TokenMetrics = field(default_factory=TokenMetrics)
    cost: CostMetrics = field(default_factory=lambda: CostMetrics(status="unavailable"))
    duration_ms: int = 0
    exit_code: int = 0
    error: str = ""
    command_preview: List[str] = field(default_factory=list)
    thread_id: str = ""


def resolve_binary(binary_name: str) -> Optional[str]:
    """Cross-platform binary lookup (handles Windows .cmd/.exe wrappers)."""
    if not binary_name:
        return None
    if "/" in binary_name or "\\" in binary_name or binary_name.startswith("~"):
        direct = os.path.expanduser(binary_name)
        if os.path.isfile(direct) and (os.name == "nt" or os.access(direct, os.X_OK)):
            return direct
        if os.name != "nt":
            return None
        binary_name = direct
    found = shutil.which(binary_name)
    if found:
        return found
    if os.name == "nt":
        for ext in (".cmd", ".exe", ".bat"):
            alt = shutil.which(binary_name + ext)
            if alt:
                return alt
    return None


def parse_codex_jsonl_full(jsonl_text: str) -> Tuple[TokenMetrics, str, List[str], str]:
    """Parse `codex exec --json` JSONL output, returning usage, last message, errors, and thread_id."""
    metrics = TokenMetrics()
    last_message = ""
    errors: List[str] = []
    thread_id = ""

    for raw_line in jsonl_text.splitlines():
        line = raw_line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue

        ev_type = str(event.get("type", ""))
        if ev_type == "thread.started":
            tid = str(event.get("thread_id", "") or "").strip()
            if tid:
                thread_id = tid
        elif ev_type == "turn.completed":
            usage = event.get("usage")
            if isinstance(usage, dict):
                inp = int(usage.get("input_tokens", 0) or 0)
                cached = int(usage.get("cached_input_tokens", 0) or 0)
                out = int(usage.get("output_tokens", 0) or 0)
                reasoning = int(usage.get("reasoning_output_tokens", 0) or 0)
                metrics.input_total += inp
                metrics.input_cache_hit += cached
                metrics.input_cache_miss += max(0, inp - cached)
                metrics.output += out
                metrics.reasoning_output += reasoning
        elif ev_type == "item.completed":
            item = event.get("item")
            if isinstance(item, dict) and item.get("type") in ("agent_message", "message"):
                text = item.get("text")
                if isinstance(text, str) and text.strip():
                    last_message = text.strip()
        elif ev_type in ("error", "turn.failed"):
            msg = event.get("message") or event.get("error")
            if isinstance(msg, dict):
                msg = msg.get("message") or json.dumps(msg, ensure_ascii=False)
            if msg:
                errors.append(str(msg))

    return metrics, last_message, errors, thread_id


def parse_codex_jsonl_events(jsonl_text: str) -> Tuple[TokenMetrics, str, List[str]]:
    """Backward-compatible wrapper returning `(TokenMetrics, last_message, errors)`."""
    metrics, last_message, errors, _ = parse_codex_jsonl_full(jsonl_text)
    return metrics, last_message, errors


class CodexAdapter:
    """Invoke official local `codex exec --json` via streaming subprocess (never touches auth files)."""

    def __init__(self, config: HarnessConfig) -> None:
        self.config = config

    def run(
        self,
        *,
        prompt_text: str,
        repo_dir: Path,
        events_log_path: Path,
        last_message_path: Path,
        model: str = "",
        effort: str = "",
        sandbox: str = "workspace-write",
        resume_thread_id: str = "",
        live_log: Optional[LiveLog] = None,
        on_thread_id: Optional[Callable[[str], None]] = None,
        dry_run: bool = False,
    ) -> ProviderResult:
        chosen_model = model or self.config.codex_model
        chosen_effort = effort or self.config.codex_effort
        binary = resolve_binary(self.config.codex_binary) or self.config.codex_binary

        extra_has_effort = any(
            arg == "--effort" or arg.startswith("--effort=") for arg in self.config.codex_extra_args
        )
        if resume_thread_id:
            cmd: List[str] = [
                binary,
                "exec",
                "resume",
                "--json",
                "-o",
                str(last_message_path),
            ]
            if chosen_model:
                cmd.extend(["--model", chosen_model])
            if chosen_effort and not extra_has_effort:
                cmd.extend(["--effort", chosen_effort])
            extra_has_sandbox = any(
                "sandbox_mode" in arg
                or arg in ("-s", "--sandbox", "--dangerously-bypass-approvals-and-sandbox")
                or arg.startswith("--sandbox=")
                for arg in self.config.codex_extra_args
            )
            if sandbox and not extra_has_sandbox:
                cmd.extend(["-c", f'sandbox_mode="{sandbox}"'])
            extra_has_approval = any(
                "approval_policy" in arg or arg in ("--approvals-reviewer", "--approve-for-me")
                for arg in self.config.codex_extra_args
            )
            if not extra_has_approval:
                cmd.extend(["-c", 'approval_policy="never"'])
            cmd.extend(self.config.codex_extra_args)
            cmd.extend([resume_thread_id, "-"])
        else:
            cmd = [
                binary,
                "exec",
                "--json",
                "--cd",
                str(repo_dir),
                "--output-last-message",
                str(last_message_path),
            ]
            if chosen_model:
                cmd.extend(["--model", chosen_model])
            if chosen_effort and not extra_has_effort:
                cmd.extend(["--effort", chosen_effort])
            extra_has_sandbox = any(
                arg in ("-s", "--sandbox", "--dangerously-bypass-approvals-and-sandbox")
                or arg.startswith("--sandbox=")
                for arg in self.config.codex_extra_args
            )
            if sandbox and not extra_has_sandbox:
                cmd.extend(["--sandbox", sandbox])
            extra_has_approval = any(
                "approval_policy" in arg or arg in ("--approvals-reviewer", "--approve-for-me")
                for arg in self.config.codex_extra_args
            )
            if not extra_has_approval:
                cmd.extend(["--config", 'approval_policy="never"'])
            cmd.extend(self.config.codex_extra_args)
            # Pass prompt over stdin (`-`) to avoid Windows 8191-char command line limits
            cmd.append("-")

        if dry_run:
            return ProviderResult(
                ok=True,
                provider="codex",
                model=chosen_model or "codex-default",
                billing_mode="subscription_usd_100",
                output_text="[DRY-RUN] 未实际调用 codex exec。",
                cost=CostMetrics(
                    status="subscription_allocated",
                    currency="USD",
                    method="dry_run",
                    note="Codex $100 月费订阅（干跑未消费额度）",
                ),
                command_preview=cmd,
                thread_id=resume_thread_id,
            )

        if not resolve_binary(self.config.codex_binary):
            return ProviderResult(
                ok=False,
                provider="codex",
                model=chosen_model or "codex-default",
                billing_mode="subscription_usd_100",
                output_text="",
                exit_code=127,
                error=f"未找到 Codex CLI 可执行文件：{self.config.codex_binary}（请先安装并登录官方 codex）",
                command_preview=cmd,
                thread_id=resume_thread_id,
            )

        env = os.environ.copy()
        if self.config.proxy:
            env.setdefault("HTTPS_PROXY", self.config.proxy)
            env.setdefault("HTTP_PROXY", self.config.proxy)

        events_log_path.parent.mkdir(parents=True, exist_ok=True)
        started = time.monotonic()
        timed_out = False
        captured_thread_id = resume_thread_id
        stdout_lines: List[str] = []
        stderr_chunks: List[bytes] = []

        if live_log is not None:
            mode_label = f"续聊干预 ({resume_thread_id})" if resume_thread_id else "全新隔离会话"
            live_log.emit(
                "codex|启动",
                f"{mode_label} | model={chosen_model or 'default'} effort={chosen_effort or 'default'} cwd={repo_dir}",
            )

        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(repo_dir),
                env=env,
            )
        except OSError as exc:
            return ProviderResult(
                ok=False,
                provider="codex",
                model=chosen_model or "codex-default",
                billing_mode="subscription_usd_100",
                output_text="",
                duration_ms=int((time.monotonic() - started) * 1000),
                exit_code=1,
                error=f"启动 Codex 子进程失败：{exc}",
                command_preview=cmd,
                thread_id=captured_thread_id,
            )

        def _write_stdin() -> None:
            if proc.stdin is None:
                return
            try:
                proc.stdin.write(prompt_text.encode("utf-8"))
                proc.stdin.flush()
            except OSError:
                pass
            finally:
                try:
                    proc.stdin.close()
                except OSError:
                    pass

        def _drain_stderr() -> None:
            if proc.stderr is None:
                return
            try:
                while True:
                    chunk = proc.stderr.read(4096)
                    if not chunk:
                        break
                    stderr_chunks.append(chunk)
            except OSError:
                pass

        def _on_timeout() -> None:
            nonlocal timed_out
            timed_out = True
            try:
                proc.terminate()
            except OSError:
                pass
            time.sleep(1.0)
            if proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    pass

        t_in = threading.Thread(target=_write_stdin, daemon=True)
        t_err = threading.Thread(target=_drain_stderr, daemon=True)
        timer = threading.Timer(self.config.codex_timeout_sec, _on_timeout)
        t_in.start()
        t_err.start()
        timer.start()

        try:
            with events_log_path.open("w", encoding="utf-8", newline="\n") as log_fh:
                if proc.stdout is not None:
                    for raw_bytes in iter(proc.stdout.readline, b""):
                        line = raw_bytes.decode("utf-8", errors="replace")
                        stdout_lines.append(line)
                        log_fh.write(line)
                        log_fh.flush()

                        stripped = line.strip()
                        if stripped.startswith("{"):
                            try:
                                ev = json.loads(stripped)
                            except json.JSONDecodeError:
                                ev = None
                            if isinstance(ev, dict):
                                if ev.get("type") == "thread.started":
                                    tid = str(ev.get("thread_id", "") or "").strip()
                                    if tid:
                                        captured_thread_id = tid
                                        if on_thread_id is not None:
                                            try:
                                                on_thread_id(tid)
                                            except Exception:
                                                pass
                                        if live_log is not None:
                                            live_log.set_thread_id(tid)
                                elif live_log is not None:
                                    formatted = format_codex_event(ev)
                                    if formatted is not None:
                                        live_log.emit(formatted[0], formatted[1])
            proc.wait()
        except KeyboardInterrupt:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except OSError:
                    pass
            if live_log is not None:
                live_log.emit("codex|中断", "收到人工 Ctrl+C 中断信号，已保留当前工作区改动与会话 ID。")
            raise
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            t_in.join(timeout=2)
            t_err.join(timeout=2)
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()

        duration_ms = int((time.monotonic() - started) * 1000)
        stdout_text = "".join(stdout_lines)
        stderr_text = b"".join(stderr_chunks).decode("utf-8", errors="replace")

        if stderr_text.strip():
            with events_log_path.open("a", encoding="utf-8", newline="\n") as log_fh:
                log_fh.write("\n# --- STDERR ---\n" + stderr_text)

        if timed_out:
            return ProviderResult(
                ok=False,
                provider="codex",
                model=chosen_model or "codex-default",
                billing_mode="subscription_usd_100",
                output_text="",
                duration_ms=duration_ms,
                exit_code=124,
                error=f"Codex exec 超时（>{self.config.codex_timeout_sec}s）",
                command_preview=cmd,
                thread_id=captured_thread_id,
            )

        tokens, jsonl_msg, event_errors, parsed_tid = parse_codex_jsonl_full(stdout_text)
        if parsed_tid:
            captured_thread_id = parsed_tid
        output_text = jsonl_msg
        if last_message_path.is_file():
            file_msg = read_utf8_sig(last_message_path).strip()
            if file_msg:
                output_text = file_msg

        ok = proc.returncode == 0
        error_msg = ""
        if not ok:
            detail = "; ".join(event_errors) if event_errors else stderr_text.strip()[-600:]
            error_msg = f"codex exec 退出码 {proc.returncode}: {detail}".strip()

        return ProviderResult(
            ok=ok,
            provider="codex",
            model=chosen_model or "codex-default",
            billing_mode="subscription_usd_100",
            output_text=output_text,
            tokens=tokens,
            cost=CostMetrics(
                status="subscription_allocated",
                currency="USD",
                method="monthly_subscription_token_share",
                note="归属 Codex 月度订阅（按 Token 占比分摊核销）",
            ),
            duration_ms=duration_ms,
            exit_code=proc.returncode,
            error=error_msg,
            command_preview=cmd,
            thread_id=captured_thread_id,
        )

    def probe_health(self) -> Tuple[Optional[Dict[str, Any]], str]:
        """Probe official local `codex --version` and `codex login status` (never touches auth.json)."""
        binary = resolve_binary(self.config.codex_binary)
        if not binary:
            return None, f"未找到 Codex CLI 可执行文件：{self.config.codex_binary}"

        try:
            ver_proc = subprocess.run(
                [binary, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=15,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None, "codex --version 执行超时（>15s）"
        except OSError as exc:
            return None, f"启动 codex --version 失败：{exc}"

        ver_out = ANSI_RE.sub("", ver_proc.stdout.decode("utf-8", errors="replace")).strip()
        ver_err = ANSI_RE.sub("", ver_proc.stderr.decode("utf-8", errors="replace")).strip()
        if ver_proc.returncode != 0:
            detail = (ver_err or ver_out)[-300:]
            return None, f"codex --version 返回非零退出码 {ver_proc.returncode}" + (f": {detail}" if detail else "")

        version_line = next((ln.strip() for ln in ver_out.splitlines() if ln.strip()), "")

        logged_in = False
        login_status = ""
        try:
            login_proc = subprocess.run(
                [binary, "login", "status"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=15,
                check=False,
            )
            l_out = ANSI_RE.sub("", login_proc.stdout.decode("utf-8", errors="replace")).strip()
            l_err = ANSI_RE.sub("", login_proc.stderr.decode("utf-8", errors="replace")).strip()
            combined = l_out or l_err
            login_status = next((ln.strip() for ln in combined.splitlines() if ln.strip()), "")
            logged_in = login_proc.returncode == 0 and ("not logged in" not in combined.lower())
        except subprocess.TimeoutExpired:
            login_status = "codex login status 超时（>15s）"
        except OSError as exc:
            login_status = f"执行 codex login status 失败：{exc}"

        return {
            "version": version_line or "(unknown)",
            "logged_in": logged_in,
            "login_status": login_status or ("Logged in" if logged_in else "未登录（请运行 codex login）"),
        }, ""


class DeepSeekAdapter:
    """Zero-dependency HTTP client for DeepSeek API with balance-delta verification."""

    def __init__(self, config: HarnessConfig) -> None:
        self.config = config

    def _build_opener(self, url: str) -> urllib.request.OpenerDirector:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        if host in ("127.0.0.1", "localhost", "::1"):
            return urllib.request.build_opener(urllib.request.ProxyHandler({}))
        handlers: List[Any] = []
        if self.config.proxy:
            handlers.append(
                urllib.request.ProxyHandler({"http": self.config.proxy, "https": self.config.proxy})
            )
        return urllib.request.build_opener(*handlers)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.config.deepseek_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def query_balance_detailed(self) -> Tuple[Optional[Dict[str, Any]], str]:
        """Call `GET /user/balance` and return `(balance_info, error_detail)`."""
        if not self.config.deepseek_api_key:
            return (
                None,
                f"未检测到 DeepSeek API Key（请设置环境变量 {self.config.deepseek_api_key_env} 或写入 local-config.json）",
            )
        url = f"{self.config.deepseek_base_url}/user/balance"
        req = urllib.request.Request(url, headers=self._headers(), method="GET")
        opener = self._build_opener(url)
        try:
            with opener.open(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace").strip()[:300]
            return None, f"DeepSeek 余额接口 HTTP {exc.code}" + (f": {err_body}" if err_body else "")
        except Exception as exc:
            return None, f"DeepSeek 余额接口请求异常：{exc}"

        infos = body.get("balance_infos") if isinstance(body, dict) else None
        if not isinstance(infos, list) or not infos:
            return None, "DeepSeek 余额响应缺少有效 balance_infos 字段"
        # Prefer CNY if present, otherwise first entry
        chosen = infos[0]
        for item in infos:
            if isinstance(item, dict) and str(item.get("currency", "")).upper() == "CNY":
                chosen = item
                break
        if not isinstance(chosen, dict):
            return None, "DeepSeek 余额响应条目格式异常"
        try:
            return (
                {
                    "is_available": bool(body.get("is_available", True)),
                    "currency": str(chosen.get("currency", "CNY")).upper(),
                    "total_balance": float(chosen.get("total_balance", 0.0)),
                    "granted_balance": float(chosen.get("granted_balance", 0.0)),
                    "topped_up_balance": float(chosen.get("topped_up_balance", 0.0)),
                },
                "",
            )
        except (TypeError, ValueError):
            return None, "DeepSeek 余额响应金额字段解析失败"

    def query_balance(self) -> Optional[Dict[str, Any]]:
        """Call `GET /user/balance` and return primary currency balance info."""
        return self.query_balance_detailed()[0]

    def _estimate_cost(self, model: str, tokens: TokenMetrics) -> Optional[Tuple[str, float]]:
        table = self.config.deepseek_pricing_cny_per_m.get(model)
        if not isinstance(table, dict):
            return None
        try:
            hit_rate = float(table.get("cache_hit", 0.0))
            miss_rate = float(table.get("cache_miss", 0.0))
            out_rate = float(table.get("output", 0.0))
        except (TypeError, ValueError):
            return None
        if hit_rate <= 0 and miss_rate <= 0 and out_rate <= 0:
            return None
        total = (
            tokens.input_cache_hit * hit_rate
            + tokens.input_cache_miss * miss_rate
            + tokens.output * out_rate
        ) / 1_000_000.0
        return ("CNY", total)

    @staticmethod
    def _read_completion(resp: Any, live_log: Optional[LiveLog]) -> Tuple[str, str, Dict[str, Any]]:
        finish_reason = ""
        usage: Dict[str, Any] = {}
        ctype = str(resp.headers.get("Content-Type", "")).lower()
        if "text/event-stream" in ctype:
            relay = DeepSeekStreamRelay(live_log)
            content_parts: List[str] = []
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                if not isinstance(chunk, dict):
                    continue
                if isinstance(chunk.get("usage"), dict):
                    usage = chunk["usage"]
                choices = chunk.get("choices")
                if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                    finish_reason = choices[0].get("finish_reason") or finish_reason
                    delta = choices[0].get("delta")
                    if isinstance(delta, dict):
                        r_part = delta.get("reasoning_content")
                        if isinstance(r_part, str) and r_part:
                            relay.feed("reasoning", r_part)
                        c_part = delta.get("content")
                        if isinstance(c_part, str) and c_part:
                            content_parts.append(c_part)
                            relay.feed("content", c_part)
            relay.flush()
            content = "".join(content_parts).strip()
        else:
            resp_body = json.loads(resp.read().decode("utf-8", errors="replace"))
            choices = resp_body.get("choices") if isinstance(resp_body, dict) else []
            choice = choices[0] if choices and isinstance(choices[0], dict) else {}
            finish_reason = choice.get("finish_reason") or ""
            message = choice.get("message") or {}
            content = str(message.get("content") or "").strip()
            if isinstance(resp_body, dict) and isinstance(resp_body.get("usage"), dict):
                usage = resp_body["usage"]
            if live_log is not None and content:
                live_log.emit("deepseek|输出", content.splitlines()[0][:160])
        return content, finish_reason, usage

    def chat_completion(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str = "",
        temperature: Optional[float] = None,
        live_log: Optional[LiveLog] = None,
        stream: bool = True,
        dry_run: bool = False,
        max_tokens: Optional[int] = None,
        reasoning_effort: str = "",
        allow_truncation_fallback: bool = True,
    ) -> ProviderResult:
        chosen_model = model or self.config.deepseek_qa_model
        if dry_run:
            return ProviderResult(
                ok=True,
                provider="deepseek",
                model=chosen_model,
                billing_mode="api_payg",
                output_text="[DRY-RUN] 未实际调用 DeepSeek API。",
                cost=CostMetrics(status="known", currency="CNY", amount=0.0, method="dry_run"),
            )

        if not self.config.deepseek_api_key:
            return ProviderResult(
                ok=False,
                provider="deepseek",
                model=chosen_model,
                billing_mode="api_payg",
                output_text="",
                exit_code=2,
                error=f"未检测到 DeepSeek API Key（请设置环境变量 {self.config.deepseek_api_key_env} 或写入 local-config.json）",
            )

        bal_before = self.query_balance()
        use_stream = bool(stream)
        payload: Dict[str, Any] = {
            "model": chosen_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": use_stream,
        }
        if type(max_tokens) is int and max_tokens > 0:
            payload["max_tokens"] = max_tokens
        if reasoning_effort in DEEPSEEK_REASONING_EFFORTS:
            payload["reasoning_effort"] = reasoning_effort
        if use_stream:
            payload["stream_options"] = {"include_usage": True}
        # deepseek-reasoner / v4-pro may ignore or reject temperature; set only for non-reasoning models
        if temperature is not None and not any(
            tok in chosen_model.lower() for tok in ("reasoner", "v4-pro")
        ):
            payload["temperature"] = temperature

        url = f"{self.config.deepseek_base_url}/chat/completions"
        headers = self._headers()
        if use_stream:
            headers["Accept"] = "text/event-stream, application/json"
        opener = self._build_opener(url)
        if live_log is not None:
            live_log.emit("deepseek|启动", f"请求 model={chosen_model} stream={use_stream}")
        started = time.monotonic()
        tokens = TokenMetrics()
        content = error = ""
        exit_code = 0
        # One balance window covers both attempts, even if the retry fails.
        for attempt in range(2):
            req = urllib.request.Request(
                url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers=headers, method="POST",
            )
            try:
                with opener.open(req, timeout=self.config.deepseek_timeout_sec) as resp:
                    content, finish_reason, usage = self._read_completion(resp, live_log)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:500]
                exit_code = exc.code
                error = f"DeepSeek API HTTP {exc.code}: {err_body}"
                break
            except Exception as exc:
                exit_code = 1
                error = f"DeepSeek API 网络请求失败：{exc}"
                break

            inp = int(usage.get("prompt_tokens") or 0)
            hit = int(usage.get("prompt_cache_hit_tokens") or 0)
            details = usage.get("completion_tokens_details")
            reasoning = int(details.get("reasoning_tokens") or 0) if isinstance(details, dict) else 0
            tokens.input_total += inp
            tokens.input_cache_hit += hit
            tokens.input_cache_miss += int(usage.get("prompt_cache_miss_tokens", max(0, inp - hit)) or 0)
            tokens.output += int(usage.get("completion_tokens") or 0)
            tokens.reasoning_output += reasoning
            if content:
                break

            empty = f"DeepSeek 返回空正文（finish_reason={finish_reason or 'unknown'}，reasoning={reasoning}）"
            if (attempt == 0 and allow_truncation_fallback and reasoning_effort != "low"
                    and (finish_reason == "length" or reasoning > 0)):
                payload["reasoning_effort"] = "low"
                payload.setdefault("max_tokens", self.config.deepseek_qa_max_tokens)
                if live_log is not None:
                    live_log.emit("deepseek|重试", f"{empty}，疑似推理截断，自动降至 low 重试 1 次")
                continue
            exit_code = 1
            error = f"{empty}，请调大 max_tokens 或使用 --reasoning-effort low"
            break

        duration_ms = int((time.monotonic() - started) * 1000)
        bal_after = self.query_balance()
        if live_log is not None:
            if error:
                live_log.emit("deepseek|错误", error[:200])
            live_log.emit(
                "deepseek|用量",
                f"完成 in={tokens.input_total:,} (cache={tokens.input_cache_hit:,}) out={tokens.output:,} "
                f"reasoning={tokens.reasoning_output:,} ({duration_ms/1000:.1f}s)",
            )

        # Reconcile actual cost: prefer real balance delta, fall back honestly
        cost: CostMetrics
        if (
            bal_before
            and bal_after
            and bal_before["currency"] == bal_after["currency"]
            and bal_before["total_balance"] >= bal_after["total_balance"]
        ):
            delta = bal_before["total_balance"] - bal_after["total_balance"]
            cost = CostMetrics(
                status="known",
                currency=bal_before["currency"],
                amount=delta,
                method="balance_delta_verified",
                balance_before=bal_before["total_balance"],
                balance_after=bal_after["total_balance"],
            )
        else:
            est = self._estimate_cost(chosen_model, tokens)
            if est:
                cost = CostMetrics(
                    status="estimated",
                    currency=est[0],
                    amount=est[1],
                    method="rate_card_fallback",
                    note="余额接口本次未返回有效差额，按配置单价表估算",
                )
            else:
                cost = CostMetrics(
                    status="unavailable",
                    method="balance_api_unavailable",
                    note="余额接口未返回有效差额且未配置本地单价表，请对照官方月账单",
                )

        return ProviderResult(
            ok=bool(content) and not error,
            provider="deepseek",
            model=chosen_model,
            billing_mode="api_payg",
            output_text=content,
            exit_code=exit_code,
            error=error,
            tokens=tokens,
            cost=cost,
            duration_ms=duration_ms,
        )


class AntigravityProbe:
    """Read-only quota snapshot probe via official `agy usage` CLI."""

    def __init__(self, config: HarnessConfig) -> None:
        self.config = config

    def probe_usage(self) -> Tuple[Optional[Dict[str, Any]], str]:
        """Probe `agy usage` CLI and return `(snapshot, error_detail)`."""
        binary = resolve_binary(self.config.agy_binary)
        if not binary:
            return None, f"未找到 Antigravity CLI 可执行文件：{self.config.agy_binary}"
        try:
            proc = subprocess.run(
                [binary, "usage"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.config.agy_timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None, f"agy usage 执行超时（>{self.config.agy_timeout_sec}s）"
        except OSError as exc:
            return None, f"启动 agy usage 失败：{exc}"
        if proc.returncode != 0:
            err_detail = (
                proc.stderr.decode("utf-8", errors="replace").strip()
                or proc.stdout.decode("utf-8", errors="replace").strip()
            )[-300:]
            return None, f"agy usage 返回非零退出码 {proc.returncode}" + (f": {err_detail}" if err_detail else "")
        raw = (
            ANSI_RE.sub("", proc.stdout.decode("utf-8", errors="replace"))
            .replace("\r\n", "\n")
            .replace("\r", "\n")
        )
        snapshot: Dict[str, Any] = {}
        for line in raw.splitlines():
            clean = line.strip()
            if "Gemini Models" in clean and "Weekly Limit Remaining" in clean:
                m = re.search(r"(\d+)%", clean)
                if m:
                    snapshot["gemini_weekly_remaining_pct"] = int(m.group(1))
            elif "Gemini Models" in clean and "Five Hour Limit Remaining" in clean:
                m = re.search(r"(\d+)%", clean)
                if m:
                    snapshot["gemini_5h_remaining_pct"] = int(m.group(1))
            elif "Claude and GPT models" in clean and "Weekly Limit Remaining" in clean:
                m = re.search(r"(\d+)%", clean)
                if m:
                    snapshot["third_party_weekly_remaining_pct"] = int(m.group(1))
        if not snapshot:
            return None, "agy usage 输出未包含可识别的配额字段"
        return snapshot, ""

    def snapshot_usage(self) -> Optional[Dict[str, Any]]:
        return self.probe_usage()[0]
