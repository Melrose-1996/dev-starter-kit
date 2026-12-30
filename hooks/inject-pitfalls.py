#!/usr/bin/env python3
"""Cross-platform Antigravity SessionStart hook:
Scan local work-vault project pitfall sheets (`## 开发前防坑速查`) and inject
an index (plus inline preview if cwd matches a project) into SessionStart.

Works on both Windows (`cmd /c`) and macOS/Linux (`sh -c`) using Python 3 stdlib only.
Strict Antigravity SessionStart protojson output: `{}` or `{"injectSteps": [...]}`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


MAX_PROJECTS = 15
MAX_INLINE_ROWS = 10
MAX_CHARS = 3800
MARKER_TTL_SECONDS = 86400
SKIP_DIR_NAMES = {"tasks", ".git", "node_modules", "__pycache__", "archive", "archived"}


def emit_json(payload: dict) -> None:
    """Write UTF-8 JSON directly to stdout buffer (immune to Windows GBK console encoding)."""
    raw = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()


def read_stdin_json() -> dict:
    """Safely parse UTF-8 (with or without BOM) JSON from stdin."""
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    try:
        raw_bytes = sys.stdin.buffer.read()
        text = raw_bytes.decode("utf-8-sig", errors="replace").strip()
        if not text:
            return {}
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def check_and_mark_idempotent(conversation_id: str, dry_run: bool) -> bool:
    """Return True if already injected for this conversationId; otherwise write marker."""
    if dry_run or not conversation_id:
        return False
    digest = hashlib.md5(conversation_id.encode("utf-8")).hexdigest()
    tmp_dir = Path(tempfile.gettempdir())
    marker = tmp_dir / f".agy_dev_harness_pitfalls_{digest}"
    if marker.exists():
        return True
    try:
        marker.write_text(conversation_id, encoding="utf-8")
        now = time.time()
        for old in tmp_dir.glob(".agy_dev_harness_pitfalls_*"):
            try:
                if now - old.stat().st_mtime > MARKER_TTL_SECONDS:
                    old.unlink()
            except OSError:
                pass
    except OSError:
        pass
    return False


def load_local_config_dirs() -> List[Path]:
    """Read optional vault project dirs from local-config.json (BOM-safe utf-8-sig)."""
    script_root = Path(__file__).resolve().parent.parent
    candidates: List[Path] = []
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if plugin_data:
        candidates.append(Path(plugin_data) / "local-config.json")
    candidates.append(Path.home() / ".dev-harness" / "local-config.json")
    candidates.append(script_root / "local-config.json")

    dirs: List[Path] = []
    for cfg in candidates:
        if not cfg.is_file():
            continue
        try:
            # utf-8-sig gracefully handles PowerShell 5.1 UTF-8 with BOM files
            data = json.loads(cfg.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        for item in data.get("vaultProjectsDirs", []) or []:
            if isinstance(item, str) and item.strip():
                dirs.append(Path(os.path.expanduser(item.strip())))
        vault_root = data.get("vaultRoot", "")
        if isinstance(vault_root, str) and vault_root.strip():
            root_path = Path(os.path.expanduser(vault_root.strip()))
            dirs.append(root_path / "01-projects")
            dirs.append(root_path / "projects")
    return dirs


def resolve_projects_dirs(cli_dirs: List[str]) -> List[Path]:
    """Resolve candidate project directories in priority order, deduplicated."""
    raw_dirs: List[Path] = []

    for d in cli_dirs:
        if d.strip():
            raw_dirs.append(Path(os.path.expanduser(d.strip())))

    env_proj = os.environ.get("DEV_HARNESS_VAULT_PROJECTS", "").strip()
    if env_proj:
        for part in env_proj.split(os.pathsep):
            if part.strip():
                raw_dirs.append(Path(os.path.expanduser(part.strip())))

    env_root = os.environ.get("DEV_HARNESS_VAULT_ROOT", "").strip()
    if env_root:
        root = Path(os.path.expanduser(env_root))
        raw_dirs.append(root / "01-projects")
        raw_dirs.append(root / "projects")

    raw_dirs.extend(load_local_config_dirs())

    if not raw_dirs:
        if os.name == "nt":
            raw_dirs.append(Path(r"D:\workspace\work-vault\01-projects"))
        raw_dirs.append(Path.home() / "work-vault" / "01-projects")

    resolved: List[Path] = []
    seen = set()
    for p in raw_dirs:
        try:
            real = str(p.resolve())
        except OSError:
            real = str(p)
        if real not in seen and p.is_dir():
            seen.add(real)
            resolved.append(p)
    return resolved


def iter_candidate_markdown_files(projects_root: Path) -> Iterable[Path]:
    """Scan up to depth 2 under 01-projects/, skipping tasks/ and heavy subfolders."""
    results: List[Path] = []
    try:
        entries = sorted(projects_root.iterdir())
    except OSError:
        return results

    for child in entries:
        if child.is_file() and child.suffix.lower() == ".md":
            results.append(child)
        elif child.is_dir() and child.name.lower() not in SKIP_DIR_NAMES:
            try:
                for sub in sorted(child.iterdir()):
                    if sub.is_file() and sub.suffix.lower() == ".md":
                        results.append(sub)
            except OSError:
                continue
    return results


def is_placeholder_cell(text: str) -> bool:
    """Ignore unfilled template placeholder rows like `<示例：...>` or `示例：...`."""
    cleaned = text.strip()
    if not cleaned:
        return True
    if cleaned.startswith("<") and cleaned.endswith(">"):
        return True
    if re.match(r"^(?:示例|样例|example)\s*[:：]", cleaned, flags=re.IGNORECASE):
        return True
    return False


def parse_pitfall_file(path: Path) -> Optional[Tuple[int, List[str], str, List[str]]]:
    """Parse first `## 开发前防坑速查` table requiring `你要改` header.

    Returns (row_count, sample_triggers, header_line, full_rows_markdown) or None.
    """
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None

    m = re.search(
        r"^## .{0,4}开发前防坑速查[^\n]*\n(.*?)(?=\n## |\Z)",
        text,
        re.DOTALL | re.MULTILINE,
    )
    if not m:
        return None

    section = m.group(1).strip()
    if "你要改" not in section:
        return None

    triggers: List[str] = []
    table_rows: List[str] = []
    header_line = ""
    in_table = False

    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            # Stop after the first target table finishes so a second table is never merged
            if in_table:
                break
            continue

        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not cells:
            continue

        if not header_line:
            if "你要改" in cells[0]:
                header_line = stripped
                in_table = True
            continue

        # Skip separator row like | --- | --- |
        if all(re.fullmatch(r"[:\-\s—]+", c or "-") for c in cells):
            continue

        first_col = cells[0]
        if is_placeholder_cell(first_col):
            continue
        triggers.append(first_col)
        table_rows.append(stripped)

    if not triggers:
        return None

    return len(triggers), triggers[:4], header_line, table_rows[:MAX_INLINE_ROWS]


def extract_active_repo_names(payload: dict) -> List[str]:
    """Infer candidate active repository names from Hook stdin `cwd` and `workspacePaths`."""
    names: List[str] = []
    candidates: List[str] = []
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(cwd.strip())
    ws = payload.get("workspacePaths")
    if isinstance(ws, list):
        for item in ws:
            if isinstance(item, str) and item.strip():
                candidates.append(item.strip())

    for raw in candidates:
        parts = [p for p in re.split(r"[/\\]+", raw.strip()) if p]
        name = parts[-1].lower() if parts else ""
        if name and name not in names:
            names.append(name)
    return names


def infer_project_name(md_path: Path, projects_root: Path) -> str:
    """Use immediate subfolder under 01-projects/ as project name, or file stem."""
    try:
        rel = md_path.relative_to(projects_root)
        if len(rel.parts) >= 2:
            return rel.parts[0]
    except ValueError:
        pass
    return md_path.stem


def build_context(matched: List[Dict], others: List[Dict]) -> str:
    lines: List[str] = [
        "【开发前防坑速查索引】以下项目已沉淀「开发前防坑速查表」。"
        "修改代码前先核对相关触发场景，避免重踩老代码坑："
    ]

    if matched:
        lines.append("")
        for item in matched[:2]:
            lines.append(
                f"⭐ 当前仓库命中：**{item['project']}**（共 {item['count']} 条，真相源：`{item['path']}`）"
            )
            header_line = item["header"]
            col_count = max(1, len([c for c in header_line.strip("|").split("|")]))
            lines.append(header_line)
            lines.append("| " + " | ".join(["---"] * col_count) + " |")
            lines.extend(item["rows"])
            if item["count"] > len(item["rows"]):
                lines.append(f"（仅展示前 {len(item['rows'])} 条，动手前请 `read_file` 查看完整防坑表）")

    if others:
        lines.append("")
        lines.append("其他已建防坑档案项目（改对应仓库前请先 `read_file` 读全文）：")
        for item in others[:MAX_PROJECTS]:
            hint = " / ".join(item["sample"])
            lines.append(
                f"- **{item['project']}**（{item['count']} 条，`{item['path']}`）— 触发场景：{hint}"
            )

    lines.append("")
    lines.append("—— 踩到新坑或需求交付后，执行 `/dev-retro`（管线 A）补充 7 字段防坑卡片并更新速查表。")

    text = "\n".join(lines)
    if len(text) > MAX_CHARS:
        text = text[: MAX_CHARS - 24].rstrip() + "\n...（已截断，请直接读真相源）"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description="Antigravity SessionStart pitfall index hook")
    parser.add_argument(
        "--projects-dir",
        action="append",
        default=[],
        help="Override/add vault 01-projects directory to scan (repeatable)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip conversationId idempotency marker (useful for local verification)",
    )
    args = parser.parse_args()

    payload = read_stdin_json()
    conv_id = str(payload.get("conversationId", "") or "")
    if check_and_mark_idempotent(conv_id, dry_run=args.dry_run):
        emit_json({})
        return

    projects_dirs = resolve_projects_dirs(args.projects_dir)
    if not projects_dirs:
        emit_json({})
        return

    active_names = set(extract_active_repo_names(payload))
    seen_files = set()
    matched: List[Dict] = []
    others: List[Dict] = []

    for root in projects_dirs:
        for md_path in iter_candidate_markdown_files(root):
            try:
                real = str(md_path.resolve())
            except OSError:
                continue
            if real in seen_files:
                continue
            seen_files.add(real)

            parsed = parse_pitfall_file(md_path)
            if not parsed:
                continue
            count, sample, header_line, rows = parsed
            proj_name = infer_project_name(md_path, root)
            entry = {
                "project": proj_name,
                "path": str(md_path),
                "count": count,
                "sample": sample,
                "header": header_line,
                "rows": rows,
            }
            if proj_name.lower() in active_names or md_path.stem.lower() in active_names:
                matched.append(entry)
            else:
                others.append(entry)

    if not matched and not others:
        emit_json({})
        return

    ctx = build_context(matched, others)
    emit_json(
        {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": ctx,
                    }
                }
            ]
        }
    )


if __name__ == "__main__":
    main()
