# Obsidian + 纯净空 MemPalace 安装与生效实测 SOP

> 仅在公司机或新机上构建**全新本地空白实例**，严禁导入含前司资料或个人隐私的历史库。

## 1. 安装 Obsidian 与初始化工作 Vault
1. 安装（确认 IT 白名单允许后）：
   - `winget install --id Obsidian.Obsidian -e`
   - 无 `winget` 或无权限：官网 `https://obsidian.md/download` 下载安装或便携解压。
2. 复制本仓 `templates/work-vault-skeleton/` 到 `D:\workspace\work-vault`。
3. 打开 Obsidian →「打开本地仓库」→ 选中 `D:\workspace\work-vault`（不登录个人 Sync 账号）。

## 2. 安装全新空 MemPalace（v3.3.1，独立 Python 3.12 venv）
```powershell
# 创建独立虚拟环境，避免污染全局 Python
py -3.12 -m venv D:\workspace\tools\mempalace-env
D:\workspace\tools\mempalace-env\Scripts\python.exe -m pip install -U pip
D:\workspace\tools\mempalace-env\Scripts\python.exe -m pip install mempalace==3.3.1
```
- 说明：核心依赖含 `chromadb`、`pyyaml`；若 `hnswlib` 编译报错或向量模型（如 `BAAI/bge-m3` 约 2 GB）受网络/磁盘限制，先停下来汇报报错和可用空间再选择替代或内网镜像。

## 3. 注册 MCP Server（备份原配置后写入，JSON 须校验合法）
```json
{
  "mcpServers": {
    "mempalace": {
      "command": "D:\\workspace\\tools\\mempalace-env\\Scripts\\python.exe",
      "args": ["-m", "mempalace.mcp_server"]
    }
  }
}
```
> 若已提前离线下载好模型，可在 `args` 追加 `"--env", "HF_HUB_OFFLINE=1"`。

## 4. 端到端 5 项生效实测（必须全过）
1. **Obsidian 可用**：验证 `Obsidian.exe` 正常启动且 `D:\workspace\work-vault` 可读写。
2. **MCP 连通**：重启/重载 AI 工具后调用 `mempalace_list_wings`，确认正常返回（空库不报错）。
3. **写入 → 检索闭环**：调用 `mempalace_add_drawer` 写入测试记录（`wing="work_test"`, `room="setup"`, `source_file="README.md"`），再用 `mempalace_search` 搜回。
4. **持久化验证**：重启 MCP 或 CLI 后重新搜索，确认条目仍在。
5. **清理测试数据**：调用 `mempalace_delete_drawer` 删掉测试条目，复核 `work_test` 已清空。
