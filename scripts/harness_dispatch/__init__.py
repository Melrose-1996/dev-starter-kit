"""Zero-dependency multi-model harness dispatch package.

Design lineage (modular harness orchestration architecture):
- config.py           -> local-config + env precedence (BOM-safe Windows/macOS)
- context_compiler.py -> artifact-pointer.ts (clean disk contract handoff)
- adapters.py         -> packages/providers (Codex CLI subprocess + DeepSeek API)
- worktree.py         -> packages/isolation + worktree-copy.ts (opt-in isolation)
- billing.py          -> run-budget.ts (honest known/estimated/unavailable ledger)
- runner.py           -> schemas/loop.ts + operator-pause-boundary.ts (bounded self-heal)
"""

__version__ = "0.1.0"
