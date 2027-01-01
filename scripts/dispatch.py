#!/usr/bin/env python3
"""Cross-platform zero-dependency multi-model harness dispatcher.

Entry point for Antigravity Control Plane -> isolated Codex / DeepSeek Workers.
Supports Windows (cmd / PowerShell) and macOS/Linux using Python 3 stdlib only.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from harness_dispatch.cli import main  # noqa: E402


if __name__ == "__main__":
    sys.exit(main())
