# Obsidian 纯外观配置包（零隐私 / 零插件脚本）

本目录提取了家里主力 Obsidian 的纯视觉样式：
- **主题**：`Obsidian gruvbox`（深色模式）
- **7 个 CSS Snippets**：`General Tweaks`、`custom-callouts`、`Colored Sidebar Items`、`checkbox`、`Notebook Backgrounds`、`extended-colorschemes`、`Daily Note Themes`
- **外观配置**：`appearance.json`（已剔除不存在的 `colored-bookmarks`，字号 `20`、隐藏左侧 Ribbon、显示标题栏）

## 应用方法（公司 Windows 电脑）
1. 先备份原 `D:\workspace\work-vault\.obsidian\appearance.json`（若存在）为 `.bak`。
2. 复制本目录内容到 `D:\workspace\work-vault\.obsidian\`（保持 `themes\Obsidian gruvbox\` 与 `snippets\*.css` 层级）。
3. **字体提醒**：`appearance.json` 使用 `JetBrains Maple Mono`（`General Tweaks.css` 代码块使用 `JetBrainsMono Nerd Font Mono`）。若公司电脑未装这两款字体，会回退到默认字体——要么经 IT 允许安装字体，要么把字体项改为本机已装的等宽中英字体（如 `Cascadia Mono` / `Microsoft YaHei UI`）。
4. 重启或重载 Obsidian（`Ctrl+R`）即可生效。
5. *(可选)* `Colored Sidebar Items.css` 默认匹配 `000` / `Atlas` / `Calendar` / `Efforts` 等前缀，如需给 `00-inbox` / `01-projects` / `02-learning` / `03-decisions` 上色，把对应 `data-path^="..."` 改成自己的目录前缀即可。
