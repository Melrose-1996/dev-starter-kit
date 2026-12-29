# Obsidian 清爽暖白纸感外观包（零隐私 / 免插件开箱即用）

> **风格定位**：柔和暖白纸感（`#FBFBF9` 正文底、`#F4F3EF` 侧边栏、深炭灰文字、石板蓝点缀），告别黑底大黄大红和荧光代码底色；无需安装 `Style Settings` 插件也能即刻生效。

## 包含内容
- **主题**：`AnuPpuccin`（v1.5.0，浅色模式 `moonstone`）
- **默认启用 3 个 CSS Snippets**：
  - `clean-paper-light.css`：核心暖白纸感配色、克制标题层级、清爽行内代码、圆角淡灰 Properties 属性栏、表格与图片轻边框
  - `custom-callouts.css`：彩色 callout 样式
  - `checkbox.css`：美化任务复选框
- **配套配置文件**：
  - `appearance.json`：浅色模式 + 字号 `16` + 隐藏左侧 Ribbon + 优雅中英字体回退栈（没装 `JetBrains Maple Mono` 会自动用 `Microsoft YaHei UI` / `Cascadia Mono`）
  - `app.json`：`propertiesInDocument: "visible"`（展开顶部属性分类栏）+ `showInlineTitle: false`（消除双标题重复）
  - `types.json`：预设 `date / source / category / tags / up / related / aliases` 属性类型

## 应用方法（先备份原配置）
1. 备份 `D:\workspace\work-vault\.obsidian\` 下原有的 `appearance.json`、`app.json`、`types.json`（如有）为 `.bak`。
2. 删掉旧 `themes\Obsidian gruvbox\` 与旧 `snippets\General Tweaks.css`（避免旧重配色残留冲突）。
3. 将本目录的 `themes\`、`snippets\`、`appearance.json`、`app.json`、`types.json` 复制/合并到 `D:\workspace\work-vault\.obsidian\`。
4. 在 Obsidian 按 `Ctrl+R` 重载（若某篇笔记仍无顶部属性栏，检查该笔记最顶部是否为 `---` 包裹的标准 YAML frontmatter，而非 `> 日期：` 引用块）。
