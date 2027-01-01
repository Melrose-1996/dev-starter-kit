"""离线检查 pelican-bicycle.html 的编码、SVG、动画机制和控件契约。"""

import codecs
from html.parser import HTMLParser
import math
import os
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET


PAGE = Path(__file__).with_name("pelican-bicycle.html")
SVG_NS = "http://www.w3.org/2000/svg"
LAYERS = {
    "scene-sky", "scene-clouds", "scene-ocean", "scene-road", "ground-shadow",
    "pelican", "pelican-wing", "pelican-pouch", "pelican-leg-near",
    "pelican-leg-far", "bicycle", "bike-frame", "front-wheel", "rear-wheel",
    "crankset", "debug-overlay",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class DemoHTML(HTMLParser):
    """记录实际标签，避免把注释、脚本文本中的假控件当作页面元素。"""

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.buttons = []
        self.references = set()
        self.script = []
        self.style = []
        self.capture = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if "id" in attr:
            require(attr["id"] not in self.ids, f"重复 ID: {attr['id']}")
            self.ids.add(attr["id"])
        for name, value in attrs:
            if name in {"src", "srcset", "href", "xlink:href", "poster", "data", "background"}:
                require(value and value.startswith("#"), f"非内联资源: {tag} {name}")
                self.references.add(value[1:])
        require(tag not in {"iframe", "object", "embed", "base", "link"}, f"禁止外部载入: {tag}")
        if tag == "button":
            require(attr.get("type") == "button" and "disabled" not in attr, "按钮不可用")
            self.capture = []
            self.buttons.append((attr, self.capture))
        elif tag == "script":
            self.capture = self.script
        elif tag == "style":
            self.capture = self.style

    def handle_data(self, data):
        if self.capture is not None:
            self.capture.append(data)

    def handle_endtag(self, tag):
        if tag in {"button", "script", "style"}:
            self.capture = None


def check_offline(page):
    raw = page.read_bytes()
    require(not raw.startswith(codecs.BOM_UTF8), "UTF-8 文件不能带 BOM")
    html = raw.decode("utf-8")
    require(re.search(r'<meta\s+charset=["\']utf-8["\']', html, re.I), "缺少 UTF-8 声明")
    content = html.replace(f'xmlns="{SVG_NS}"', "")
    require(not re.search(r"https?://", content, re.I), "发现 HTTP(S) 外链")
    require(not re.search(r"@import\b|\b(?:fetch|import|XMLHttpRequest|WebSocket)\s*\(", html, re.I),
            "禁止运行时加载外部资源")
    doc = DemoHTML()
    doc.feed(html)
    doc.close()
    for url in re.findall(r"url\s*\(([^)]*)\)", html, re.I):
        ref = url.strip().strip("\"'")
        require(ref.startswith("#"), f"非内联 CSS/SVG 资源: {ref}")
        doc.references.add(ref[1:])
    missing = doc.references - doc.ids
    require(not missing, f"未定义的片段引用: {sorted(missing)}")
    require(doc.style and doc.script, "缺少内联 CSS 或脚本")
    return html, doc


def check_svg(html):
    fragments = re.findall(r"<svg\b.*?</svg>", html, re.S)
    require(len(fragments) == len(re.findall(r"<svg\b", html)) == html.count("</svg>"),
            "SVG 标签未闭合")
    roots = [ET.fromstring(fragment) for fragment in fragments]
    stages = [root for root in roots if root.get("id") == "stage"]
    require(len(stages) == 1, "需要一个主舞台 SVG")
    stage = stages[0]
    require(stage.tag == f"{{{SVG_NS}}}svg", "主舞台缺少 SVG 命名空间")
    box = [float(n) for n in re.split(r"[ ,]+", stage.get("viewBox", "").strip())]
    require(len(box) == 4 and all(map(math.isfinite, box)) and min(box[2:]) > 0, "无效 viewBox")
    layers = {node.get("id"): node for node in stage.iter() if node.get("id")}
    missing = LAYERS - layers.keys()
    require(not missing, f"缺少 SVG 图层: {sorted(missing)}")
    for name in LAYERS:
        require(len(layers[name]) > 0, f"空图层: {name}")
    for side in ("near", "far"):
        refs = [node.get("href") for node in layers[side + "-contact"]]
        require(refs == ["#pedal", "#foot"], f"{side} 足与脚踏未共用定位组")
    return layers


def check_motion(doc, layers):
    script = re.sub(r"//[^\n]*|/\*.*?\*/", "", "".join(doc.script), flags=re.S)
    js = re.sub(r"\s+", "", script).replace("'", '"')
    limit = re.search(r"dt=(?:Math.max\(0,)?Math.min\(\(now-lastTime\)/1000,([.\d]+)\)", js)
    require(limit and 0 < float(limit[1]) <= 0.1, "缺少有效的帧间隔上限")
    require('setAttribute("transform", `rotate(${degrees} ${cx} ${cy})`)' in script,
            "SVG 旋转必须指定轴心")
    for mechanism, parts in {
        "帧循环": ("functionframe(now)", "requestAnimationFrame(frame)", "cancelAnimationFrame(frameId)",
                  "state.phase+=dt*state.speed", "theta=state.phase", "degrees=theta*360/tau"),
        "轮轴旋转": ("wheelAngle=degrees*gear", 'rotate("chainring",degrees%360,crank.x,crank.y)'),
        "左右脚踏": ('drawLeg("near",theta,lift)', 'drawLeg("far",theta+Math.PI,lift)',
                    "crank.x+crank.radius*Math.cos(angle)", "crank.y+crank.radius*Math.sin(angle)",
                    'translate(side+"-contact",pedal.x,pedal.y)'),
        "双段逆运动学": ("ankle={x:pedal.x-", "y:pedal.y-", "knee=solveKnee(hip,ankle)",
                     "Math.hypot(dx,dy)", "L${knee.x}${knee.y}L${ankle.x}${ankle.y}",
                     "(thigh**2-shin**2+distance**2)/(2*distance)",
                     "Math.sqrt(Math.max(0,thigh**2-along**2))",
                     "dx*along+dy*height", "dy*along-dx*height", 'byId(side+"-leg").setAttribute("d",path)'),
        "减少动态效果": ('matchMedia("(prefers-reduced-motion:reduce)")',
                       "paused:reducedMotion.matches", "setPaused(state.paused)"),
        "播放与快捷键": ('byId("play").addEventListener("click",()=>setPaused(!state.paused)',
                       'addEventListener("keydown"', 'event.code!=="Space"', "if(!event.repeat)setPaused(!state.paused)"),
        "速度与主题": ('bindOptions("speeds"', "Number(button.dataset.speed)",
                    'bindOptions("themes"', 'byId("stage").setAttribute("data-theme",state.theme)'),
        "辅助线开关": ('byId("debug").addEventListener("click"', "state.showDebug=!state.showDebug",
                     'byId("debug-overlay").classList.toggle("visible",state.showDebug)'),
    }.items():
        for part in parts:
            require(part in js, f"缺少{mechanism}逻辑: {part}")
    for name in ("front-wheel", "rear-wheel"):
        wheel = layers[name].find(f"{{{SVG_NS}}}use[@href='#wheel']")
        require(wheel is not None, f"{name} 缺少车轮图形")
        cx, cy = wheel.get("x"), wheel.get("y")
        require(f'rotate("{name}",wheelAngle,{cx},{cy})' in js, f"{name} 旋转中心与轮毂不符")
    require(re.search(r"#debug-overlay\s*\{\s*display:\s*none", "".join(doc.style)), "辅助线应默认隐藏")


def check_controls(doc):
    buttons = [(attrs, "".join(text).strip()) for attrs, text in doc.buttons]
    named = {a["id"]: (a, label) for a, label in buttons if "id" in a}
    play, label = named["play"]
    require(label in {"Play", "Pause"} and play.get("aria-keyshortcuts") == "Space", "播放按钮异常")
    debug, label = named["debug"]
    require(label == "Show IK / Hubs" and debug.get("role") == "switch"
            and debug.get("aria-checked") == "false", "IK 开关或初始状态异常")
    for key, expected in {
        "data-speed": {"0.5": ("0.5x", "false"), "1": ("1x", "true"), "2": ("2x", "false")},
        "data-theme": {"day": ("Day", "true"), "sunset": ("Sunset", "false")},
    }.items():
        options = {a[key]: (label, a.get("aria-pressed")) for a, label in buttons if key in a}
        require(options == expected, f"{key} 选项、标签或默认状态异常")
    require({"velocity", "cadence", "speeds", "themes"} <= doc.ids, "缺少读数或选项组")


def verify(page):
    html, doc = check_offline(page)
    layers = check_svg(html)
    check_motion(doc, layers)
    check_controls(doc)


if __name__ == "__main__":
    try:
        verify(PAGE)
    except ImportError as error:
        # 部分 macOS Python 与系统 Expat 不匹配。仅重试一次，仍由 ElementTree 严格解析。
        python = shutil.which("python3", path=os.defpath)
        if sys.platform == "darwin" and "expat" in str(error).lower() and python and not sys.flags.isolated:
            print("当前 Python 的 Expat 不可用，改用系统 Python 3 校验。", file=sys.stderr)
            os.execv(python, [python, "-I", "-W", "error", "-B", __file__])
        raise
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        sys.exit(f"L1 FAIL — {error}")
    print("L1 PASS — UTF-8 无 BOM、离线资源、SVG 图层、动画联动与交互控件")
