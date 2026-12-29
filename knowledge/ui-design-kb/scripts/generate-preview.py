#!/usr/bin/env python3
"""
Generate style-preview HTML pages from DESIGN.md files.

Reads all DESIGN.md from design-refs/public/ and design-refs/internal/,
groups them by style-map cluster, and renders a visual comparison page
for each cluster using real design tokens.

Usage:
  cd /path/to/ui-design-kb
  python3 scripts/generate-preview.py
"""

import os
import re
import sys
import yaml

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Skill 目录结构: references/design-refs/{company}/DESIGN.md
# KB 目录结构:    design-refs/public/{company}/DESIGN.md
# 自动检测：优先 skill 结构，回退 KB 结构
_REFS_SKILL = os.path.join(BASE_DIR, "references", "design-refs")
_REFS_KB_PUBLIC = os.path.join(BASE_DIR, "design-refs", "public")
_REFS_KB_INTERNAL = os.path.join(BASE_DIR, "design-refs", "internal")

if os.path.isdir(_REFS_SKILL):
    # Skill 模式：references/design-refs/ 下直接是公司目录，internal/ 子目录放内部项目
    DESIGN_REFS_PUBLIC = _REFS_SKILL
    DESIGN_REFS_INTERNAL = os.path.join(_REFS_SKILL, "internal") if os.path.isdir(os.path.join(_REFS_SKILL, "internal")) else None
else:
    # KB 模式：design-refs/public/ + design-refs/internal/
    DESIGN_REFS_PUBLIC = _REFS_KB_PUBLIC
    DESIGN_REFS_INTERNAL = _REFS_KB_INTERNAL

STYLE_MAPS_DIR = os.path.join(BASE_DIR, "references", "style-maps") if os.path.isdir(os.path.join(BASE_DIR, "references", "style-maps")) else os.path.join(BASE_DIR, "style-maps")
OUTPUT_DIR = os.path.join(BASE_DIR, "style-preview")

# Cluster definitions: cluster_name -> list of company directory names
CLUSTERS = {
    "dark-minimal": [
        "linear.app", "vercel", "cursor", "warp", "opencode.ai",
        "voltagent", "x.ai", "ollama", "sentry", "framer",
        "spotify", "superhuman", "resend", "supabase", "minimax",
    ],
    "warm-editorial": [
        "notion", "stripe", "mintlify", "intercom", "airbnb",
        "cal", "lovable", "wise", "shopify", "claude",
        "airtable", "mistral.ai", "starbucks", "theverge",
    ],
    "vibrant-saas": [
        "posthog", "zapier", "figma", "miro", "cohere",
        "elevenlabs", "webflow", "clay", "slack", "runwayml",
        "expo", "replicate", "pinterest", "wired",
    ],
    "corporate-clean": [
        "ibm", "hashicorp", "mongodb", "clickhouse", "coinbase",
        "revolut", "uber", "composio", "together.ai",
        "kraken", "vodafone", "mastercard", "nvidia",
    ],
    "cinematic-brand": [
        "apple", "tesla", "nike", "bmw", "bmw-m",
        "bugatti", "ferrari", "lamborghini", "renault", "playstation",
        "spacex", "meta", "sanity", "shopify",
    ],
}

CLUSTER_META = {
    "dark-minimal": {
        "title": "Dark Minimal 暗色极简",
        "subtitle": "深色底 + 单一强调色 + 极简留白 + 产品截图为王",
        "badge_color": "#8b5cf6",
    },
    "warm-editorial": {
        "title": "Warm Editorial 温暖编辑风",
        "subtitle": "浅色/暖色底 + 特色字体 + 柔和配色 + 内容阅读优先",
        "badge_color": "#f59e0b",
    },
    "vibrant-saas": {
        "title": "Vibrant SaaS 活力 SaaS",
        "subtitle": "多彩渐变 + 插画/吉祥物 + 圆润形状 + 友好活泼",
        "badge_color": "#10b981",
    },
    "corporate-clean": {
        "title": "Corporate Clean 企业严谨",
        "subtitle": "中性色 + 严谨排版 + 功能优先 + 极少装饰",
        "badge_color": "#3b82f6",
    },
    "cinematic-brand": {
        "title": "Cinematic Brand 影院品牌",
        "subtitle": "全屏大图/视频 + 极少 UI 元素 + 产品即视觉 + 品牌感极强",
        "badge_color": "#ef4444",
    },
}


def parse_design_md(filepath):
    """Parse a DESIGN.md file and extract YAML frontmatter + description."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract YAML frontmatter
    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return None

    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None

    if not data:
        return None

    return data


def get_token(data, *keys, default="#666"):
    """Get a nested token value from parsed YAML data."""
    for key in keys:
        if isinstance(data, dict) and key in data:
            val = data[key]
            if isinstance(val, str) and val.startswith("#"):
                return val
            data = val
        else:
            return default
    return default


def get_first_color(data, *key_sets):
    """Try multiple key paths to find a color value."""
    for keys in key_sets:
        val = get_token(data, *keys)
        if val != "#666":
            return val
    return "#666"


def render_company_card(name, data, is_internal=False):
    """Render a single company preview card HTML."""
    # Extract key tokens
    canvas = get_first_color(data, ("colors", "canvas"), ("colors", "background"))
    primary = get_first_color(data, ("colors", "primary"))
    ink = get_first_color(data, ("colors", "ink"), ("colors", "foreground"))
    ink_muted = get_first_color(data, ("colors", "ink-muted"), ("colors", "ink-subtle"), ("colors", "body"), ("colors", "muted-foreground"))
    surface_1 = get_first_color(data, ("colors", "surface-1"), ("colors", "surface"), ("colors", "card"))
    hairline = get_first_color(data, ("colors", "hairline"), ("colors", "border"))
    success = get_first_color(data, ("colors", "semantic-success"), ("colors", "success"))
    error = get_first_color(data, ("colors", "semantic-error"), ("colors", "error"), ("colors", "destructive"))

    # Determine if dark theme
    is_dark = canvas and is_dark_color(canvas)

    text_color = ink if ink != "#666" else ("#ffffff" if is_dark else "#161616")
    muted_color = ink_muted if ink_muted != "#666" else ("#888888" if is_dark else "#6f6f6f")
    card_bg = surface_1 if surface_1 != "#666" else darken(canvas, 0.05)
    border_color = hairline if hairline != "#666" else ("#333" if is_dark else "#e0e0e0")
    input_bg = "#fff" if not is_dark else lighten(canvas, 0.08)
    btn_radius = get_rounded(data)

    # Description
    desc = data.get("description", "")
    if isinstance(desc, str) and len(desc) > 100:
        desc = desc[:97] + "..."

    badge = f'<span style="background:{primary};color:#fff;font-size:10px;padding:2px 6px;border-radius:3px;margin-left:8px">我的</span>' if is_internal else ''

    return f'''
    <div style="border:1px solid {border_color};border-radius:8px;overflow:hidden;background:{canvas};transition:box-shadow 0.2s" onmouseover="this.style.boxShadow='0 4px 12px rgba(0,0,0,0.15)'" onmouseout="this.style.boxShadow='none'">
      <div style="background:{surface_1 if surface_1 != '#666' else canvas};padding:16px 20px;border-bottom:3px solid {primary}">
        <h3 style="margin:0 0 4px;color:{text_color};font-size:18px;font-weight:600">{name}{badge}</h3>
        <p style="margin:0;color:{muted_color};font-size:12px;line-height:1.4;max-height:32px;overflow:hidden">{desc}</p>
        <div style="display:flex;gap:4px;margin-top:10px">
          <div style="width:28px;height:14px;background:{primary};border-radius:3px" title="primary"></div>
          <div style="width:28px;height:14px;background:{text_color};border-radius:3px" title="ink"></div>
          <div style="width:28px;height:14px;background:{card_bg};border-radius:3px;border:1px solid {border_color}" title="surface"></div>
          <div style="width:28px;height:14px;background:{canvas};border-radius:3px;border:1px solid {border_color}" title="canvas"></div>
          <div style="width:28px;height:14px;background:{success if success != '#666' else '#22c55e'};border-radius:3px" title="success"></div>
          <div style="width:28px;height:14px;background:{error if error != '#666' else '#ef4444'};border-radius:3px" title="error"></div>
        </div>
      </div>
      <div style="padding:16px 20px;background:{canvas}">
        <!-- Form Card -->
        <div style="background:{card_bg};border:1px solid {border_color};border-radius:{btn_radius}px;padding:14px;margin-bottom:10px">
          <div style="font-size:14px;font-weight:600;color:{text_color};margin-bottom:6px">项目配置</div>
          <div style="font-size:12px;color:{muted_color};margin-bottom:10px">管理您的项目设置和部署配置</div>
          <div style="display:flex;gap:6px;margin-bottom:10px">
            <div style="flex:1"><div style="font-size:11px;color:{muted_color};margin-bottom:3px">项目名称</div><div style="background:{input_bg};border:1px solid {border_color};border-radius:{max(2, btn_radius-4)}px;padding:5px 8px;font-size:13px;color:{text_color}">api-gateway</div></div>
            <div style="flex:1"><div style="font-size:11px;color:{muted_color};margin-bottom:3px">环境</div><div style="background:{input_bg};border:1px solid {border_color};border-radius:{max(2, btn_radius-4)}px;padding:5px 8px;font-size:13px;color:{text_color}">Production</div></div>
          </div>
          <div style="display:flex;gap:6px">
            <button style="background:{primary};color:#fff;border:none;border-radius:{btn_radius}px;padding:5px 14px;font-size:13px;cursor:pointer">保存</button>
            <button style="background:transparent;color:{primary};border:1px solid {border_color};border-radius:{btn_radius}px;padding:5px 14px;font-size:13px;cursor:pointer">取消</button>
          </div>
        </div>
        <!-- Table -->
        <div style="border:1px solid {border_color};border-radius:{btn_radius}px;overflow:hidden">
          <div style="display:flex;background:{card_bg};border-bottom:1px solid {border_color};padding:7px 10px;font-size:11px;color:{muted_color};font-weight:600">
            <span style="flex:2">服务名称</span><span style="flex:1">状态</span><span style="flex:1">延迟</span>
          </div>
          <div style="display:flex;padding:7px 10px;border-bottom:1px solid {border_color};font-size:13px;color:{text_color}">
            <span style="flex:2">auth-service</span><span style="flex:1;color:{success if success != '#666' else '#22c55e'}">● 运行中</span><span style="flex:1">12ms</span>
          </div>
          <div style="display:flex;padding:7px 10px;font-size:13px;color:{text_color}">
            <span style="flex:2">payment-gateway</span><span style="flex:1;color:{error if error != '#666' else '#ef4444'}">● 异常</span><span style="flex:1">2.3s</span>
          </div>
        </div>
      </div>
    </div>'''


def is_dark_color(hex_color):
    """Check if a hex color is dark (perceived luminance < 0.5)."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        return luminance < 0.5
    except (ValueError, IndexError):
        return False


def darken(hex_color, amount):
    """Darken a hex color by amount (0-1)."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = max(0, int(r * (1 - amount)))
        g = max(0, int(g * (1 - amount)))
        b = max(0, int(b * (1 - amount)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except (ValueError, IndexError):
        return "#333333"


def lighten(hex_color, amount):
    """Lighten a hex color by amount (0-1)."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = min(255, int(r + (255 - r) * amount))
        g = min(255, int(g + (255 - g) * amount))
        b = min(255, int(b + (255 - b) * amount))
        return f"#{r:02x}{g:02x}{b:02x}"
    except (ValueError, IndexError):
        return "#cccccc"


def get_rounded(data):
    """Get border-radius value from design tokens."""
    rounded = data.get("rounded", {})
    if isinstance(rounded, dict):
        md = rounded.get("md", "8px")
        if isinstance(md, str):
            # Extract number
            match = re.search(r"(\d+)", md)
            if match:
                return int(match.group(1))
    return 8


def get_display_name(dir_name):
    """Convert directory name to display name."""
    name_map = {
        "linear.app": "Linear",
        "mistral.ai": "Mistral AI",
        "x.ai": "xAI",
        "opencode.ai": "OpenCode AI",
        "bmw-m": "BMW M",
        "theverge": "The Verge",
        "runwayml": "Runway",
    }
    if dir_name in name_map:
        return name_map[dir_name]
    return dir_name.replace("-", " ").replace(".", " ").title()


def generate_cluster_html(cluster_name, companies, internal_companies=None):
    """Generate a full HTML page for a style cluster."""
    meta = CLUSTER_META.get(cluster_name, {})
    title = meta.get("title", cluster_name)
    subtitle = meta.get("subtitle", "")
    badge_color = meta.get("badge_color", "#666")

    # Collect all companies: internal first, then public
    all_companies = []
    if internal_companies:
        for name in internal_companies:
            filepath = os.path.join(DESIGN_REFS_INTERNAL, name, "DESIGN.md")
            if os.path.exists(filepath):
                data = parse_design_md(filepath)
                if data:
                    all_companies.append((get_display_name(name), data, True))

    for name in companies:
        filepath = os.path.join(DESIGN_REFS_PUBLIC, name, "DESIGN.md")
        if os.path.exists(filepath):
            data = parse_design_md(filepath)
            if data:
                all_companies.append((get_display_name(name), data, False))

    if not all_companies:
        return None

    cards_html = ""
    for display_name, data, is_internal in all_companies:
        cards_html += render_company_card(display_name, data, is_internal)

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} - Style Preview</title>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0a0a0a; color: #e5e5e5; padding: 24px; }}
    h1 {{ font-size: 28px; font-weight: 700; margin-bottom: 8px; }}
    .subtitle {{ font-size: 14px; color: #888; margin-bottom: 24px; }}
    .count {{ display: inline-block; background: {badge_color}22; color: {badge_color}; font-size: 12px; padding: 2px 8px; border-radius: 4px; margin-left: 8px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 20px; }}
    @media (max-width: 480px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <h1>{title} <span class="count">{len(all_companies)} styles</span></h1>
  <p class="subtitle">{subtitle}</p>
  <div class="grid">
    {cards_html}
  </div>
</body>
</html>'''


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    total = 0
    for cluster_name, companies in CLUSTERS.items():
        # Find internal companies in this cluster
        # (for now, we check if any internal dir matches a known pattern)
        internal_companies = []
        if DESIGN_REFS_INTERNAL and os.path.exists(DESIGN_REFS_INTERNAL):
            for d in os.listdir(DESIGN_REFS_INTERNAL):
                if d.startswith("."):
                    continue
                internal_path = os.path.join(DESIGN_REFS_INTERNAL, d, "DESIGN.md")
                if os.path.exists(internal_path):
                    # Default to corporate-clean for internal projects
                    # This can be overridden by reading a cluster field from the DESIGN.md
                    data = parse_design_md(internal_path)
                    if data:
                        cluster = data.get("cluster", "corporate-clean")
                        if cluster == cluster_name:
                            internal_companies.append(d)

        html = generate_cluster_html(cluster_name, companies, internal_companies)
        if html:
            output_path = os.path.join(OUTPUT_DIR, f"{cluster_name}.html")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html)
            total += 1
            print(f"  ✓ {cluster_name}.html ({len(companies)} public + {len(internal_companies)} internal)")
        else:
            print(f"  ✗ {cluster_name}.html - no valid DESIGN.md files found")

    print(f"\nGenerated {total} preview pages in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()