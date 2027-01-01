"""Reimbursement-grade AI usage ledger & monthly report exporter.

Design lineage: per-run budget tracking & auditable monthly usage ledger.
Honest cost accounting invariant:
- DeepSeek API: `known` (balance delta verified) or `estimated` (rate card)
- Codex $100 sub: `subscription_allocated` (exact tokens + monthly share)
- Antigravity sub: `unavailable` (honest quota snapshot + task audit trail, NEVER fake 0)
"""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .config import read_utf8_sig, write_utf8_no_bom


LEDGER_FILENAME = "usage-ledger.jsonl"
CURRENCY_SYMBOLS = {"CNY": "¥", "USD": "$"}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def ledger_path(billing_dir: Path) -> Path:
    return billing_dir / LEDGER_FILENAME


def append_ledger_entry(billing_dir: Path, entry: Dict[str, Any]) -> Path:
    """Append one UTF-8 JSONL record to `<billing_dir>/usage-ledger.jsonl`."""
    billing_dir.mkdir(parents=True, exist_ok=True)
    target = ledger_path(billing_dir)
    record = dict(entry)
    record.setdefault("timestamp", now_iso())
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with target.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(line)
    return target


def load_ledger_entries(billing_dir: Path, month: Optional[str] = None) -> List[Dict[str, Any]]:
    """Read ledger entries optionally filtered by `YYYY-MM` prefix."""
    target = ledger_path(billing_dir)
    if not target.is_file():
        return []
    entries: List[Dict[str, Any]] = []
    for raw in read_utf8_sig(target).splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        ts = str(obj.get("timestamp", ""))
        if month and not ts.startswith(month):
            continue
        entries.append(obj)
    return entries


def export_monthly_report(billing_dir: Path, month: str) -> Tuple[Path, Path, Dict[str, Any]]:
    """Generate monthly Markdown reimbursement summary + Excel-safe UTF-8 BOM CSV."""
    entries = load_ledger_entries(billing_dir, month=month)
    reports_dir = billing_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    md_path = reports_dir / f"{month}-报销汇总.md"
    csv_path = reports_dir / f"{month}-明细.csv"

    by_provider: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "calls": 0,
            "input_total": 0,
            "input_cache_hit": 0,
            "output": 0,
            "known": defaultdict(float),
            "estimated_cny": 0.0,
            "billing_modes": set(),
            "first_balance": {},
            "last_balance": {},
        }
    )
    by_repo: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "calls": 0,
            "tasks": set(),
            "codex_tokens": 0,
            "deepseek_tokens": 0,
            "deepseek_cny": 0.0,
            "agy_records": 0,
        }
    )

    total_codex_tokens = 0

    for item in entries:
        provider = str(item.get("provider", "unknown"))
        repo = str(item.get("repo", "unknown"))
        task_slug = str(item.get("task_slug", ""))
        billing_mode = str(item.get("billing_mode", ""))
        tokens = item.get("tokens") if isinstance(item.get("tokens"), dict) else {}
        cost = item.get("cost") if isinstance(item.get("cost"), dict) else {}

        inp = int(tokens.get("input_total", 0) or 0)
        hit = int(tokens.get("input_cache_hit", 0) or 0)
        out = int(tokens.get("output", 0) or 0)
        tok_sum = inp + out

        p = by_provider[provider]
        p["calls"] += 1
        p["input_total"] += inp
        p["input_cache_hit"] += hit
        p["output"] += out
        if billing_mode:
            p["billing_modes"].add(billing_mode)

        status = str(cost.get("status", "unavailable"))
        currency = str(cost.get("currency", "")).upper()
        amount = cost.get("amount")
        amt_val = float(amount) if isinstance(amount, (int, float)) else 0.0

        if status == "known" and currency in CURRENCY_SYMBOLS:
            p["known"][currency] += amt_val
            bal_before = cost.get("balance_before")
            bal_after = cost.get("balance_after")
            if isinstance(bal_before, (int, float)):
                p["first_balance"].setdefault(currency, float(bal_before))
            if isinstance(bal_after, (int, float)):
                p["last_balance"][currency] = float(bal_after)
        elif status == "estimated" and currency == "CNY":
            p["estimated_cny"] += amt_val

        r = by_repo[repo]
        r["calls"] += 1
        if task_slug:
            r["tasks"].add(task_slug)
        if provider == "codex":
            r["codex_tokens"] += tok_sum
            total_codex_tokens += tok_sum
        elif provider == "deepseek":
            r["deepseek_tokens"] += tok_sum
            if status in ("known", "estimated") and currency == "CNY":
                r["deepseek_cny"] += amt_val
        elif provider == "antigravity":
            r["agy_records"] += 1

    ds_prov = by_provider.get("deepseek", {})
    ds_known = ds_prov.get("known", {})
    total_ds_known_cny = ds_known.get("CNY", 0.0)
    total_ds_est_cny = ds_prov.get("estimated_cny", 0.0)
    headlines: List[str] = []
    for currency, symbol in CURRENCY_SYMBOLS.items():
        if currency not in ds_known:
            continue
        subtotal = ds_known[currency]
        first = ds_prov["first_balance"].get(currency)
        last = ds_prov["last_balance"].get(currency)
        headline = f"`{symbol}{subtotal:.4f}`"
        if first is not None and last is not None and first >= last:
            delta = round(first - last, 4)
            if delta > subtotal:
                headline = (
                    f"`{symbol}{delta:.4f}`（按期初→期末余额对账 `{symbol}{first:.2f}→{symbol}{last:.2f}`；"
                    f"单次实时差额累计 `{symbol}{subtotal:.4f}`）"
                )
        headlines.append(headline)
    ds_headline = "、".join(headlines) or "`¥0.0000`"
    if total_ds_est_cny > 0:
        ds_headline += f"（另含单价估算 `¥{total_ds_est_cny:.4f}`）"

    # Build Markdown summary
    lines: List[str] = [
        f"# {month} AI 研发工具使用与费用报销汇总",
        "",
        f"- **统计周期**：`{month}`",
        f"- **生成时间**：`{now_iso()}`",
        f"- **有效记录条数**：`{len(entries)}`",
        f"- **DeepSeek API 实付（已核对余额差额）**：{ds_headline}",
        f"- **Codex 月费订阅累计 Token**：`{total_codex_tokens:,}`（配合当月 USD 100 官方账单核销）",
        "- **Antigravity 订阅说明**：交互式主对话无法逐轮采集精确 Token，按配额快照与任务交付链归档留证（不伪造假数字）。",
        "",
        "## 一、按渠道 / 模型汇总",
        "",
        "| 渠道 | 调用次数 | 输入 Token | 缓存命中 | 输出 Token | 计费模式 | 费用 / 归属说明 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    if by_provider:
        for prov in sorted(by_provider.keys()):
            d = by_provider[prov]
            modes = ", ".join(sorted(d["billing_modes"])) or "-"
            costs: List[str] = []
            for currency, symbol in CURRENCY_SYMBOLS.items():
                if currency not in d["known"]:
                    continue
                amount = d["known"][currency]
                detail = f"实扣 {symbol}{amount:.4f}"
                if amount == 0.0:
                    detail += "（单次低于分位精度或延迟入账，见期末余额对账）"
                first = d["first_balance"].get(currency)
                last = d["last_balance"].get(currency)
                if first is not None and last is not None:
                    detail += f"｜余额 {symbol}{first:.2f}→{symbol}{last:.2f}"
                costs.append(detail.replace("$", "\\$"))
            if d["estimated_cny"] > 0:
                costs.append(f"估算 ¥{d['estimated_cny']:.4f}")
            if costs:
                cost_str = " + ".join(costs)
            elif prov == "codex":
                cost_str = "月费订阅分摊（见账单凭证）"
            elif prov == "antigravity":
                cost_str = "会员配额审计（见任务产出链）"
            else:
                cost_str = "unavailable"
            lines.append(
                f"| {prov} | {d['calls']} | {d['input_total']:,} | {d['input_cache_hit']:,} | "
                f"{d['output']:,} | {modes} | {cost_str} |"
            )
    else:
        lines.append("| （本月暂无记录） | 0 | 0 | 0 | 0 | - | - |")

    lines.extend(
        [
            "",
            "## 二、按业务仓库 / 需求汇总（业务用途举证）",
            "",
            "| 仓库 | 需求数 | 调用次数 | Codex Token（占比） | DeepSeek Token | DeepSeek 费用(CNY) | Antigravity 审计次数 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    if by_repo:
        for repo in sorted(by_repo.keys()):
            r = by_repo[repo]
            pct = (r["codex_tokens"] / total_codex_tokens * 100.0) if total_codex_tokens > 0 else 0.0
            lines.append(
                f"| {repo} | {len(r['tasks'])} | {r['calls']} | {r['codex_tokens']:,} ({pct:.1f}%) | "
                f"{r['deepseek_tokens']:,} | ¥{r['deepseek_cny']:.4f} | {r['agy_records']} |"
            )
    else:
        lines.append("| （本月暂无记录） | 0 | 0 | 0 (0.0%) | 0 | ¥0.0000 | 0 |")

    lines.extend(
        [
            "",
            "## 三、明细附件",
            "",
            f"- 财务抽检明细 CSV：`{csv_path.name}`（UTF-8 with BOM，Windows Excel 双击可直接打开不乱码）",
            f"- 原始不可变账本：`{LEDGER_FILENAME}`",
            "",
        ]
    )
    write_utf8_no_bom(md_path, "\n".join(lines))

    # Build Excel-friendly UTF-8 with BOM CSV
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(
        [
            "timestamp",
            "repo",
            "task_slug",
            "stage",
            "provider",
            "model",
            "billing_mode",
            "input_total",
            "input_cache_hit",
            "input_cache_miss",
            "output",
            "cost_status",
            "currency",
            "amount",
            "cost_method",
            "quota_snapshot",
            "artifact",
            "note",
        ]
    )
    for item in entries:
        tokens = item.get("tokens") if isinstance(item.get("tokens"), dict) else {}
        cost = item.get("cost") if isinstance(item.get("cost"), dict) else {}
        quota = item.get("quota_snapshot")
        writer.writerow(
            [
                item.get("timestamp", ""),
                item.get("repo", ""),
                item.get("task_slug", ""),
                item.get("stage", ""),
                item.get("provider", ""),
                item.get("model", ""),
                item.get("billing_mode", ""),
                tokens.get("input_total", 0),
                tokens.get("input_cache_hit", 0),
                tokens.get("input_cache_miss", 0),
                tokens.get("output", 0),
                cost.get("status", "unavailable"),
                cost.get("currency", ""),
                cost.get("amount", ""),
                cost.get("method", ""),
                json.dumps(quota, ensure_ascii=False) if quota else "",
                item.get("artifact", ""),
                item.get("note", "") or cost.get("note", ""),
            ]
        )
    # Deliberately UTF-8 with BOM so Windows Excel opens Chinese columns cleanly
    csv_path.write_text(csv_buf.getvalue(), encoding="utf-8-sig", newline="")

    summary = {
        "month": month,
        "records": len(entries),
        "deepseek_known_cny": round(total_ds_known_cny, 6),
        "deepseek_estimated_cny": round(total_ds_est_cny, 6),
        "codex_total_tokens": total_codex_tokens,
        "md_path": str(md_path),
        "csv_path": str(csv_path),
    }
    return md_path, csv_path, summary
