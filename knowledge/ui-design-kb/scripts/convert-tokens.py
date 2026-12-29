#!/usr/bin/env python3
"""
Convert DESIGN.md YAML tokens to usable theme files.

Reads a company's DESIGN.md from design-refs/public/ or design-refs/internal/,
parses the YAML frontmatter, and outputs theme configuration for:
  - antd:  Ant Design v5 ConfigProvider theme.token object (TypeScript)
  - tailwind: shadcn/Tailwind CSS variables (:root block)

Usage:
  cd <LOCAL_PATH>
  python3 scripts/convert-tokens.py ibm --format antd
  python3 scripts/convert-tokens.py coinbase --format tailwind
  python3 scripts/convert-tokens.py linear --format antd
  python3 scripts/convert-tokens.py --list
"""

import argparse
import os
import re
import sys
import yaml

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESIGN_REFS_PUBLIC = os.path.join(BASE_DIR, "design-refs", "public")
DESIGN_REFS_INTERNAL = os.path.join(BASE_DIR, "design-refs", "internal")
OUTPUT_DIR = os.path.join(BASE_DIR, "themes")


def parse_design_md(filepath):
    """Parse a DESIGN.md file and extract YAML frontmatter."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return None

    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None

    return data


def get_token(data, *keys, default=None):
    """Get a nested token value from parsed YAML data."""
    for key in keys:
        if isinstance(data, dict) and key in data:
            val = data[key]
            if val is not None:
                data = val
            else:
                return default
        else:
            return default
    return data if data is not None else default


def is_dark_color(hex_color):
    """Check if a hex color is dark (perceived luminance < 0.5)."""
    if not hex_color or not isinstance(hex_color, str):
        return False
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        return luminance < 0.5
    except (ValueError, IndexError):
        return False


def get_first_color(data, *key_sets):
    """Try multiple key paths to find a color value."""
    for keys in key_sets:
        val = get_token(data, *keys)
        if val and isinstance(val, str) and val.startswith("#"):
            return val
    return None


def get_font_stack(data):
    """Get font-family with fallbacks."""
    typo = data.get("typography", {})
    body = typo.get("body", {}) if isinstance(typo, dict) else {}
    font = body.get("fontFamily", "") if isinstance(body, dict) else ""
    if not font:
        font = typo.get("display-xl", {}).get("fontFamily", "") if isinstance(typo, dict) else ""
    if font:
        # Add generic fallbacks
        if "Plex" in font:
            return f"'{font}', 'Helvetica Neue', Arial, sans-serif"
        elif "Inter" in font:
            return f"'{font}', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
        elif "Geist" in font:
            return f"'{font}', -apple-system, BlinkMacSystemFont, sans-serif"
        else:
            return f"'{font}', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    return "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"


def get_rounded_value(data, key="md", default=8):
    """Get a border-radius numeric value."""
    rounded = data.get("rounded", {})
    if isinstance(rounded, dict):
        val = rounded.get(key, f"{default}px")
        if isinstance(val, (int, float)):
            return int(val)
        if isinstance(val, str):
            match = re.search(r"(\d+)", val)
            if match:
                return int(match.group(1))
    return default


def get_component_rounded(data, default_key="md", fallback=8):
    """Get the most representative border-radius from component definitions.

    Checks components like button-primary, feature-card, text-input for their
    rounded value. If most components use rounded.none (0px), that's the
    actual design intent — e.g., IBM Carbon uses 0px for everything.
    Falls back to the rounded token value if components don't specify.
    """
    components = data.get("components", {})
    if not isinstance(components, dict):
        return get_rounded_value(data, default_key, fallback)

    # Check key components that define the visual identity
    key_components = ["button-primary", "feature-card", "text-input", "card-title"]
    rounded_refs = []
    for comp_name in key_components:
        comp = components.get(comp_name, {})
        if isinstance(comp, dict):
            rounded_ref = comp.get("rounded", "")
            if isinstance(rounded_ref, str) and rounded_ref.startswith("{") and rounded_ref.endswith("}"):
                # Extract token reference like "{rounded.none}"
                token_name = rounded_ref.strip("{}").replace("rounded.", "")
                rounded_refs.append(token_name)

    if rounded_refs:
        # Use the most common reference
        from collections import Counter
        most_common = Counter(rounded_refs).most_common(1)[0][0]
        return get_rounded_value(data, most_common, fallback)

    return get_rounded_value(data, default_key, fallback)


def get_font_size_px(data, token_name, default=14):
    """Get fontSize as integer from typography token."""
    typo = data.get("typography", {})
    token = typo.get(token_name, {}) if isinstance(typo, dict) else {}
    if isinstance(token, dict):
        size = token.get("fontSize", default)
        if isinstance(size, (int, float)):
            return int(size)
        if isinstance(size, str):
            match = re.search(r"(\d+)", size)
            if match:
                return int(match.group(1))
    return default


def get_font_weight(data, token_name, default=400):
    """Get fontWeight from typography token."""
    typo = data.get("typography", {})
    token = typo.get(token_name, {}) if isinstance(typo, dict) else {}
    if isinstance(token, dict):
        weight = token.get("fontWeight", default)
        if isinstance(weight, (int, float)):
            return int(weight)
        if isinstance(weight, str):
            match = re.search(r"(\d+)", weight)
            if match:
                return int(match.group(1))
    return default


def convert_antd(data, company_name):
    """Convert DESIGN.md tokens to Ant Design v5 ConfigProvider theme config."""
    colors = data.get("colors", {})
    is_dark = is_dark_color(get_first_color(data, ("colors", "canvas"), ("colors", "background")))

    # Color mapping — keys are nested under "colors:" in YAML frontmatter
    primary = get_first_color(data, ("colors", "primary")) or "#1677ff"
    canvas = get_first_color(data, ("colors", "canvas"), ("colors", "background")) or ("#161616" if is_dark else "#ffffff")
    surface_1 = get_first_color(data, ("colors", "surface-1"), ("colors", "surface-soft"), ("colors", "surface"), ("colors", "card"))
    ink = get_first_color(data, ("colors", "ink"), ("colors", "foreground"))
    ink_muted = get_first_color(data, ("colors", "ink-muted"), ("colors", "body"), ("colors", "muted-foreground"), ("colors", "muted"))
    ink_subtle = get_first_color(data, ("colors", "ink-subtle"), ("colors", "ink-tertiary"), ("colors", "body-soft"), ("colors", "muted-soft"))
    hairline = get_first_color(data, ("colors", "hairline"), ("colors", "border"))
    success = get_first_color(data, ("colors", "semantic-success"), ("colors", "semantic-up"), ("colors", "success"))
    error = get_first_color(data, ("colors", "semantic-error"), ("colors", "semantic-down"), ("colors", "destructive"), ("colors", "error"))
    warning = get_first_color(data, ("colors", "semantic-warning"), ("colors", "warning"))
    info = get_first_color(data, ("colors", "semantic-info"), ("colors", "info"))

    # Typography
    font_family = get_font_stack(data)
    font_size = get_font_size_px(data, "body", 14)
    font_size_sm = get_font_size_px(data, "body-sm", 12)
    heading_weight = get_font_weight(data, "headline", 400)

    # Rounded
    border_radius = get_component_rounded(data, "md", 6)
    border_radius_sm = get_rounded_value(data, "sm", 4)
    border_radius_lg = get_rounded_value(data, "lg", 8)

    # Determine hover color
    primary_hover = get_first_color(data, ("colors", "primary-hover"), ("colors", "blue-hover"))
    if not primary_hover:
        # Lighten primary by 15%
        primary_hover = lighten_color(primary, 0.15)

    # Determine active color
    primary_active = get_first_color(data, ("colors", "primary-active"), ("colors", "blue-80"))
    if not primary_active:
        primary_active = darken_color(primary, 0.15)

    # Surface defaults
    if not surface_1:
        surface_1 = "#f4f4f4" if not is_dark else "#1f232b"
    if not ink:
        ink = "#161616" if not is_dark else "#f7f8f8"
    if not ink_muted:
        ink_muted = "#525252" if not is_dark else "#d0d6e0"
    if not ink_subtle:
        ink_subtle = "#8c8c8c" if not is_dark else "#8a8f98"
    if not hairline:
        hairline = "#e0e0e0" if not is_dark else "#23252a"
    if not success:
        success = "#52c41a"
    if not error:
        error = "#ff4d4f"
    if not warning:
        warning = "#faad14"
    if not info:
        info = primary

    algorithm = "darkAlgorithm" if is_dark else "defaultAlgorithm"

    ts_content = f"""/**
 * {company_name} theme for Ant Design v5
 * Auto-generated from design-refs/{'internal' if data.get('_internal') else 'public'}/{company_name}/DESIGN.md
 *
 * Usage:
 *   import {{ {camel_case(company_name)}Theme }} from './themes/{company_name}';
 *   <ConfigProvider theme={{{camel_case(company_name)}Theme}}><App /></ConfigProvider>
 */

import type {{ ThemeConfig }} from 'antd';

export const {camel_case(company_name)}Theme: ThemeConfig = {{
  algorithm: theme.{algorithm},
  token: {{
    // Colors
    colorPrimary: '{primary}',
    colorBgContainer: '{canvas}',
    colorBgLayout: '{surface_1}',
    colorBgElevated: '{surface_1}',
    colorText: '{ink}',
    colorTextSecondary: '{ink_muted}',
    colorTextTertiary: '{ink_subtle}',
    colorBorder: '{hairline}',
    colorBorderSecondary: '{hairline}',
    colorSuccess: '{success}',
    colorError: '{error}',
    colorWarning: '{warning}',
    colorInfo: '{info}',
    colorLink: '{primary}',
    colorLinkHover: '{primary_hover}',
    colorLinkActive: '{primary_active}',

    // Typography
    fontFamily: "{font_family}",
    fontSize: {font_size},
    fontSizeSM: {font_size_sm},
    fontWeightStrong: {heading_weight},

    // Border
    borderRadius: {border_radius},
    borderRadiusSM: {border_radius_sm},
    borderRadiusLG: {border_radius_lg},

    // Control
    controlHeight: 32,
    controlHeightLG: 40,
    controlHeightSM: 24,
  }},
  components: {{
    Button: {{
      borderRadius: {border_radius},
      controlHeight: 32,
      fontWeight: {get_font_weight(data, "button", 400)},
    }},
    Input: {{
      borderRadius: {border_radius},
    }},
    Card: {{
      borderRadiusLG: {border_radius_lg},
    }},
    Table: {{
      borderRadiusLG: {border_radius_lg},
    }},
    Modal: {{
      borderRadiusLG: {border_radius_lg},
    }},
    Tag: {{
      borderRadiusSM: {border_radius_sm},
    }},
  }},
}};
"""
    return ts_content


def convert_tailwind(data, company_name):
    """Convert DESIGN.md tokens to Tailwind/shadcn CSS variables."""
    colors = data.get("colors", {})
    is_dark = is_dark_color(get_first_color(data, ("colors", "canvas"), ("colors", "background")))

    # Color mapping — shadcn variable names; keys nested under "colors:" in YAML
    primary = get_first_color(data, ("colors", "primary")) or "#0f62fe"
    canvas = get_first_color(data, ("colors", "canvas"), ("colors", "background")) or ("#161616" if is_dark else "#ffffff")
    surface_1 = get_first_color(data, ("colors", "surface-1"), ("colors", "surface-soft"), ("colors", "surface"), ("colors", "card"))
    ink = get_first_color(data, ("colors", "ink"), ("colors", "foreground"))
    ink_muted = get_first_color(data, ("colors", "ink-muted"), ("colors", "body"), ("colors", "muted-foreground"), ("colors", "muted"))
    ink_subtle = get_first_color(data, ("colors", "ink-subtle"), ("colors", "ink-tertiary"), ("colors", "body-soft"), ("colors", "muted-soft"))
    hairline = get_first_color(data, ("colors", "hairline"), ("colors", "border"))
    success = get_first_color(data, ("colors", "semantic-success"), ("colors", "semantic-up"), ("colors", "success"))
    error = get_first_color(data, ("colors", "semantic-error"), ("colors", "semantic-down"), ("colors", "destructive"), ("colors", "error"))
    warning = get_first_color(data, ("colors", "semantic-warning"), ("colors", "warning"))
    on_primary = get_first_color(data, ("colors", "on-primary")) or "#ffffff"

    # Surface defaults
    if not surface_1:
        surface_1 = "#f4f4f4" if not is_dark else "#1f232b"
    if not ink:
        ink = "#161616" if not is_dark else "#f7f8f8"
    if not ink_muted:
        ink_muted = "#525252" if not is_dark else "#d0d6e0"
    if not ink_subtle:
        ink_subtle = "#8c8c8c" if not is_dark else "#8a8f98"
    if not hairline:
        hairline = "#e0e0e0" if not is_dark else "#23252a"
    if not success:
        success = "#22c55e"
    if not error:
        error = "#ef4444"
    if not warning:
        warning = "#f59e0b"

    # Typography
    font_family = get_font_stack(data)
    font_size_base = get_font_size_px(data, "body", 16)
    body_weight = get_font_weight(data, "body", 400)
    heading_weight = get_font_weight(data, "headline", 400)

    # Rounded
    radius = get_component_rounded(data, "md", 8)
    radius_sm = get_rounded_value(data, "sm", 4)
    radius_lg = get_rounded_value(data, "lg", 12)

    # Map to HSL for shadcn convention (shadcn uses HSL)
    # But for simplicity and directness, we use hex values
    css_content = f"""/**
 * {company_name} theme for shadcn/ui + Tailwind CSS
 * Auto-generated from design-refs/{'internal' if data.get('_internal') else 'public'}/{company_name}/DESIGN.md
 *
 * Usage:
 *   Import this file in your globals.css or tailwind.css
 *   @import './themes/{company_name}.css';
 *
 *   Or copy the :root block into your existing globals.css
 */

:root {{
  /* Brand */
  --primary: {primary};
  --primary-foreground: {on_primary};

  /* Backgrounds */
  --background: {canvas};
  --foreground: {ink};
  --card: {surface_1};
  --card-foreground: {ink};
  --popover: {canvas};
  --popover-foreground: {ink};
  --muted: {surface_1};
  --muted-foreground: {ink_muted};

  /* Borders */
  --border: {hairline};
  --input: {hairline};
  --ring: {primary};

  /* Semantic */
  --destructive: {error};
  --destructive-foreground: {on_primary};
  --success: {success};
  --warning: {warning};

  /* Typography */
  --font-sans: {font_family};
  --font-size-base: {font_size_base}px;
  --font-weight-body: {body_weight};
  --font-weight-heading: {heading_weight};

  /* Border Radius */
  --radius: {radius}px;
  --radius-sm: {radius_sm}px;
  --radius-lg: {radius_lg}px;

  /* Accented */
  --accent: {surface_1};
  --accent-foreground: {ink};
  --secondary: {surface_1};
  --secondary-foreground: {ink};
}}

/* Dark mode override (if the theme is dark-first) */
{'@media (prefers-color-scheme: light) {' if is_dark else '/* No dark-first override needed */'}
{f'  :root {{' if is_dark else ''}
{f'    --background: #ffffff;' if is_dark else ''}
{f'    --foreground: #161616;' if is_dark else ''}
{f'    --card: #f4f4f4;' if is_dark else ''}
{f'    --muted: #f4f4f4;' if is_dark else ''}
{f'    --muted-foreground: #525252;' if is_dark else ''}
{f'    --border: #e0e0e0;' if is_dark else ''}
{f'    --input: #e0e0e0;' if is_dark else ''}
{f'  }}' if is_dark else ''}
{'}' if is_dark else ''}

/* Tailwind config extension */
/*
Add to tailwind.config.ts:

  theme: {{
    extend: {{
      colors: {{
        primary: 'var(--primary)',
        'primary-foreground': 'var(--primary-foreground)',
        background: 'var(--background)',
        foreground: 'var(--foreground)',
        card: 'var(--card)',
        'card-foreground': 'var(--card-foreground)',
        muted: 'var(--muted)',
        'muted-foreground': 'var(--muted-foreground)',
        border: 'var(--border)',
        input: 'var(--input)',
        ring: 'var(--ring)',
        destructive: 'var(--destructive)',
        accent: 'var(--accent)',
        'accent-foreground': 'var(--accent-foreground)',
        secondary: 'var(--secondary)',
        'secondary-foreground': 'var(--secondary-foreground)',
        success: 'var(--success)',
        warning: 'var(--warning)',
      }},
      borderRadius: {{
        lg: 'var(--radius-lg)',
        md: 'var(--radius)',
        sm: 'var(--radius-sm)',
      }},
      fontFamily: {{
        sans: 'var(--font-sans)',
      }},
    }},
  }},
*/
"""
    return css_content


def camel_case(name):
    """Convert company name to camelCase for TypeScript variable."""
    # Handle special cases
    name_map = {
        "linear.app": "linear",
        "mistral.ai": "mistralAI",
        "x.ai": "xAI",
        "opencode.ai": "openCodeAI",
        "bmw-m": "bmwM",
        "theverge": "theVerge",
        "runwayml": "runwayML",
    }
    if name in name_map:
        return name_map[name]

    parts = name.replace("-", " ").replace(".", " ").split()
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:])


def lighten_color(hex_color, amount):
    """Lighten a hex color by amount (0-1)."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = min(255, int(r + (255 - r) * amount))
        g = min(255, int(g + (255 - g) * amount))
        b = min(255, int(b + (255 - b) * amount))
        return f"#{r:02x}{g:02x}{b:02x}"
    except (ValueError, IndexError):
        return hex_color


def darken_color(hex_color, amount):
    """Darken a hex color by amount (0-1)."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = max(0, int(r * (1 - amount)))
        g = max(0, int(g * (1 - amount)))
        b = max(0, int(b * (1 - amount)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except (ValueError, IndexError):
        return hex_color


def list_companies():
    """List all available companies with their clusters."""
    clusters = {}
    # Read CLUSTERS from generate-preview.py mapping
    try:
        preview_path = os.path.join(BASE_DIR, "scripts", "generate-preview.py")
        with open(preview_path, "r") as f:
            content = f.read()
        # Extract CLUSTERS dict
        match = re.search(r"CLUSTERS\s*=\s*\{(.+?)\}", content, re.DOTALL)
        if match:
            cluster_text = match.group(1)
            current_cluster = None
            for line in cluster_text.split("\n"):
                line = line.strip().rstrip(",")
                # Match cluster key line like "dark-minimal": [
                cluster_match = re.match(r'^["\']?([\w-]+)["\']?\s*:\s*\[', line)
                if cluster_match:
                    current_cluster = cluster_match.group(1)
                    # Companies might be on the same line after the [
                    # Strip the key part first, then find quoted strings
                    after_bracket = line.split("[", 1)[-1] if "[" in line else ""
                    companies = re.findall(r'["\']([^"\']+)["\']', after_bracket)
                    if current_cluster and companies:
                        clusters[current_cluster] = companies
                elif current_cluster and ('"' in line or "'" in line):
                    # Skip lines that look like cluster keys
                    if re.match(r'^["\']?[\w-]+["\']?\s*:\s*\[', line):
                        continue
                    companies = re.findall(r'["\']([^"\']+)["\']', line)
                    if companies:
                        clusters.setdefault(current_cluster, []).extend(companies)
    except Exception:
        pass

    # Fallback: scan directories
    if not clusters:
        for d in sorted(os.listdir(DESIGN_REFS_PUBLIC)):
            if d.startswith("."):
                continue
            design_path = os.path.join(DESIGN_REFS_PUBLIC, d, "DESIGN.md")
            if os.path.exists(design_path):
                clusters.setdefault("uncategorized", []).append(d)

    # Scan internal
    internal = []
    if os.path.exists(DESIGN_REFS_INTERNAL):
        for d in sorted(os.listdir(DESIGN_REFS_INTERNAL)):
            if d.startswith("."):
                continue
            design_path = os.path.join(DESIGN_REFS_INTERNAL, d, "DESIGN.md")
            if os.path.exists(design_path):
                internal.append(d)

    print("Available companies:\n")
    for cluster, companies in sorted(clusters.items()):
        print(f"  [{cluster}] ({len(companies)} companies)")
        for c in companies:
            print(f"    - {c}")
        print()

    if internal:
        print(f"  [internal] ({len(internal)} companies)")
        for c in internal:
            print(f"    - {c}")
        print()

    print(f"Total: {sum(len(v) for v in clusters.values())} public + {len(internal)} internal")


def main():
    parser = argparse.ArgumentParser(
        description="Convert DESIGN.md tokens to Ant Design or Tailwind theme files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 scripts/convert-tokens.py ibm --format antd
  python3 scripts/convert-tokens.py coinbase --format tailwind
  python3 scripts/convert-tokens.py linear --format antd
  python3 scripts/convert-tokens.py --list
        """,
    )
    parser.add_argument("company", nargs="?", help="Company directory name (e.g., ibm, coinbase, linear.app)")
    parser.add_argument("--format", "-f", choices=["antd", "tailwind"], help="Output format")
    parser.add_argument("--internal", action="store_true", help="Look in design-refs/internal/ instead of public/")
    parser.add_argument("--list", action="store_true", help="List all available companies")
    parser.add_argument("--output", "-o", help="Output file path (default: themes/{company}.{ts|css})")

    args = parser.parse_args()

    if args.list:
        list_companies()
        return

    if not args.company:
        parser.error("Please specify a company name. Use --list to see all available companies.")

    if not args.format:
        parser.error("Please specify --format antd or --format tailwind")

    # Find DESIGN.md
    if args.internal:
        design_path = os.path.join(DESIGN_REFS_INTERNAL, args.company, "DESIGN.md")
    else:
        design_path = os.path.join(DESIGN_REFS_PUBLIC, args.company, "DESIGN.md")

    if not os.path.exists(design_path):
        print(f"Error: DESIGN.md not found at {design_path}")
        print("Use --list to see all available companies, or --internal for internal projects.")
        sys.exit(1)

    # Parse
    data = parse_design_md(design_path)
    if not data:
        print(f"Error: Could not parse YAML frontmatter from {design_path}")
        sys.exit(1)

    data["_internal"] = args.internal
    company_name = args.company

    # Convert
    if args.format == "antd":
        content = convert_antd(data, company_name)
        ext = "ts"
    else:
        content = convert_tailwind(data, company_name)
        ext = "css"

    # Output
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if args.output:
        output_path = args.output
    else:
        output_path = os.path.join(OUTPUT_DIR, f"{company_name}.{ext}")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"✓ Generated {args.format} theme for {company_name}")
    print(f"  Output: {output_path}")
    print(f"  Is dark: {is_dark_color(get_first_color(data, ('colors', 'canvas'), ('colors', 'background')))}")
    print(f"  Primary: {get_first_color(data, ('colors', 'primary'))}")
    print(f"  Border radius: {get_component_rounded(data, 'md', 8)}px")


if __name__ == "__main__":
    main()