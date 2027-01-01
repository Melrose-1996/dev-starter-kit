"""Opt-in Git Worktree isolation and safe diff capture.

Design lineage: opt-in workspace isolation & safe runtime config copying.
Safety redline: NEVER runs `git clean -fd`. Rejects path traversal in `copyFiles`.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from .config import read_utf8_sig


MAX_UNTRACKED_FILES = 200


def _run_git(repo_dir: Path, args: List[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def ensure_git_repo(repo_dir: Path) -> Path:
    """Return canonical git top-level directory or raise RuntimeError."""
    proc = _run_git(repo_dir, ["rev-parse", "--show-toplevel"])
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"目标目录不是有效 Git 仓库：{repo_dir}（{err}）")
    return Path(proc.stdout.decode("utf-8", errors="replace").strip()).resolve()


def current_branch(repo_dir: Path) -> str:
    proc = _run_git(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"])
    if proc.returncode != 0:
        return "UNKNOWN"
    return proc.stdout.decode("utf-8", errors="replace").strip()


def status_porcelain(repo_dir: Path) -> List[str]:
    proc = _run_git(repo_dir, ["status", "--porcelain"])
    if proc.returncode != 0:
        return []
    text = proc.stdout.decode("utf-8", errors="replace")
    return [line for line in text.splitlines() if line.strip()]


def sanitize_branch_slug(task_slug: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", task_slug.strip()).strip("-.")
    return slug or "harness-task"


def copy_untracked_files(src_repo: Path, dst_worktree: Path, rel_paths: List[str]) -> List[str]:
    """Safely copy untracked runtime files (e.g. `.env`) into a fresh worktree."""
    copied: List[str] = []
    src_root = src_repo.resolve()
    dst_root = dst_worktree.resolve()

    for rel in rel_paths:
        clean_rel = rel.strip().replace("\\", "/")
        if not clean_rel or clean_rel.startswith("/") or re.match(r"^[A-Za-z]:", clean_rel):
            continue
        rel_obj = Path(clean_rel)
        if ".." in rel_obj.parts:
            continue
        src_file = (src_root / rel_obj).resolve()
        try:
            src_file.relative_to(src_root)
        except ValueError:
            continue
        if not src_file.is_file():
            continue

        dst_file = (dst_root / rel_obj).resolve()
        try:
            dst_file.relative_to(dst_root)
        except ValueError:
            continue
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst_file)
        copied.append(clean_rel)

    return copied


def prepare_worktree(
    *,
    repo_dir: Path,
    task_slug: str,
    copy_files: List[str],
    branch_name: Optional[str] = None,
    base_branch: Optional[str] = None,
    worktree_root: Optional[Path] = None,
) -> Tuple[Path, str, List[str]]:
    """Create or reuse an isolated sibling git worktree and copy runtime files."""
    repo_root = ensure_git_repo(repo_dir)
    safe_slug = sanitize_branch_slug(task_slug)
    target_branch = branch_name or f"feat/{safe_slug}"

    wt_parent = worktree_root or (repo_root.parent / ".harness-worktrees")
    wt_path = (wt_parent / f"{repo_root.name}-{safe_slug}").resolve()

    if wt_path.is_dir() and (wt_path / ".git").exists():
        copied = copy_untracked_files(repo_root, wt_path, copy_files)
        return wt_path, current_branch(wt_path), copied

    wt_parent.mkdir(parents=True, exist_ok=True)

    # Check whether target_branch already exists locally
    branch_exists = (
        _run_git(repo_root, ["show-ref", "--verify", "--quiet", f"refs/heads/{target_branch}"]).returncode == 0
    )
    if branch_exists:
        args = ["worktree", "add", str(wt_path), target_branch]
    else:
        args = ["worktree", "add", "-b", target_branch, str(wt_path)]
        if base_branch:
            args.append(base_branch)

    proc = _run_git(repo_root, args)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"创建 git worktree 失败：{err}")

    copied = copy_untracked_files(repo_root, wt_path, copy_files)
    return wt_path, target_branch, copied


def list_registered_worktrees(repo_dir: Path) -> List[Path]:
    """Return all worktree paths registered in `git worktree list --porcelain`."""
    proc = _run_git(repo_dir, ["worktree", "list", "--porcelain"])
    if proc.returncode != 0:
        return []
    paths: List[Path] = []
    for line in proc.stdout.decode("utf-8", errors="replace").splitlines():
        if line.startswith("worktree "):
            raw = line[len("worktree ") :].strip()
            if raw:
                paths.append(Path(raw).resolve())
    return paths


def remove_worktree(repo_dir: Path, worktree_path: Path, *, force: bool = False) -> None:
    """Safely remove an isolated git worktree (supports both Git >=2.17 and older Git)."""
    repo_root = ensure_git_repo(repo_dir)
    target = worktree_path.resolve()
    if target == repo_root:
        raise RuntimeError("拒绝移除主仓库根目录，只能清理独立的派生 worktree。")

    args = ["worktree", "remove"]
    if force:
        args.append("--force")
    args.append(str(target))
    proc = _run_git(repo_root, args)
    if proc.returncode == 0:
        return

    err = proc.stderr.decode("utf-8", errors="replace").strip()
    # Fallback for older Git (< 2.17) lacking `git worktree remove`: verify registration first
    if "usage: git worktree" in err.lower():
        registered = list_registered_worktrees(repo_root)
        if target not in registered:
            raise RuntimeError(f"目标路径不在已注册 git worktree 列表中，拒绝删除：{target}")
        if not force and status_porcelain(target):
            raise RuntimeError(f"worktree 存在未提交改动，传 --force 确认后再清理：{target}")
        if target.exists():
            shutil.rmtree(target)
        prune = _run_git(repo_root, ["worktree", "prune"])
        if prune.returncode != 0:
            prune_err = prune.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"git worktree prune 失败：{prune_err}")
        return

    raise RuntimeError(f"移除 git worktree 失败：{err}")


def capture_git_diff(repo_dir: Path, max_untracked_file_chars: int = 45000) -> Tuple[str, str]:
    """Capture both `git diff --stat` and full diff (including new untracked text files)."""
    diff_cmd = ["-c", "core.quotePath=false", "diff"]
    stat_proc = _run_git(repo_dir, [*diff_cmd, "HEAD", "--stat"])
    if stat_proc.returncode != 0:
        stat_proc = _run_git(repo_dir, [*diff_cmd, "--stat"])
    diff_stat = stat_proc.stdout.decode("utf-8", errors="replace").strip()

    diff_proc = _run_git(repo_dir, [*diff_cmd, "HEAD"])
    if diff_proc.returncode != 0:
        diff_proc = _run_git(repo_dir, diff_cmd)
    diff_body = diff_proc.stdout.decode("utf-8", errors="replace").strip()

    # NUL-delimited paths bypass Git quoting and preserve filename whitespace.
    untracked_proc = _run_git(repo_dir, ["ls-files", "-z", "--others", "--exclude-standard"])
    untracked_files = [
        path for path in untracked_proc.stdout.decode("utf-8", errors="replace").split("\0") if path
    ]
    untracked_sections: List[str] = []
    if untracked_files:
        stat_suffix = "\n".join(f" [NEW UNTRACKED] {f}" for f in untracked_files)
        diff_stat = (diff_stat + "\n" + stat_suffix).strip()
        if len(untracked_files) > MAX_UNTRACKED_FILES:
            notice = f"[TRUNCATED: showed {MAX_UNTRACKED_FILES}/{len(untracked_files)} untracked files]"
            diff_stat += "\n" + notice
            untracked_sections.append(notice)
        for rel in untracked_files[:MAX_UNTRACKED_FILES]:
            fpath = repo_dir / rel
            if not fpath.is_file():
                continue
            try:
                content = read_utf8_sig(fpath)
            except OSError:
                continue
            if "\x00" in content:
                untracked_sections.append(f"diff --git a/{rel} b/{rel}\nnew binary file: {rel}")
                continue
            truncated_note = ""
            if len(content) > max_untracked_file_chars:
                preview = content[:max_untracked_file_chars]
                truncated_note = (
                    f"\n... [TRUNCATED: showed {max_untracked_file_chars}/{len(content)} chars of {rel}]"
                )
            else:
                preview = content
            added_lines = "\n".join("+" + ln for ln in preview.splitlines())
            untracked_sections.append(
                f"diff --git a/{rel} b/{rel}\nnew file: {rel}\n+++ b/{rel}\n{added_lines}{truncated_note}"
            )

    full_diff = "\n\n".join(part for part in [diff_body, "\n\n".join(untracked_sections)] if part)
    return diff_stat, full_diff
