"""Configuration resolution and cross-platform UTF-8 I/O helpers.

Maintains 100% backward compatibility with `hooks/inject-pitfalls.py` and
`~/.dev-harness/local-config.json` (utf-8-sig read, BOM-free utf-8 write).
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_WORKTREE_COPY_FILES = [".env", ".env.local"]
MAX_ALLOWED_BUILD_RETRIES = 3
DEEPSEEK_REASONING_EFFORTS = ("none", "low", "high", "max")
DEFAULT_QA_MAX_TOKENS = 131072


def emit_text(text: str, *, err: bool = False) -> None:
    """Write UTF-8 text directly to stdout/stderr buffer (immune to Windows GBK)."""
    stream = sys.stderr if err else sys.stdout
    raw = (text + ("\n" if not text.endswith("\n") else "")).encode("utf-8", errors="replace")
    if hasattr(stream, "buffer"):
        stream.buffer.write(raw)
        stream.buffer.flush()
    else:
        stream.write(text + ("\n" if not text.endswith("\n") else ""))
        stream.flush()


def read_utf8_sig(path: Path) -> str:
    """Read text gracefully handling PowerShell 5.1 UTF-8 with BOM."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def write_utf8_no_bom(path: Path, content: str) -> None:
    """Write UTF-8 without BOM, creating parent directories automatically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def write_json_no_bom(path: Path, payload: Any) -> None:
    """Write pretty UTF-8 JSON without BOM."""
    write_utf8_no_bom(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


@dataclass
class HarnessConfig:
    kit_root: Path
    config_path: Optional[Path]
    vault_root: Path
    vault_projects_dirs: List[Path]
    billing_dir: Path
    codex_binary: str = "codex"
    codex_model: str = "gpt-6.3-astra"
    # Preserve the legacy direct-constructor default for adapter clients.
    # All dispatcher entry points use load_config() below.
    codex_effort: str = "xhigh"
    codex_extra_args: List[str] = field(default_factory=list)
    codex_timeout_sec: int = 1200
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_qa_model: str = "deepseek-v4-pro"
    deepseek_fast_model: str = "deepseek-flash"
    deepseek_api_key_env: str = "DEEPSEEK_API_KEY"
    deepseek_api_key: str = ""
    deepseek_timeout_sec: int = 180
    deepseek_pricing_cny_per_m: Dict[str, Dict[str, float]] = field(default_factory=dict)
    agy_binary: str = "agy"
    proxy: str = ""
    worktree_copy_files: List[str] = field(default_factory=lambda: list(DEFAULT_WORKTREE_COPY_FILES))
    max_build_retries: int = 2
    projects: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    agy_timeout_sec: int = 45
    deepseek_qa_max_tokens: int = DEFAULT_QA_MAX_TOKENS
    deepseek_qa_reasoning_effort: str = "high"

    def project_config(self, repo_name: str) -> Dict[str, Any]:
        """Case-insensitive lookup for per-repo settings (e.g. l1Commands)."""
        if repo_name in self.projects:
            return self.projects[repo_name]
        lower = repo_name.lower()
        for key, val in self.projects.items():
            if key.lower() == lower and isinstance(val, dict):
                return val
        return {}

    def resolve_project_vault_dir(self, repo_name: str) -> Path:
        """Locate or construct `<VAULT_PROJECT_DIR>` for a given repo name."""
        for base in self.vault_projects_dirs:
            candidate = base / repo_name
            if candidate.exists():
                return candidate
            if base.is_dir():
                for child in base.iterdir():
                    if child.is_dir() and child.name.lower() == repo_name.lower():
                        return child
        if self.vault_projects_dirs:
            return self.vault_projects_dirs[0] / repo_name
        return self.vault_root / "01-projects" / repo_name


def _default_vault_root() -> Path:
    if os.name == "nt":
        return Path(r"D:\workspace\work-vault")
    return Path.home() / "work-vault"


def _find_config_file(kit_root: Path, explicit_path: Optional[str]) -> Optional[Path]:
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(os.path.expanduser(explicit_path)))
    env_cfg = os.environ.get("DEV_HARNESS_CONFIG", "").strip()
    if env_cfg:
        candidates.append(Path(os.path.expanduser(env_cfg)))
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if plugin_data:
        candidates.append(Path(plugin_data) / "local-config.json")
    candidates.append(Path.home() / ".dev-harness" / "local-config.json")
    candidates.append(kit_root / "local-config.json")

    for path in candidates:
        if path.is_file():
            return path
    return None


def _clamp_retries(value: Any, default: int = 2) -> int:
    if isinstance(value, bool):
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(MAX_ALLOWED_BUILD_RETRIES, parsed))


def clamp_qa_max_tokens(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return DEFAULT_QA_MAX_TOKENS
    try:
        return max(1024, min(393216, int(value)))
    except ValueError:
        return DEFAULT_QA_MAX_TOKENS


def _parse_agy_timeout(value: Any, default: int = 45) -> int:
    if value is None or isinstance(value, (bool, float)):
        return default
    if isinstance(value, int):
        return max(5, value)
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return default
        try:
            return max(5, int(stripped))
        except ValueError:
            return default
    return default


def load_config(
    *,
    config_path: Optional[str] = None,
    kit_root: Optional[Path] = None,
) -> HarnessConfig:
    """Load merged config (env vars override local-config.json defaults)."""
    resolved_kit_root = (
        kit_root.resolve() if kit_root else Path(__file__).resolve().parent.parent.parent
    )
    cfg_file = _find_config_file(resolved_kit_root, config_path)
    raw: Dict[str, Any] = {}
    if cfg_file:
        try:
            loaded = json.loads(read_utf8_sig(cfg_file))
            if isinstance(loaded, dict):
                raw = loaded
        except Exception as exc:
            raise ValueError(f"Failed to parse JSON config at {cfg_file}: {exc}") from exc

    env_vault_root = os.environ.get("DEV_HARNESS_VAULT_ROOT", "").strip()
    cfg_vault_root = str(raw.get("vaultRoot", "") or "").strip()
    if env_vault_root:
        vault_root = Path(os.path.expanduser(env_vault_root))
    elif cfg_vault_root:
        vault_root = Path(os.path.expanduser(cfg_vault_root))
    else:
        vault_root = _default_vault_root()

    projects_dirs: List[Path] = []
    env_proj = os.environ.get("DEV_HARNESS_VAULT_PROJECTS", "").strip()
    if env_proj:
        for part in env_proj.split(os.pathsep):
            if part.strip():
                projects_dirs.append(Path(os.path.expanduser(part.strip())))
    for item in raw.get("vaultProjectsDirs", []) or []:
        if isinstance(item, str) and item.strip():
            projects_dirs.append(Path(os.path.expanduser(item.strip())))
    projects_dirs.append(vault_root / "01-projects")

    dedup_dirs: List[Path] = []
    seen = set()
    for p in projects_dirs:
        key = str(p)
        if key not in seen:
            seen.add(key)
            dedup_dirs.append(p)

    env_billing = os.environ.get("DEV_HARNESS_BILLING_DIR", "").strip()
    cfg_billing = str(raw.get("billingDir", "") or "").strip()
    if env_billing:
        billing_dir = Path(os.path.expanduser(env_billing))
    elif cfg_billing:
        billing_dir = Path(os.path.expanduser(cfg_billing))
    else:
        billing_dir = vault_root / "04-billing"

    codex_cfg = raw.get("codex") if isinstance(raw.get("codex"), dict) else {}
    ds_cfg = raw.get("deepseek") if isinstance(raw.get("deepseek"), dict) else {}
    agy_cfg = raw.get("antigravity") if isinstance(raw.get("antigravity"), dict) else {}

    ds_key_env = str(ds_cfg.get("apiKeyEnv", "DEEPSEEK_API_KEY") or "DEEPSEEK_API_KEY").strip()
    ds_api_key = (
        os.environ.get(ds_key_env, "").strip()
        or str(ds_cfg.get("apiKey", "") or "").strip()
    )

    proxy = (
        str(raw.get("proxy", "") or "").strip()
        or os.environ.get("HTTPS_PROXY", "").strip()
        or os.environ.get("https_proxy", "").strip()
        or os.environ.get("HTTP_PROXY", "").strip()
        or os.environ.get("http_proxy", "").strip()
    )

    copy_files_raw = raw.get("worktreeCopyFiles")
    if isinstance(copy_files_raw, list):
        copy_files = [str(x).strip() for x in copy_files_raw if str(x).strip()]
    else:
        copy_files = list(DEFAULT_WORKTREE_COPY_FILES)

    extra_args_raw = codex_cfg.get("extraArgs", [])
    extra_args = (
        [str(x) for x in extra_args_raw if str(x).strip()]
        if isinstance(extra_args_raw, list)
        else []
    )

    pricing_raw = ds_cfg.get("pricingCnyPerMillion")
    pricing = pricing_raw if isinstance(pricing_raw, dict) else {}
    qa_effort = ds_cfg.get("qaReasoningEffort")
    if qa_effort not in DEEPSEEK_REASONING_EFFORTS:
        qa_effort = "high"

    projects_raw = raw.get("projects")
    projects = projects_raw if isinstance(projects_raw, dict) else {}

    env_agy_timeout = os.environ.get("DEV_HARNESS_AGY_TIMEOUT_SEC", "").strip()
    if env_agy_timeout:
        agy_timeout_sec = _parse_agy_timeout(env_agy_timeout, default=45)
    elif "timeoutSec" in agy_cfg:
        agy_timeout_sec = _parse_agy_timeout(agy_cfg.get("timeoutSec"), default=45)
    else:
        agy_timeout_sec = 45

    return HarnessConfig(
        kit_root=resolved_kit_root,
        config_path=cfg_file,
        vault_root=vault_root,
        vault_projects_dirs=dedup_dirs,
        billing_dir=billing_dir,
        codex_binary=os.environ.get("DEV_HARNESS_CODEX_BIN", "").strip()
        or str(codex_cfg.get("binary", "codex") or "codex").strip(),
        codex_model=os.environ.get("DEV_HARNESS_CODEX_MODEL", "").strip()
        or str(codex_cfg.get("defaultModel", "gpt-6.3-astra") or "gpt-6.3-astra").strip(),
        codex_effort=os.environ.get("DEV_HARNESS_CODEX_EFFORT", "").strip()
        or str(codex_cfg.get("effort", "high") or "high").strip(),
        codex_extra_args=extra_args,
        codex_timeout_sec=int(codex_cfg.get("timeoutSec", 1200) or 1200),
        deepseek_base_url=(
            os.environ.get("DEEPSEEK_BASE_URL", "").strip()
            or str(ds_cfg.get("baseUrl", "https://api.deepseek.com") or "https://api.deepseek.com").strip()
        ).rstrip("/"),
        deepseek_qa_model=str(ds_cfg.get("qaModel", "deepseek-v4-pro") or "deepseek-v4-pro").strip(),
        deepseek_qa_max_tokens=clamp_qa_max_tokens(ds_cfg.get("qaMaxTokens")),
        deepseek_qa_reasoning_effort=qa_effort,
        deepseek_fast_model=str(ds_cfg.get("fastModel", "deepseek-flash") or "deepseek-flash").strip(),
        deepseek_api_key_env=ds_key_env,
        deepseek_api_key=ds_api_key,
        deepseek_timeout_sec=int(ds_cfg.get("timeoutSec", 180) or 180),
        deepseek_pricing_cny_per_m=pricing,
        agy_binary=str(agy_cfg.get("binary", "agy") or "agy").strip(),
        proxy=proxy,
        worktree_copy_files=copy_files,
        max_build_retries=_clamp_retries(raw.get("maxBuildRetries", 2)),
        projects=projects,
        agy_timeout_sec=agy_timeout_sec,
    )
