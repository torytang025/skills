#!/usr/bin/env python3
"""Folio Editorial Paper Video Composer (folio-video-studio v1.0.0).

Zero third-party Python dependencies (Python 3.9+ stdlib only).
Minimal, non-prescriptive Editorial Paper visual container for mobile, Web, IDE,
and terminal screen recordings. Every optional copy slot (intro, outro, eyebrow,
subtitle, desc, pill, log_lines, callout) collapses cleanly into calm paper
whitespace when omitted—zero forced filler boxes.

Supported layouts (meta.layout):
  - auto             : portrait-split when src_h > src_w, else landscape-stage
  - portrait-split   : 1920x1080 16:9 two-column (left phone + right Editorial rail)
  - landscape-stage  : 1920x1080 16:9 stage (main Web/IDE viewport + right rail + optional bottom detail)
  - portrait-compact : 1080x1920 9:16 vertical share (top phone + bottom active card)
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


FPS = 30
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
]

EDITORIAL_TOKENS_CSS = """
:root {
  --diag-bg: hsl(42 22% 97%);
  --diag-dot: hsl(34 10% 22% / 0.10);
  --diag-fg: hsl(30 10% 18%);
  --diag-muted: hsl(32 7% 46%);
  --diag-band: hsl(40 16% 94%);
  --diag-band-border: hsl(36 11% 82%);

  --diag-node-bg: hsl(42 35% 99.5%);
  --diag-node-stroke: hsl(36 11% 83%);
  --diag-node-fg: hsl(30 10% 18%);

  --diag-sub-bg: hsl(40 18% 95.5%);
  --diag-sub-stroke: hsl(36 10% 86%);
  --diag-sub-fg: hsl(30 8% 38%);

  --diag-code-bg: hsl(38 16% 92.5%);
  --diag-code-stroke: hsl(36 12% 81%);
  --diag-code-fg: hsl(30 12% 24%);

  --diag-focus-bg: hsl(152 24% 96.5%);
  --diag-focus-stroke: hsl(154 28% 40%);

  --diag-blue-bg: hsl(204 32% 93.5%);
  --diag-blue-stroke: hsl(204 24% 74%);
  --diag-blue-fg: hsl(206 36% 30%);

  --diag-green-bg: hsl(152 26% 92%);
  --diag-green-stroke: hsl(152 22% 69%);
  --diag-green-fg: hsl(154 34% 26%);

  --diag-red-bg: hsl(12 36% 94%);
  --diag-red-stroke: hsl(12 28% 74%);
  --diag-red-fg: hsl(12 38% 35%);

  --diag-purple-bg: hsl(268 24% 94%);
  --diag-purple-stroke: hsl(268 20% 74%);
  --diag-purple-fg: hsl(268 28% 34%);

  --diag-amber-bg: hsl(38 40% 92.5%);
  --diag-amber-stroke: hsl(36 30% 70%);
  --diag-amber-fg: hsl(34 40% 30%);

  --diag-shadow: hsl(30 14% 16% / 0.06);
  --diag-shadow-lg: hsl(30 14% 16% / 0.11);
}

[data-theme="dark"] {
  --diag-bg: hsl(30 6% 10%);
  --diag-dot: hsl(40 16% 90% / 0.09);
  --diag-fg: hsl(40 14% 92%);
  --diag-muted: hsl(34 6% 60%);
  --diag-band: hsl(30 6% 12.5%);
  --diag-band-border: hsl(32 6% 24%);

  --diag-node-bg: hsl(30 6% 16.5%);
  --diag-node-stroke: hsl(32 6% 27%);
  --diag-node-fg: hsl(40 14% 92%);

  --diag-sub-bg: hsl(30 6% 14%);
  --diag-sub-stroke: hsl(32 6% 23%);
  --diag-sub-fg: hsl(36 8% 72%);

  --diag-code-bg: hsl(30 7% 11.5%);
  --diag-code-stroke: hsl(34 7% 22%);
  --diag-code-fg: hsl(38 14% 84%);

  --diag-focus-bg: hsl(154 18% 17.5%);
  --diag-focus-stroke: hsl(152 38% 58%);

  --diag-blue-bg: hsl(206 24% 20%);
  --diag-blue-stroke: hsl(206 28% 42%);
  --diag-blue-fg: hsl(204 52% 82%);

  --diag-green-bg: hsl(154 22% 18.5%);
  --diag-green-stroke: hsl(152 24% 40%);
  --diag-green-fg: hsl(150 40% 80%);

  --diag-red-bg: hsl(12 24% 20%);
  --diag-red-stroke: hsl(12 30% 44%);
  --diag-red-fg: hsl(14 48% 82%);

  --diag-purple-bg: hsl(270 18% 21%);
  --diag-purple-stroke: hsl(268 24% 44%);
  --diag-purple-fg: hsl(268 38% 83%);

  --diag-amber-bg: hsl(36 24% 19.5%);
  --diag-amber-stroke: hsl(36 30% 42%);
  --diag-amber-fg: hsl(38 50% 80%);

  --diag-shadow: hsl(0 0% 0% / 0.34);
  --diag-shadow-lg: hsl(0 0% 0% / 0.45);
}

* { box-sizing: border-box; margin: 0; padding: 0; }

html, body {
  overflow: hidden;
  background-color: var(--diag-bg);
  background-image: radial-gradient(circle, var(--diag-dot) 1.2px, transparent 1.2px);
  background-size: 16px 16px;
  color: var(--diag-fg);
  font-family: "PingFang SC", "Hiragino Sans GB", "Inter", "Noto Sans SC", "Noto Sans CJK SC", -apple-system, BlinkMacSystemFont, sans-serif;
  -webkit-font-smoothing: antialiased;
}

/* Pure Latin uses editorial serif; CJK/mixed uses PingFang SC / Noto Sans SC so Latin & CJK baselines align cleanly on macOS & Linux */
.heading-latin {
  font-family: "Newsreader", Georgia, "Times New Roman", serif;
}
.heading-cjk {
  font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Noto Sans CJK SC", -apple-system, BlinkMacSystemFont, sans-serif;
  font-feature-settings: "palt" 1;
}

.mono {
  font-family: "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, "PingFang SC", "Noto Sans SC", monospace;
}

.pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
  border: 1px solid var(--diag-node-stroke);
  background: var(--diag-node-bg);
  color: var(--diag-fg);
  white-space: nowrap;
}
.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  flex-shrink: 0;
}
.pill-sage, .pill-green {
  background: var(--diag-green-bg);
  border-color: var(--diag-green-stroke);
  color: var(--diag-green-fg);
}
.pill-blue {
  background: var(--diag-blue-bg);
  border-color: var(--diag-blue-stroke);
  color: var(--diag-blue-fg);
}
.pill-amber {
  background: var(--diag-amber-bg);
  border-color: var(--diag-amber-stroke);
  color: var(--diag-amber-fg);
}
.pill-red {
  background: var(--diag-red-bg);
  border-color: var(--diag-red-stroke);
  color: var(--diag-red-fg);
}
.pill-purple {
  background: var(--diag-purple-bg);
  border-color: var(--diag-purple-stroke);
  color: var(--diag-purple-fg);
}
"""


def find_chrome(override: Optional[str]) -> str:
    if override:
        if Path(override).exists():
            return override
        raise FileNotFoundError(f"Chrome binary not found at --chrome={override}")
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("No headless Chrome/Chromium binary found. Pass --chrome <path>.")


def read_png_size(path: Path) -> Tuple[int, int]:
    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")
    w, h = struct.unpack(">II", header[16:24])
    return w, h


def probe_video(video_path: Path) -> Dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration:stream_tags=rotate:stream_side_data=rotation:format=duration",
        "-of", "json",
        str(video_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    stream = data["streams"][0]
    w = int(stream["width"])
    h = int(stream["height"])
    rot = 0
    tags = stream.get("tags") or {}
    if "rotate" in tags:
        try:
            rot = int(tags["rotate"])
        except ValueError:
            rot = 0
    for sd in stream.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                rot = int(sd["rotation"])
            except ValueError:
                pass
    if abs(rot) % 180 == 90:
        w, h = h, w
    dur_str = stream.get("duration") or (data.get("format") or {}).get("duration") or "0"
    duration = float(dur_str)
    return {"width": w, "height": h, "duration": duration, "rotation": rot}


def resolve_layout(requested: str, src_w: int, src_h: int) -> str:
    req = (requested or "auto").strip().lower()
    if req == "auto":
        return "portrait-split" if src_h > src_w else "landscape-stage"
    if req not in ("portrait-split", "landscape-stage", "portrait-compact"):
        raise ValueError(f"Unsupported meta.layout '{requested}'. Expected auto, portrait-split, landscape-stage, or portrait-compact.")
    return req


def canvas_size_for_layout(layout: str) -> Tuple[int, int]:
    if layout == "portrait-compact":
        return 1080, 1920
    return 1920, 1080


def heading_cls(text: str) -> str:
    return "heading-cjk" if CJK_RE.search(text or "") else "heading-latin"


def any_segment_has_bottom_detail(sb: Dict[str, Any]) -> bool:
    for seg in sb.get("segments") or []:
        if seg.get("log_lines") or seg.get("callout"):
            return True
    return False


def compute_video_geometry(layout: str, src_w: int, src_h: int, has_bottom_detail: bool = False) -> Dict[str, int]:
    """Compute exact even-integer viewport rectangle for the chosen layout."""
    if layout == "portrait-split":
        max_w, max_h = 446, 888
        center_x, center_y = 340, 540
        bezel, radius = 12, 24
    elif layout == "landscape-stage":
        max_w = 1176 if has_bottom_detail else 1220
        max_h = 636 if has_bottom_detail else 780
        center_y = 492 if has_bottom_detail else 556
        bezel, radius = 10, 14
        scale = min(max_w / src_w, max_h / src_h)
        vid_w = max(2, int(round(src_w * scale)) & ~1)
        vid_h = max(2, int(round(src_h * scale)) & ~1)
        vid_x = (56 + bezel) & ~1
        vid_y = (center_y - vid_h // 2) & ~1
        return {
            "vid_x": vid_x,
            "vid_y": vid_y,
            "vid_w": vid_w,
            "vid_h": vid_h,
            "bezel": bezel,
            "radius": radius,
            "frame_x": vid_x - bezel,
            "frame_y": vid_y - bezel,
            "frame_w": vid_w + bezel * 2,
            "frame_h": vid_h + bezel * 2,
        }
    else:  # portrait-compact (1080x1920)
        max_w, max_h = 760, 1380
        center_x, center_y = 540, 816
        bezel, radius = 12, 24

    scale = min(max_w / src_w, max_h / src_h)
    vid_w = max(2, int(round(src_w * scale)) & ~1)
    vid_h = max(2, int(round(src_h * scale)) & ~1)
    vid_x = (center_x - vid_w // 2) & ~1
    vid_y = (center_y - vid_h // 2) & ~1
    return {
        "vid_x": vid_x,
        "vid_y": vid_y,
        "vid_w": vid_w,
        "vid_h": vid_h,
        "bezel": bezel,
        "radius": radius,
        "frame_x": vid_x - bezel,
        "frame_y": vid_y - bezel,
        "frame_w": vid_w + bezel * 2,
        "frame_h": vid_h + bezel * 2,
    }


WEB_FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com" />'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
    "&family=JetBrains+Mono:wght@400;500;600;700"
    "&family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,500"
    '&family=Noto+Sans+SC:wght@400;500;600;700&display=swap" rel="stylesheet" />'
)


def render_html_to_png(chrome: str, html_str: str, out_png: Path, cw: int, ch: int, tmp_dir: Path) -> Tuple[int, int]:
    html_file = tmp_dir / f"{out_png.stem}.html"
    html_file.write_text(html_str, encoding="utf-8")
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--window-size={cw},{ch}",
    ]
    if "fonts.googleapis.com" in html_str:
        cmd.append("--virtual-time-budget=3000")
    cmd.extend([
        f"--screenshot={out_png}",
        html_file.as_uri(),
    ])
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not out_png.exists():
        cmd[1] = "--headless"
        res2 = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res2.returncode != 0 or not out_png.exists():
            raise RuntimeError(f"Chrome screenshot failed:\n{res.stderr}\n{res2.stderr}")
    return read_png_size(out_png)


def render_mask_html(cw: int, ch: int, vid_w: int, vid_h: int, radius: int) -> str:
    """Render rounded mask at top-left of full canvas (immune to Chrome min-width clamping)."""
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: {cw}px; height: {ch}px; background: #000000; overflow: hidden; }}
.screen {{ position: absolute; left: 0; top: 0; width: {vid_w}px; height: {vid_h}px; background: #ffffff; border-radius: {radius}px; }}
</style></head><body><div class="screen"></div></body></html>"""


def esc(text: Any) -> str:
    return html.escape(str(text or ""))


def pill_html(pill: Optional[Dict[str, Any]], extra_class: str = "") -> str:
    if not pill or not pill.get("label"):
        return ""
    label = esc(pill.get("label", ""))
    tone = re.sub(r"[^a-z]", "", str(pill.get("tone", "sage")).lower()) or "sage"
    return f'<span class="pill pill-{tone} mono {extra_class}"><span class="pill-dot"></span>{label}</span>'


def render_log_lines_html(log_lines: List[Any], max_lines: int = 6) -> str:
    out: List[str] = []
    for line in log_lines[:max_lines]:
        if isinstance(line, dict):
            k = esc(line.get("key", ""))
            v = esc(line.get("value", ""))
            out.append(f'<div class="log-line"><span class="log-k">{k}</span><span class="log-v">{v}</span></div>')
        else:
            out.append(f'<div class="log-line"><span class="log-v">{esc(line)}</span></div>')
    return "".join(out)


def build_intro_html(sb: Dict[str, Any], cw: int, ch: int, theme: str) -> str:
    """Minimal Editorial cover card: headline + optional subtitle (+ optional explicit chapters)."""
    meta = sb.get("meta", {})
    intro = meta.get("intro") or {}
    vertical = ch > cw
    eyebrow = esc(intro.get("eyebrow") if "eyebrow" in intro else meta.get("eyebrow", ""))
    title_raw = str(intro.get("title") or meta.get("title", ""))
    title = esc(title_raw)
    subtitle = esc(intro.get("subtitle") if "subtitle" in intro else meta.get("subtitle", ""))
    badge = intro.get("badge")
    chapters = intro.get("chapters") or []  # Strictly opt-in; never auto-stuffed

    chapters_html = ""
    if chapters:
        items = []
        for idx, ch_item in enumerate(chapters[:5]):
            label = esc(ch_item if isinstance(ch_item, str) else ch_item.get("title", ""))
            num = esc(f"{idx+1:02d}" if isinstance(ch_item, str) else ch_item.get("index", f"{idx+1:02d}"))
            items.append(f'<div class="ch-pill"><span class="ch-num mono">{num}</span><span>{label}</span></div>')
        chapters_html = f'<div class="ch-row">{"".join(items)}</div>'

    pad = "120px 84px" if vertical else "108px 148px"
    title_sz = "60px" if vertical else "68px"
    footer_left = esc(meta.get("device_label", ""))
    footer_right = esc(meta.get("footer_right", ""))
    has_footer = bool(footer_left or footer_right)

    return f"""<!DOCTYPE html>
<html data-theme="{esc(theme)}"><head><meta charset="utf-8">{WEB_FONTS_LINK}<style>
{EDITORIAL_TOKENS_CSS}
html, body {{ width: {cw}px; height: {ch}px; }}
.wrap {{
  width: {cw}px; height: {ch}px; padding: {pad};
  display: flex; flex-direction: column; justify-content: space-between;
}}
.top-meta {{ display: flex; align-items: center; justify-content: space-between; min-height: 28px; }}
.eyebrow {{ font-size: 15px; font-weight: 600; letter-spacing: 0.14em; color: var(--diag-muted); text-transform: uppercase; }}
.center {{ max-width: 1380px; }}
.accent-bar {{ width: 52px; height: 4px; border-radius: 999px; background: var(--diag-focus-stroke); margin-bottom: 28px; }}
.title {{ font-size: {title_sz}; line-height: 1.2; font-weight: 700; letter-spacing: -0.02em; color: var(--diag-fg); }}
.subtitle {{ font-size: 26px; line-height: 1.55; color: var(--diag-muted); margin-top: 22px; max-width: 1120px; font-weight: 400; }}
.ch-row {{ display: flex; flex-wrap: wrap; gap: 14px; margin-top: 44px; }}
.ch-pill {{
  display: inline-flex; align-items: center; gap: 10px;
  padding: 11px 18px; border-radius: 10px;
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  font-size: 17px; font-weight: 500; color: var(--diag-fg);
  box-shadow: 0 2px 6px var(--diag-shadow);
}}
.ch-num {{ font-size: 13px; font-weight: 700; color: var(--diag-green-fg); }}
.footer {{
  display: flex; justify-content: space-between; align-items: center;
  border-top: 1px solid var(--diag-band-border); padding-top: 20px;
  font-size: 13.5px; color: var(--diag-muted); letter-spacing: 0.06em;
}}
</style></head>
<body>
  <div class="wrap">
    <div class="top-meta">
      {f'<div class="eyebrow mono">{eyebrow}</div>' if eyebrow else '<div></div>'}
      {pill_html(badge)}
    </div>
    <div class="center">
      <div class="accent-bar"></div>
      {f'<h1 class="title {heading_cls(title_raw)}">{title}</h1>' if title else ''}
      {f'<p class="subtitle">{subtitle}</p>' if subtitle else ''}
      {chapters_html}
    </div>
    {f'<div class="footer mono"><span>{footer_left}</span><span>{footer_right}</span></div>' if has_footer else '<div></div>'}
  </div>
</body></html>"""


def build_outro_html(sb: Dict[str, Any], cw: int, ch: int, theme: str) -> str:
    """Clean single-column Editorial closing card (no duplicated two-column walls)."""
    meta = sb.get("meta", {})
    outro = meta.get("outro") or {}
    vertical = ch > cw
    eyebrow = esc(outro.get("eyebrow") if "eyebrow" in outro else meta.get("eyebrow", ""))
    headline_raw = str(outro.get("headline") or "")
    headline = esc(headline_raw)
    subtitle = esc(outro.get("subtitle") or "")
    badge = outro.get("badge")
    summary_items = outro.get("summary_items") or []
    log_lines = outro.get("log_lines") or []

    items_html = ""
    if summary_items:
        rows = "".join(
            f'<div class="sum-item"><span class="dot"></span><span class="sum-text">{esc(item)}</span></div>'
            for item in summary_items[:4]
        )
        items_html = f'<div class="sum-list">{rows}</div>'

    log_html = ""
    if log_lines:
        code_body = "\n".join(esc(line) for line in log_lines[:6])
        log_title = esc(outro.get("log_title", "RUN METADATA"))
        log_html = f'<div class="well"><div class="well-head mono">{log_title}</div><pre class="mono well-pre">{code_body}</pre></div>'

    pad = "120px 84px" if vertical else "108px 148px"
    footer_left = esc(meta.get("device_label", ""))
    footer_right = esc(meta.get("footer_right", ""))
    has_footer = bool(footer_left or footer_right)

    return f"""<!DOCTYPE html>
<html data-theme="{esc(theme)}"><head><meta charset="utf-8">{WEB_FONTS_LINK}<style>
{EDITORIAL_TOKENS_CSS}
html, body {{ width: {cw}px; height: {ch}px; }}
.wrap {{
  width: {cw}px; height: {ch}px; padding: {pad};
  display: flex; flex-direction: column; justify-content: space-between;
}}
.top-meta {{ display: flex; align-items: center; justify-content: space-between; min-height: 28px; }}
.eyebrow {{ font-size: 15px; font-weight: 600; letter-spacing: 0.14em; color: var(--diag-muted); text-transform: uppercase; }}
.main {{ max-width: 1180px; display: flex; flex-direction: column; gap: 26px; }}
.accent-bar {{ width: 52px; height: 4px; border-radius: 999px; background: var(--diag-focus-stroke); }}
.headline {{ font-size: 56px; line-height: 1.2; font-weight: 700; letter-spacing: -0.02em; color: var(--diag-fg); }}
.sub {{ font-size: 24px; line-height: 1.55; color: var(--diag-muted); max-width: 980px; }}
.sum-list {{ display: flex; flex-direction: column; gap: 14px; margin-top: 6px; }}
.sum-item {{ display: flex; align-items: baseline; gap: 16px; }}
.dot {{
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--diag-focus-stroke); flex-shrink: 0; transform: translateY(-2px);
}}
.sum-text {{ font-size: 21px; line-height: 1.5; color: var(--diag-fg); font-weight: 500; }}
.well {{
  background: var(--diag-code-bg); border: 1.5px solid var(--diag-code-stroke);
  border-radius: 12px; padding: 20px 24px; max-width: 920px; margin-top: 6px;
}}
.well-head {{
  font-size: 12px; letter-spacing: 0.1em; color: var(--diag-muted);
  font-weight: 700; margin-bottom: 12px; padding-bottom: 10px;
  border-bottom: 1px dashed var(--diag-band-border);
}}
.well-pre {{ font-size: 15px; line-height: 1.72; color: var(--diag-code-fg); white-space: pre-wrap; }}
.footer {{
  display: flex; justify-content: space-between; align-items: center;
  border-top: 1px solid var(--diag-band-border); padding-top: 20px;
  font-size: 13.5px; color: var(--diag-muted); letter-spacing: 0.06em;
}}
</style></head>
<body>
  <div class="wrap">
    <div class="top-meta">
      {f'<div class="eyebrow mono">{eyebrow}</div>' if eyebrow else '<div></div>'}
      {pill_html(badge)}
    </div>
    <div class="main">
      <div class="accent-bar"></div>
      {f'<h1 class="headline {heading_cls(headline_raw)}">{headline}</h1>' if headline else ''}
      {f'<p class="sub">{subtitle}</p>' if subtitle else ''}
      {items_html}
      {log_html}
    </div>
    {f'<div class="footer mono"><span>{footer_left}</span><span>{footer_right}</span></div>' if has_footer else '<div></div>'}
  </div>
</body></html>"""


def build_bottom_detail_html(cur: Dict[str, Any], t0: float, t1: float, show_timestamps: bool, max_lines: int = 5) -> str:
    """Optional bottom detail block: real log_lines OR single crisp callout. Returns empty string when omitted."""
    if cur.get("log_lines"):
        log_title = esc(cur.get("log_title", "LOG & STATE"))
        log_html = render_log_lines_html(cur.get("log_lines") or [], max_lines=max_lines)
        win_html = f'<span class="step-time mono">{t0:04.1f}s – {t1:04.1f}s</span>' if show_timestamps else ""
        return f"""
      <div class="log-well">
        <div class="log-header">
          <span class="log-title mono">{log_title}</span>
          {win_html}
        </div>
        <div class="log-body mono">{log_html}</div>
      </div>"""

    callout = cur.get("callout")
    if callout:
        if isinstance(callout, str):
            c_label, c_text = "", esc(callout)
        else:
            c_label = esc(callout.get("label", ""))
            c_text = esc(callout.get("text", ""))
        if c_text:
            return f"""
      <div class="callout-box">
        {f'<div class="callout-label mono">{c_label}</div>' if c_label else ''}
        <div class="callout-text">{c_text}</div>
      </div>"""
    return ""


def build_portrait_split_html(
    sb: Dict[str, Any],
    seg_idx: int,
    geom: Dict[str, int],
    total_duration: float,
    theme: str,
) -> str:
    meta = sb.get("meta", {})
    segments = sb["segments"]
    cur = segments[seg_idx]
    show_timestamps = bool(meta.get("show_timestamps", False))
    show_privacy_badge = bool(meta.get("show_privacy_badge", False))
    show_step_counter = bool(meta.get("show_step_counter", False))

    eyebrow = esc(meta.get("eyebrow", ""))
    title_raw = str(meta.get("title", ""))
    title = esc(title_raw)
    subtitle = esc(meta.get("subtitle", ""))
    device_label = esc(meta.get("device_label", ""))
    device_footnote = esc(meta.get("device_footnote", ""))
    footer_right = esc(meta.get("footer_right", ""))

    t0, t1 = float(cur["t0"]), float(cur["t1"])
    n_steps = len(segments)
    progress_pct = min(100.0, max(8.0, ((seg_idx + 1) / max(1, n_steps)) * 100.0))

    bottom_detail_html = build_bottom_detail_html(cur, t0, t1, show_timestamps, max_lines=5)
    has_bottom = bool(bottom_detail_html)

    # Inactive steps are strictly 1 quiet signpost line (no short_desc walls!)
    step_cards = []
    for i, s in enumerate(segments):
        if i < seg_idx:
            state, badge_inner = "done", "✓"
        elif i == seg_idx:
            state, badge_inner = "active", f"{i+1:02d}"
        else:
            state, badge_inner = "upcoming", f"{i+1:02d}"

        s_pill = pill_html(s.get("pill"), "step-pill") if i == seg_idx else ""
        s_time = f'<span class="step-time mono">{float(s["t0"]):04.1f}s – {float(s["t1"]):04.1f}s</span>' if show_timestamps else ""
        desc_block = f'<div class="step-desc">{esc(s.get("desc", ""))}</div>' if i == seg_idx and s.get("desc") else ""

        step_cards.append(
            f'<div class="step-card step-{state}">'
            f'  <div class="step-num mono">{badge_inner}</div>'
            f'  <div class="step-body">'
            f'    <div class="step-row">'
            f'      <div class="step-title">{esc(s.get("title", ""))}</div>'
            f'      <div class="step-right">{s_pill}{s_time}</div>'
            f'    </div>'
            f'    {desc_block}'
            f'  </div>'
            f'</div>'
        )

    top_cap_y = geom["frame_y"] - 32
    bot_cap_y = geom["frame_y"] + geom["frame_h"] + 16
    top_right_cap = f"{t0:04.1f}s – {t1:04.1f}s" if show_timestamps else ""
    privacy_badge = (
        '<span class="pill pill-amber mono" style="padding:3px 10px;font-size:11px;"><span class="pill-dot"></span>MASKED</span>'
        if show_privacy_badge
        else ""
    )

    has_header = bool(eyebrow or title or subtitle or show_step_counter)
    header_html = ""
    if has_header:
        top_row = ""
        if eyebrow or show_step_counter:
            cnt = f'<div class="step-counter mono">{seg_idx + 1:02d} / {n_steps:02d}</div>' if show_step_counter else ""
            top_row = f'<div class="header-top"><div class="eyebrow mono">{eyebrow}</div>{cnt}</div>'
        header_html = f"""
      <div class="header">
        {top_row}
        {f'<h1 class="title {heading_cls(title_raw)}">{title}</h1>' if title else ''}
        {f'<p class="subtitle">{subtitle}</p>' if subtitle else ''}
      </div>"""

    return f"""<!DOCTYPE html>
<html data-theme="{esc(theme)}"><head><meta charset="utf-8">{WEB_FONTS_LINK}<style>
{EDITORIAL_TOKENS_CSS}
html, body {{ width: 1920px; height: 1080px; }}
.stage {{ position: relative; width: 1920px; height: 1080px; }}
.device-top-cap {{
  position: absolute; left: {geom["frame_x"]}px; top: {top_cap_y}px; width: {geom["frame_w"]}px;
  display: flex; justify-content: space-between; align-items: center;
  font-size: 12px; font-weight: 600; letter-spacing: 0.08em; color: var(--diag-muted); text-transform: uppercase;
}}
.device-frame {{
  position: absolute; left: {geom["frame_x"]}px; top: {geom["frame_y"]}px;
  width: {geom["frame_w"]}px; height: {geom["frame_h"]}px;
  border-radius: {geom["radius"] + geom["bezel"] - 2}px;
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  box-shadow: 0 22px 48px var(--diag-shadow-lg), 0 4px 12px var(--diag-shadow);
}}
.device-screen-well {{
  position: absolute; left: {geom["vid_x"]}px; top: {geom["vid_y"]}px;
  width: {geom["vid_w"]}px; height: {geom["vid_h"]}px;
  border-radius: {geom["radius"]}px; background: hsl(30 8% 14%);
}}
.device-bot-cap {{
  position: absolute; left: {geom["frame_x"]}px; top: {bot_cap_y}px; width: {geom["frame_w"]}px;
  display: flex; justify-content: space-between; align-items: center;
  font-size: 12px; color: var(--diag-muted); letter-spacing: 0.06em;
}}
.divider {{
  position: absolute; left: 626px; top: 68px; bottom: 68px;
  width: 1px; background: var(--diag-band-border); opacity: 0.65;
}}
.panel {{
  position: absolute; left: 684px; top: 64px; right: 84px; bottom: 56px;
  display: flex; flex-direction: column; justify-content: space-between;
}}
.header {{ padding-bottom: 22px; border-bottom: 1px solid var(--diag-band-border); }}
.header-top {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }}
.eyebrow {{ font-size: 13px; font-weight: 600; letter-spacing: 0.13em; color: var(--diag-muted); text-transform: uppercase; }}
.step-counter {{
  font-size: 13px; font-weight: 700; letter-spacing: 0.08em;
  color: var(--diag-green-fg); background: var(--diag-green-bg);
  border: 1px solid var(--diag-green-stroke); padding: 4px 12px; border-radius: 999px;
}}
.title {{ font-size: 40px; line-height: 1.24; font-weight: 700; letter-spacing: -0.02em; color: var(--diag-fg); }}
.subtitle {{ font-size: 18px; line-height: 1.5; color: var(--diag-muted); margin-top: 10px; }}

/* Calm, scannable chapter rail */
.steps-section {{
  display: flex; flex-direction: column;
  gap: {16 if not has_bottom else 12}px;
  margin: 24px 0; flex: 1; justify-content: center;
}}
.step-card {{
  display: flex; align-items: flex-start; gap: 18px;
  padding: 15px 22px;
  border-radius: 12px; border: 1px solid transparent; background: transparent;
}}
.step-done {{ opacity: 0.62; }}
.step-upcoming {{ opacity: 0.48; }}
.step-active {{
  background: var(--diag-focus-bg);
  border: 1.8px solid var(--diag-focus-stroke);
  box-shadow: 0 8px 22px var(--diag-shadow);
  padding: 24px 26px;
  opacity: 1;
}}
.step-num {{
  width: 30px; height: 30px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 700; flex-shrink: 0; margin-top: 1px;
  border: 1.5px solid var(--diag-node-stroke); background: var(--diag-node-bg); color: var(--diag-muted);
}}
.step-done .step-num {{ background: var(--diag-green-bg); border-color: var(--diag-green-stroke); color: var(--diag-green-fg); }}
.step-active .step-num {{ background: var(--diag-focus-stroke); border-color: var(--diag-focus-stroke); color: #ffffff; }}
.step-body {{ flex: 1; min-width: 0; }}
.step-row {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; }}
.step-title {{ font-size: 20px; font-weight: 500; color: var(--diag-fg); line-height: 1.38; }}
.step-active .step-title {{ font-size: 24px; font-weight: 700; }}
.step-right {{ display: flex; align-items: center; gap: 10px; flex-shrink: 0; }}
.step-pill {{ padding: 3px 11px; font-size: 12px; }}
.step-time {{ font-size: 12.5px; color: var(--diag-muted); white-space: nowrap; }}
.step-desc {{ margin-top: 10px; font-size: 17.5px; line-height: 1.58; color: var(--diag-fg); opacity: 0.88; }}

/* Optional Recessed Log Well */
.log-well {{
  background: var(--diag-code-bg); border: 1.5px solid var(--diag-code-stroke);
  border-radius: 13px; padding: 18px 22px;
  display: flex; flex-direction: column; gap: 11px;
}}
.log-header {{
  display: flex; align-items: center; justify-content: space-between;
  border-bottom: 1px dashed var(--diag-band-border); padding-bottom: 9px;
}}
.log-title {{ font-size: 12px; font-weight: 700; letter-spacing: 0.1em; color: var(--diag-muted); text-transform: uppercase; }}
.log-body {{ display: flex; flex-direction: column; gap: 6px; }}
.log-line {{ font-size: 14.5px; line-height: 1.52; color: var(--diag-code-fg); display: flex; gap: 12px; }}
.log-k {{ color: var(--diag-muted); font-weight: 600; min-width: 120px; flex-shrink: 0; }}
.log-v {{ color: var(--diag-code-fg); word-break: break-word; }}

/* Optional Single Editorial Callout */
.callout-box {{
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  border-left: 4px solid var(--diag-focus-stroke);
  border-radius: 10px; padding: 18px 22px;
  box-shadow: 0 2px 8px var(--diag-shadow);
}}
.callout-label {{ font-size: 11.5px; font-weight: 700; letter-spacing: 0.1em; color: var(--diag-green-fg); text-transform: uppercase; margin-bottom: 6px; }}
.callout-text {{ font-size: 17px; line-height: 1.5; color: var(--diag-fg); }}

.footer {{ margin-top: 18px; display: flex; flex-direction: column; gap: 9px; }}
.progress-track {{
  width: 100%; height: 4px; border-radius: 999px;
  background: var(--diag-band); overflow: hidden;
}}
.progress-fill {{ width: {progress_pct:.1f}%; height: 100%; background: var(--diag-focus-stroke); border-radius: 999px; }}
.footer-row {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--diag-muted); letter-spacing: 0.06em; min-height: 16px; }}
</style></head>
<body>
  <div class="stage">
    {f'<div class="device-top-cap mono"><span>{device_label}</span><span>{top_right_cap}</span></div>' if (device_label or top_right_cap) else ''}
    <div class="device-frame"></div>
    <div class="device-screen-well"></div>
    {f'<div class="device-bot-cap mono"><span>{device_footnote}</span>{privacy_badge}</div>' if (device_footnote or privacy_badge) else ''}
    <div class="divider"></div>
    <div class="panel">
      {header_html}
      <div class="steps-section">{''.join(step_cards)}</div>
      {bottom_detail_html}
      <div class="footer">
        <div class="progress-track"><div class="progress-fill"></div></div>
        {f'<div class="footer-row mono"><span>{f"{t0:04.1f}s → {t1:04.1f}s / {total_duration:.1f}s" if show_timestamps else ""}</span><span>{footer_right}</span></div>' if (show_timestamps or footer_right) else ''}
      </div>
    </div>
  </div>
</body></html>"""


def build_landscape_stage_html(
    sb: Dict[str, Any],
    seg_idx: int,
    geom: Dict[str, int],
    total_duration: float,
    theme: str,
    has_bottom_detail: bool,
) -> str:
    """1920x1080 landscape layout for Web / IDE / Terminal / Desktop recordings."""
    meta = sb.get("meta", {})
    segments = sb["segments"]
    cur = segments[seg_idx]
    show_timestamps = bool(meta.get("show_timestamps", False))
    show_privacy_badge = bool(meta.get("show_privacy_badge", False))

    eyebrow = esc(meta.get("eyebrow", ""))
    title_raw = str(meta.get("title", ""))
    title = esc(title_raw)
    subtitle = esc(meta.get("subtitle", ""))
    device_label = esc(meta.get("device_label", ""))
    footer_right = esc(meta.get("footer_right", ""))

    t0, t1 = float(cur["t0"]), float(cur["t1"])
    n_steps = len(segments)
    progress_pct = min(100.0, max(8.0, ((seg_idx + 1) / max(1, n_steps)) * 100.0))

    step_cards = []
    for i, s in enumerate(segments):
        if i < seg_idx:
            state, badge_inner = "done", "✓"
        elif i == seg_idx:
            state, badge_inner = "active", f"{i+1:02d}"
        else:
            state, badge_inner = "upcoming", f"{i+1:02d}"
        s_pill = pill_html(s.get("pill"), "step-pill") if i == seg_idx else ""
        s_time = f'<span class="step-time mono">{float(s["t0"]):04.1f}s–{float(s["t1"]):04.1f}s</span>' if show_timestamps else ""
        desc_block = f'<div class="step-desc">{esc(s.get("desc", ""))}</div>' if i == seg_idx and s.get("desc") else ""
        step_cards.append(
            f'<div class="step-card step-{state}">'
            f'  <div class="step-num mono">{badge_inner}</div>'
            f'  <div class="step-body">'
            f'    <div class="step-top">'
            f'      <div class="step-title">{esc(s.get("title", ""))}</div>'
            f'      {s_time}'
            f'    </div>'
            f'    {f"<div class=pill-wrap>{s_pill}</div>" if s_pill else ""}'
            f'    {desc_block}'
            f'  </div>'
            f'</div>'
        )

    bottom_detail_html = build_bottom_detail_html(cur, t0, t1, show_timestamps, max_lines=4)
    privacy_badge = (
        '<span class="pill pill-amber mono" style="padding:3px 10px;font-size:11px;"><span class="pill-dot"></span>MASKED</span>'
        if show_privacy_badge
        else ""
    )
    sidebar_left = geom["frame_x"] + geom["frame_w"] + 38
    sidebar_h = 670 if has_bottom_detail else 790
    stage_right = f"{t0:04.1f}s – {t1:04.1f}s" if show_timestamps else ""

    return f"""<!DOCTYPE html>
<html data-theme="{esc(theme)}"><head><meta charset="utf-8">{WEB_FONTS_LINK}<style>
{EDITORIAL_TOKENS_CSS}
html, body {{ width: 1920px; height: 1080px; }}
.stage {{ position: relative; width: 1920px; height: 1080px; }}
.top-header {{
  position: absolute; left: 56px; right: 56px; top: 34px; height: 92px;
  display: flex; align-items: flex-end; justify-content: space-between;
  padding-bottom: 14px; border-bottom: 1px solid var(--diag-band-border);
}}
.eyebrow {{ font-size: 12.5px; font-weight: 600; letter-spacing: 0.13em; color: var(--diag-muted); text-transform: uppercase; margin-bottom: 6px; }}
.title-row {{ display: flex; align-items: baseline; gap: 20px; }}
.title {{ font-size: 34px; line-height: 1.2; font-weight: 700; color: var(--diag-fg); letter-spacing: -0.02em; }}
.subtitle {{ font-size: 16px; color: var(--diag-muted); }}
.header-right {{ display: flex; align-items: center; gap: 12px; padding-bottom: 4px; }}
.stage-top-cap {{
  position: absolute; left: {geom["frame_x"]}px; top: {geom["frame_y"] - 26}px; width: {geom["frame_w"]}px;
  display: flex; justify-content: space-between; align-items: center;
  font-size: 11.5px; font-weight: 600; letter-spacing: 0.08em; color: var(--diag-muted); text-transform: uppercase;
}}
.video-frame {{
  position: absolute; left: {geom["frame_x"]}px; top: {geom["frame_y"]}px;
  width: {geom["frame_w"]}px; height: {geom["frame_h"]}px;
  border-radius: {geom["radius"] + geom["bezel"] - 2}px;
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  box-shadow: 0 20px 44px var(--diag-shadow-lg), 0 4px 10px var(--diag-shadow);
}}
.video-well {{
  position: absolute; left: {geom["vid_x"]}px; top: {geom["vid_y"]}px;
  width: {geom["vid_w"]}px; height: {geom["vid_h"]}px;
  border-radius: {geom["radius"]}px; background: hsl(30 8% 14%);
}}
.sidebar {{
  position: absolute; left: {sidebar_left}px; right: 56px; top: 152px; height: {sidebar_h}px;
  display: flex; flex-direction: column; gap: 12px; justify-content: center;
}}
.step-card {{
  display: flex; align-items: flex-start; gap: 14px;
  padding: 13px 16px; border-radius: 11px;
  border: 1px solid transparent; background: transparent;
}}
.step-done {{ opacity: 0.62; }}
.step-upcoming {{ opacity: 0.48; }}
.step-active {{
  background: var(--diag-focus-bg); border: 1.8px solid var(--diag-focus-stroke);
  box-shadow: 0 6px 16px var(--diag-shadow); padding: 18px 20px; opacity: 1;
}}
.step-num {{
  width: 26px; height: 26px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; flex-shrink: 0; margin-top: 1px;
  border: 1.5px solid var(--diag-node-stroke); background: var(--diag-node-bg); color: var(--diag-muted);
}}
.step-done .step-num {{ background: var(--diag-green-bg); border-color: var(--diag-green-stroke); color: var(--diag-green-fg); }}
.step-active .step-num {{ background: var(--diag-focus-stroke); border-color: var(--diag-focus-stroke); color: #ffffff; }}
.step-body {{ flex: 1; min-width: 0; }}
.step-top {{ display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }}
.step-title {{ font-size: 17.5px; font-weight: 500; color: var(--diag-fg); line-height: 1.35; }}
.step-active .step-title {{ font-size: 19.5px; font-weight: 700; }}
.step-time {{ font-size: 11.5px; color: var(--diag-muted); white-space: nowrap; flex-shrink: 0; }}
.pill-wrap {{ margin-top: 7px; }}
.step-pill {{ padding: 2px 10px; font-size: 11.5px; }}
.step-desc {{ margin-top: 8px; font-size: 15px; line-height: 1.52; color: var(--diag-fg); opacity: 0.88; }}
.bottom-slot {{
  position: absolute; left: 56px; right: 56px; top: 846px; height: 168px;
  display: flex; flex-direction: column; justify-content: center;
}}
.log-well {{
  height: 168px; background: var(--diag-code-bg); border: 1.5px solid var(--diag-code-stroke);
  border-radius: 13px; padding: 15px 22px; display: flex; flex-direction: column; gap: 9px;
}}
.log-header {{ display: flex; align-items: center; justify-content: space-between; border-bottom: 1px dashed var(--diag-band-border); padding-bottom: 8px; }}
.log-title {{ font-size: 12px; font-weight: 700; letter-spacing: 0.1em; color: var(--diag-muted); text-transform: uppercase; }}
.log-body {{ display: flex; flex-direction: column; gap: 5px; }}
.log-line {{ font-size: 14.5px; line-height: 1.45; color: var(--diag-code-fg); display: flex; gap: 14px; }}
.log-k {{ color: var(--diag-muted); font-weight: 600; min-width: 138px; flex-shrink: 0; }}
.log-v {{ color: var(--diag-code-fg); word-break: break-word; }}
.callout-box {{
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  border-left: 4px solid var(--diag-focus-stroke);
  border-radius: 12px; padding: 22px 26px; box-shadow: 0 2px 8px var(--diag-shadow);
}}
.callout-label {{ font-size: 12px; font-weight: 700; letter-spacing: 0.1em; color: var(--diag-green-fg); text-transform: uppercase; margin-bottom: 6px; }}
.callout-text {{ font-size: 18px; line-height: 1.5; color: var(--diag-fg); }}
.footer {{
  position: absolute; left: 56px; right: 56px; bottom: 24px;
  display: flex; flex-direction: column; gap: 7px;
}}
.progress-track {{ width: 100%; height: 4px; border-radius: 999px; background: var(--diag-band); overflow: hidden; }}
.progress-fill {{ width: {progress_pct:.1f}%; height: 100%; background: var(--diag-focus-stroke); border-radius: 999px; }}
.footer-row {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--diag-muted); letter-spacing: 0.06em; }}
</style></head>
<body>
  <div class="stage">
    <div class="top-header">
      <div>
        {f'<div class="eyebrow mono">{eyebrow}</div>' if eyebrow else ''}
        <div class="title-row">
          {f'<h1 class="title {heading_cls(title_raw)}">{title}</h1>' if title else ''}
          {f'<span class="subtitle">{subtitle}</span>' if subtitle else ''}
        </div>
      </div>
      <div class="header-right">{privacy_badge}</div>
    </div>

    {f'<div class="stage-top-cap mono"><span>{device_label}</span><span>{stage_right}</span></div>' if (device_label or stage_right) else ''}
    <div class="video-frame"></div>
    <div class="video-well"></div>

    <div class="sidebar">{''.join(step_cards)}</div>

    {f'<div class="bottom-slot">{bottom_detail_html}</div>' if bottom_detail_html else ''}

    <div class="footer">
      <div class="progress-track"><div class="progress-fill"></div></div>
      {f'<div class="footer-row mono"><span>{f"{t0:04.1f}s → {t1:04.1f}s / {total_duration:.1f}s" if show_timestamps else ""}</span><span>{footer_right}</span></div>' if (show_timestamps or footer_right) else ''}
    </div>
  </div>
</body></html>"""


def build_portrait_compact_html(
    sb: Dict[str, Any],
    seg_idx: int,
    geom: Dict[str, int],
    total_duration: float,
    theme: str,
) -> str:
    """1080x1920 vertical 9:16 compact card for chat sharing."""
    meta = sb.get("meta", {})
    segments = sb["segments"]
    cur = segments[seg_idx]
    eyebrow = esc(meta.get("eyebrow", ""))
    title_raw = str(cur.get("title", ""))
    n_steps = len(segments)
    progress_pct = min(100.0, max(8.0, ((seg_idx + 1) / max(1, n_steps)) * 100.0))
    log_html = render_log_lines_html(cur.get("log_lines") or [], max_lines=2)

    return f"""<!DOCTYPE html>
<html data-theme="{esc(theme)}"><head><meta charset="utf-8">{WEB_FONTS_LINK}<style>
{EDITORIAL_TOKENS_CSS}
html, body {{ width: 1080px; height: 1920px; }}
.stage {{ position: relative; width: 1080px; height: 1920px; }}
.top-bar {{
  position: absolute; left: 56px; right: 56px; top: 38px;
  display: flex; justify-content: space-between; align-items: center;
}}
.eyebrow {{ font-size: 14px; font-weight: 600; letter-spacing: 0.12em; color: var(--diag-muted); text-transform: uppercase; }}
.device-frame {{
  position: absolute; left: {geom["frame_x"]}px; top: {geom["frame_y"]}px;
  width: {geom["frame_w"]}px; height: {geom["frame_h"]}px;
  border-radius: {geom["radius"] + geom["bezel"] - 2}px;
  background: var(--diag-node-bg); border: 1.5px solid var(--diag-node-stroke);
  box-shadow: 0 22px 48px var(--diag-shadow-lg), 0 4px 12px var(--diag-shadow);
}}
.device-well {{
  position: absolute; left: {geom["vid_x"]}px; top: {geom["vid_y"]}px;
  width: {geom["vid_w"]}px; height: {geom["vid_h"]}px;
  border-radius: {geom["radius"]}px; background: hsl(30 8% 14%);
}}
.bottom-card {{
  position: absolute; left: 56px; right: 56px; bottom: 48px;
  background: var(--diag-focus-bg); border: 1.8px solid var(--diag-focus-stroke);
  border-radius: 16px; padding: 24px 28px;
  box-shadow: 0 10px 26px var(--diag-shadow);
  display: flex; flex-direction: column; gap: 12px;
}}
.card-top {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
.card-title {{ font-size: 27px; font-weight: 700; line-height: 1.28; color: var(--diag-fg); }}
.card-desc {{ font-size: 18px; line-height: 1.5; color: var(--diag-fg); opacity: 0.88; }}
.log-well {{
  background: var(--diag-code-bg); border: 1px solid var(--diag-code-stroke);
  border-radius: 10px; padding: 12px 16px; display: flex; flex-direction: column; gap: 4px;
}}
.log-line {{ font-size: 14.5px; line-height: 1.45; color: var(--diag-code-fg); display: flex; gap: 10px; }}
.log-k {{ color: var(--diag-muted); font-weight: 600; min-width: 112px; flex-shrink: 0; }}
.log-v {{ color: var(--diag-code-fg); }}
.progress-track {{ width: 100%; height: 4px; border-radius: 999px; background: var(--diag-band); overflow: hidden; }}
.progress-fill {{ width: {progress_pct:.1f}%; height: 100%; background: var(--diag-focus-stroke); border-radius: 999px; }}
</style></head>
<body>
  <div class="stage">
    <div class="top-bar">
      <span class="eyebrow mono">{eyebrow}</span>
      <span class="pill pill-sage mono">{seg_idx + 1:02d} / {n_steps:02d}</span>
    </div>
    <div class="device-frame"></div>
    <div class="device-well"></div>
    <div class="bottom-card">
      <div class="card-top">
        <div class="card-title {heading_cls(title_raw)}">{esc(title_raw)}</div>
        {pill_html(cur.get("pill"))}
      </div>
      {f'<div class="card-desc">{esc(cur.get("desc", ""))}</div>' if cur.get("desc") else ''}
      {f'<div class="log-well mono">{log_html}</div>' if log_html else ''}
      <div class="progress-track"><div class="progress-fill"></div></div>
    </div>
  </div>
</body></html>"""


def parse_blur_spec(spec: str) -> Tuple[int, int, int, int, Optional[float], Optional[float]]:
    if "@" in spec:
        box_part, time_part = spec.split("@", 1)
        t0_s, t1_s = time_part.split("-", 1)
        t0, t1 = float(t0_s), float(t1_s)
    else:
        box_part, t0, t1 = spec, None, None
    x, y, w, h = [int(v.strip()) for v in box_part.split(",")]
    return x, y, w, h, t0, t1


def compose_video(
    sb: Dict[str, Any],
    chrome: str,
    output_mp4: Optional[Path],
    qa_dir: Optional[Path],
    keep_frames_dir: Optional[Path],
    render_only: bool = False,
    mock_size: Optional[str] = None,
) -> Dict[str, Any]:
    src_cfg = sb["source"]
    if render_only and mock_size:
        sw, sh = [int(v) for v in mock_size.lower().split("x")]
        src_w, src_h, raw_dur = sw, sh, float(src_cfg.get("trim_end", 30.0))
        video_path = None
    else:
        video_path = Path(src_cfg["video"]).expanduser().resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"Source video not found: {video_path}")
        info = probe_video(video_path)
        src_w, src_h, raw_dur = info["width"], info["height"], info["duration"]

    trim_start = float(src_cfg.get("trim_start", 0.0))
    trim_end = float(src_cfg.get("trim_end", raw_dur))
    freeze_tail = max(0.0, float(src_cfg.get("freeze_tail_sec", 0.0)))
    raw_clip_dur = max(0.5, trim_end - trim_start)
    clip_dur = raw_clip_dur + freeze_tail

    segments = sb["segments"]
    if not segments:
        raise ValueError("storyboard.json must contain at least one segment.")

    meta = sb.get("meta") or {}
    theme = meta.get("theme", "light")
    layout = resolve_layout(meta.get("layout", "auto"), src_w, src_h)
    cw, ch = canvas_size_for_layout(layout)
    has_bottom_detail = any_segment_has_bottom_detail(sb)
    geom = compute_video_geometry(layout, src_w, src_h, has_bottom_detail=has_bottom_detail)

    tmp_obj = None
    if keep_frames_dir:
        work_dir = keep_frames_dir
        work_dir.mkdir(parents=True, exist_ok=True)
    else:
        tmp_obj = tempfile.TemporaryDirectory(prefix="folio_video_")
        work_dir = Path(tmp_obj.name)

    try:
        mask_png = work_dir / "device_mask.png"
        mw, mh = render_html_to_png(
            chrome,
            render_mask_html(cw, ch, geom["vid_w"], geom["vid_h"], geom["radius"]),
            mask_png,
            cw,
            ch,
            work_dir,
        )

        seg_pngs: List[Path] = []
        for idx in range(len(segments)):
            p = work_dir / f"seg_{idx:02d}.png"
            if layout == "portrait-split":
                html_str = build_portrait_split_html(sb, idx, geom, clip_dur, theme)
            elif layout == "landscape-stage":
                html_str = build_landscape_stage_html(sb, idx, geom, clip_dur, theme, has_bottom_detail)
            else:
                html_str = build_portrait_compact_html(sb, idx, geom, clip_dur, theme)
            render_html_to_png(chrome, html_str, p, cw, ch, work_dir)
            seg_pngs.append(p)

        intro_cfg = meta.get("intro")
        intro_dur = float(intro_cfg.get("duration", 1.8)) if isinstance(intro_cfg, dict) and intro_cfg.get("enabled", True) else 0.0
        intro_png: Optional[Path] = None
        if intro_dur > 0:
            intro_png = work_dir / "intro.png"
            render_html_to_png(chrome, build_intro_html(sb, cw, ch, theme), intro_png, cw, ch, work_dir)

        outro_cfg = meta.get("outro")
        outro_dur = float(outro_cfg.get("duration", 2.0)) if isinstance(outro_cfg, dict) and outro_cfg.get("enabled", True) else 0.0
        outro_png: Optional[Path] = None
        if outro_dur > 0:
            outro_png = work_dir / "outro.png"
            render_html_to_png(chrome, build_outro_html(sb, cw, ch, theme), outro_png, cw, ch, work_dir)

        if render_only:
            return {
                "render_only": True,
                "layout": layout,
                "canvas_size": f"{cw}x{ch}",
                "chrome_canvas_size": f"{mw}x{mh}",
                "video_box": geom,
                "frames": [str(p) for p in ([intro_png] if intro_png else []) + seg_pngs + ([outro_png] if outro_png else [])],
            }

        assert video_path is not None and output_mp4 is not None

        main_mp4 = work_dir / "main_spread.mp4"
        inputs: List[str] = [
            "-i", str(video_path),
            "-loop", "1", "-t", f"{clip_dur:.3f}", "-i", str(mask_png),
        ]
        for p in seg_pngs:
            inputs += ["-loop", "1", "-t", f"{clip_dur:.3f}", "-i", str(p)]

        fc: List[str] = []
        tpad_expr = f",tpad=stop_mode=clone:stop_duration={freeze_tail:.3f}" if freeze_tail > 0 else ""
        fc.append(
            f"[0:v]trim=start={trim_start:.3f}:end={trim_end:.3f},setpts=PTS-STARTPTS,fps={FPS}{tpad_expr},format=yuv420p[v_base]"
        )
        cur_v = "v_base"

        for bi, bspec in enumerate(src_cfg.get("blurs") or []):
            bx, by, bw, bh, bt0, bt1 = parse_blur_spec(bspec)
            bx = max(0, min(bx, src_w - 2))
            by = max(0, min(by, src_h - 2))
            bw = max(2, min(bw, src_w - bx))
            bh = max(2, min(bh, src_h - by))
            min_dim = min(bw, bh)
            lr = max(1, min(18, (min_dim - 2) // 2))
            cr = max(1, min(12, (min_dim // 2 - 2) // 2))
            enable = f":enable='between(t,{bt0:.3f},{bt1:.3f})'" if bt0 is not None and bt1 is not None else ""
            nxt = f"v_blur_{bi}"
            fc.append(
                f"[{cur_v}]split=2[b_main_{bi}][b_crop_{bi}];"
                f"[b_crop_{bi}]crop={bw}:{bh}:{bx}:{by},boxblur={lr}:2:{cr}:2[b_patch_{bi}];"
                f"[b_main_{bi}][b_patch_{bi}]overlay={bx}:{by}{enable}[{nxt}]"
            )
            cur_v = nxt

        fc.append(
            f"[{cur_v}]scale={geom['vid_w']}:{geom['vid_h']}:flags=lanczos,format=rgba[v_scaled];"
            f"[1:v]crop={geom['vid_w']}:{geom['vid_h']}:0:0,fps={FPS},format=gray[v_mask];"
            f"[v_scaled][v_mask]alphamerge[v_rounded]"
        )

        fc.append(f"[2:v]scale={cw}:{ch}:flags=lanczos,fps={FPS},format=rgba[bg_0]")
        cur_bg = "bg_0"
        fade_d = 0.22
        for si in range(1, len(seg_pngs)):
            in_idx = 2 + si
            st0 = float(segments[si]["t0"])
            nxt_bg = f"bg_{si}"
            fc.append(
                f"[{in_idx}:v]scale={cw}:{ch}:flags=lanczos,fps={FPS},format=rgba,"
                f"fade=t=in:st={st0:.3f}:d={fade_d:.3f}:alpha=1[ov_{si}];"
                f"[{cur_bg}][ov_{si}]overlay=0:0:enable='gte(t,{st0:.3f})':format=auto[{nxt_bg}]"
            )
            cur_bg = nxt_bg

        fc.append(
            f"[{cur_bg}][v_rounded]overlay=x={geom['vid_x']}:y={geom['vid_y']}:shortest=1,format=yuv420p[v_out]"
        )

        cmd_main = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *inputs,
            "-filter_complex", ";".join(fc),
            "-map", "[v_out]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-t", f"{clip_dur:.3f}",
            str(main_mp4),
        ]
        subprocess.run(cmd_main, check=True)

        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        xfade_d = 0.30
        if intro_png is None and outro_png is None:
            shutil.copy2(main_mp4, output_mp4)
            total_final_dur = clip_dur
        else:
            stitch_inputs: List[str] = []
            stitch_fc: List[str] = []
            idx_counter = 0
            cur_stream = ""
            cur_len = 0.0

            if intro_png is not None:
                stitch_inputs += ["-loop", "1", "-t", f"{intro_dur:.3f}", "-i", str(intro_png)]
                stitch_fc.append(
                    f"[{idx_counter}:v]scale={cw}:{ch}:flags=lanczos,fps={FPS},format=yuv420p,"
                    f"fade=t=in:st=0:d=0.35[s_intro]"
                )
                cur_stream = "s_intro"
                cur_len = intro_dur
                idx_counter += 1

            stitch_inputs += ["-i", str(main_mp4)]
            stitch_fc.append(f"[{idx_counter}:v]fps={FPS},format=yuv420p[s_main]")
            idx_counter += 1

            if cur_stream:
                offset = max(0.0, cur_len - xfade_d)
                stitch_fc.append(
                    f"[{cur_stream}][s_main]xfade=transition=fade:duration={xfade_d:.3f}:offset={offset:.3f}[s_m1]"
                )
                cur_stream = "s_m1"
                cur_len = offset + clip_dur
            else:
                cur_stream = "s_main"
                cur_len = clip_dur

            if outro_png is not None:
                stitch_inputs += ["-loop", "1", "-t", f"{outro_dur:.3f}", "-i", str(outro_png)]
                stitch_fc.append(
                    f"[{idx_counter}:v]scale={cw}:{ch}:flags=lanczos,fps={FPS},format=yuv420p,"
                    f"fade=t=out:st={max(0.0, outro_dur - 0.35):.3f}:d=0.35[s_outro]"
                )
                offset = max(0.0, cur_len - xfade_d)
                stitch_fc.append(
                    f"[{cur_stream}][s_outro]xfade=transition=fade:duration={xfade_d:.3f}:offset={offset:.3f}[s_final]"
                )
                cur_stream = "s_final"
                cur_len = offset + outro_dur

            total_final_dur = cur_len
            cmd_stitch = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                *stitch_inputs,
                "-filter_complex", ";".join(stitch_fc),
                "-map", f"[{cur_stream}]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(output_mp4),
            ]
            subprocess.run(cmd_stitch, check=True)

        qa_paths: List[str] = []
        if qa_dir:
            qa_dir.mkdir(parents=True, exist_ok=True)
            intro_offset = max(0.0, intro_dur - xfade_d) if intro_png else 0.0
            sample_points: List[Tuple[str, float]] = []
            if intro_png:
                sample_points.append(("qa_00_intro.png", min(0.9, intro_dur * 0.5)))
            for si, seg in enumerate(segments):
                mid = intro_offset + (float(seg["t0"]) + float(seg["t1"])) * 0.5
                sample_points.append((f"qa_{si+1:02d}_seg{si+1}.png", min(mid, total_final_dur - 0.2)))
            if outro_png:
                sample_points.append(("qa_99_outro.png", max(0.0, total_final_dur - outro_dur * 0.45)))

            for fname, ts in sample_points:
                out_png = qa_dir / fname
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{ts:.3f}", "-i", str(output_mp4),
                        "-frames:v", "1", str(out_png),
                    ],
                    check=True,
                )
                qa_paths.append(str(out_png))

        return {
            "output_mp4": str(output_mp4),
            "layout": layout,
            "canvas_size": f"{cw}x{ch}",
            "duration_sec": round(total_final_dur, 2),
            "freeze_tail_sec": freeze_tail,
            "source_resolution": f"{src_w}x{src_h}",
            "video_box": geom,
            "qa_frames": qa_paths,
        }
    finally:
        if tmp_obj is not None:
            tmp_obj.cleanup()


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose Folio Editorial Paper explainer video.")
    parser.add_argument("--storyboard", required=True, help="Path to storyboard.json")
    parser.add_argument("--output", help="Output .mp4 path (required unless --render-only)")
    parser.add_argument("--qa-dir", help="Directory to save QA keyframe PNGs")
    parser.add_argument("--keep-frames", help="Optional directory to preserve intermediate HTML/PNG frames")
    parser.add_argument("--chrome", help="Explicit path to Chrome/Chromium binary")
    parser.add_argument("--render-only", action="store_true", help="Only render Editorial Paper PNG frames")
    parser.add_argument("--mock-size", help="Mock source video size WxH for --render-only (e.g. 1080x2424 or 1920x1080)")
    args = parser.parse_args()

    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    chrome = find_chrome(args.chrome)
    result = compose_video(
        sb=sb,
        chrome=chrome,
        output_mp4=Path(args.output).expanduser().resolve() if args.output else None,
        qa_dir=Path(args.qa_dir).expanduser().resolve() if args.qa_dir else None,
        keep_frames_dir=Path(args.keep_frames).expanduser().resolve() if args.keep_frames else None,
        render_only=args.render_only,
        mock_size=args.mock_size,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
