# AI 研发费用与用量台账（仅存本机）

- `usage-ledger.jsonl`：由 `scripts/dispatch.py` 自动追加的不可变原始记录（含 DeepSeek 余额实扣差额、Codex 精确 Token、Antigravity 配额快照与任务产物路径）。
- `reports/YYYY-MM-报销汇总.md`：按渠道与业务项目双维度汇总的月度报销说明。
- `reports/YYYY-MM-明细.csv`：UTF-8 with BOM 编码，Windows Excel 双击可直接打开不乱码，供财务抽检。

> **安全边界**：本目录严禁提交到任何业务 Git 仓库或外部个人仓库，也绝不写入明文 API Key。
