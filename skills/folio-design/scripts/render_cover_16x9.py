#!/usr/bin/env python3
"""Render Folio Design / Editorial Paper covers at 2x (or 1x) DPR via Headless Chromium.

Zero third-party Python dependencies. Supports three built-in aspect presets:
  - 16x9          : Logical 1344x756 (2688x1512 @ 2x, 1344x756 @ 1x) — Blog / Newsletter / OG
  - github-og     : Logical 1280x640 (2560x1280 @ 2x, 1280x640 @ 1x) — GitHub Social Preview
  - readme-banner : Logical 1200x300 (2400x600  @ 2x, 1200x300 @ 1x) — GitHub README Hero Banner

Right-side visual slot (mutually exclusive, priority: --diagram-svg > --art > spec cards/stats):
  - --diagram-svg <path>  : Inline custom vector micro-diagram SVG
  - --art <preset|path>   : Wordless Editorial artwork (modular-stack | signal-routing |
                            diagnostic-prism | custom image path) blended seamlessly into
                            #F7F5F0 dot-grid paper via mix-blend-mode: multiply + radial feather
  - --spec-json <file>    : Structured spec supporting `cards` (feature/skill stack) or
                            `stats` (quantified metric tiles, max 1 Botanical Sage focal card)
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

PRESETS: dict[str, tuple[int, int]] = {
    "16x9": (1344, 756),
    "github-og": (1280, 640),
    "readme-banner": (1200, 300),
}

ARTWORK_PRESETS = ("modular-stack", "signal-routing", "diagnostic-prism")

SKILL_DIR = Path(__file__).resolve().parent.parent


def find_chromium(explicit: str | None = None) -> str:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return str(p)
        found = shutil.which(explicit)
        if found:
            return found
        raise FileNotFoundError(f"Specified Chromium binary not found: {explicit}")

    candidates = [
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "chromium",
        "chromium-browser",
        "google-chrome",
        "google-chrome-stable",
    ]
    for cand in candidates:
        if cand.startswith("/"):
            if Path(cand).is_file():
                return cand
        else:
            found = shutil.which(cand)
            if found:
                return found
    raise FileNotFoundError(
        "No Chromium / Google Chrome binary found. Install chromium or pass --chromium <path>."
    )


def resolve_art_path(art_arg: str) -> Path:
    """Resolve a built-in artwork preset name or explicit image file path."""
    raw = art_arg.strip()
    art_dir = SKILL_DIR / "assets" / "artwork"
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        cand = art_dir / f"{raw}{ext}"
        if cand.is_file():
            return cand
    direct = Path(raw)
    if direct.is_file():
        return direct
    raise FileNotFoundError(
        f"Artwork '{art_arg}' not found. Built-in presets: {', '.join(ARTWORK_PRESETS)} "
        f"(looked in {art_dir}) or pass a valid image file path."
    )


def image_to_data_uri(img_path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(img_path))
    if not mime:
        mime = "image/jpeg"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def format_title_html(raw: str) -> str:
    """Convert '|' or '\\n' to <br /> and *italic* to <em>italic</em>."""
    lines = re.split(r"\||\r?\n", raw.strip())
    rendered: list[str] = []
    for line in lines:
        escaped = html.escape(line.strip())
        escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
        rendered.append(escaped)
    return "<br />".join(rendered)


def format_subtitle_html(raw: str) -> str:
    """Convert **bold** to <strong>bold</strong> and `code` to <code>code</code>."""
    escaped = html.escape(raw.strip())
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def parse_list_items(raw: Any, sep_pattern: str = r"\s*[/|,]\s*") -> list[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    text = str(raw).strip()
    if not text:
        return []
    return [p.strip() for p in re.split(sep_pattern, text) if p.strip()]


def render_pills_html(pills: list[str]) -> str:
    if not pills:
        return ""
    items = "".join(f'<span class="pill">{html.escape(p)}</span>' for p in pills[:6])
    return f'<div class="pill-row">{items}</div>'


def render_cards_html(cards: list[dict[str, Any]], preset: str) -> str:
    """Render structured editorial cards (stack for 16x9/github-og, row for readme-banner)."""
    focal_used = False
    rendered: list[str] = []
    max_cards = 3 if preset == "readme-banner" else 4
    for card in cards[:max_cards]:
        want_focus = bool(card.get("focus"))
        is_focus = want_focus and not focal_used
        if is_focus:
            focal_used = True
        cls = "e-card e-card--focus" if is_focus else "e-card"
        tag = html.escape(str(card.get("tag", "")).strip())
        badge = html.escape(str(card.get("badge", "")).strip())
        title = html.escape(str(card.get("title", "")).strip())
        desc = html.escape(str(card.get("desc", card.get("subtitle", ""))).strip())
        tag_html = f'<span class="e-card-tag">{tag}</span>' if tag else ""
        badge_html = f'<span class="e-card-badge">{badge}</span>' if badge else ""
        top_html = f'<div class="e-card-top">{tag_html}{badge_html}</div>' if (tag or badge) else ""
        desc_html = f'<div class="e-card-desc">{desc}</div>' if desc else ""
        rendered.append(
            f'<div class="{cls}">{top_html}<div class="e-card-title">{title}</div>{desc_html}</div>'
        )
    layout_cls = "card-row" if preset == "readme-banner" else "card-stack"
    return f'<div class="{layout_cls}">{"".join(rendered)}</div>'


def render_stats_html(stats: list[dict[str, Any]], preset: str) -> str:
    """Render quantified metric / stat tiles (max 1 Botanical Sage focal tile)."""
    focal_used = False
    rendered: list[str] = []
    max_stats = 3 if preset == "readme-banner" else 4
    for st in stats[:max_stats]:
        want_focus = bool(st.get("focus"))
        is_focus = want_focus and not focal_used
        if is_focus:
            focal_used = True
        cls = "stat-card stat-card--focus" if is_focus else "stat-card"
        label = html.escape(str(st.get("label", "")).strip())
        value = html.escape(str(st.get("value", "")).strip())
        detail = html.escape(str(st.get("detail", "")).strip())
        detail_html = f'<div class="stat-detail">{detail}</div>' if detail else ""
        rendered.append(
            f'<div class="{cls}">'
            f'<div class="stat-label">{label}</div>'
            f'<div class="stat-value">{value}</div>'
            f'{detail_html}'
            f"</div>"
        )
    grid_cls = "stats-row" if preset == "readme-banner" else f"stats-grid stats-grid--n{min(len(stats), 4)}"
    return f'<div class="{grid_cls}">{"".join(rendered)}</div>'


def build_cover_html(spec: dict[str, Any]) -> str:
    preset = str(spec.get("preset", "16x9"))
    w, h = PRESETS[preset]
    lang = str(spec.get("lang", "en"))
    is_zh = lang == "zh"

    eyebrow = html.escape(str(spec.get("eyebrow", "FOLIO DESIGN · EDITORIAL PAPER")))
    title_html = format_title_html(str(spec.get("title", "Editorial Paper|for *Technical Craft*")))
    subtitle_raw = str(spec.get("subtitle", "")).strip()
    subtitle_html = f'<p class="subtitle">{format_subtitle_html(subtitle_raw)}</p>' if subtitle_raw else ""

    pills = parse_list_items(spec.get("pills"), sep_pattern=r"\s*[,|]\s*")
    pills_html = render_pills_html(pills)

    meta_items = parse_list_items(spec.get("meta"), sep_pattern=r"\s*[/|]\s*")
    meta_html = ""
    if meta_items:
        joined = '\n<span class="meta-sep">/</span>\n'.join(
            f'<span class="meta-chip">{html.escape(m)}</span>' for m in meta_items
        )
        meta_html = f'<div class="meta-strip">{joined}</div>'

    # Right-side visual slot
    right_html = ""
    if spec.get("diagram_svg"):
        raw_svg = Path(spec["diagram_svg"]).read_text(encoding="utf-8")
        right_html = f'<div class="visual-col visual-col--svg">{raw_svg}</div>'
    elif spec.get("art"):
        art_path = resolve_art_path(str(spec["art"]))
        data_uri = image_to_data_uri(art_path)
        right_html = (
            '<div class="visual-col visual-col--art">'
            f'<img class="art-plate" src="{data_uri}" alt="" />'
            "</div>"
        )
    elif spec.get("cards"):
        right_html = f'<div class="visual-col visual-col--cards">{render_cards_html(spec["cards"], preset)}</div>'
    elif spec.get("stats"):
        right_html = f'<div class="visual-col visual-col--stats">{render_stats_html(spec["stats"], preset)}</div>'

    has_visual = bool(right_html)
    frame_cls = f"frame frame--{preset}" + (" frame--solo" if not has_visual else "")

    google_fonts = (
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
        "&family=JetBrains+Mono:wght@400;500;600"
        "&family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,500"
        + ("&family=Noto+Sans+SC:wght@400;500;600&family=Noto+Serif+SC:wght@500;600;700" if is_zh else "")
        + "&display=swap"
    )
    serif_stack = (
        '"Newsreader", "Noto Serif SC", "Songti SC", Georgia, "Liberation Serif", serif'
        if is_zh
        else '"Newsreader", Georgia, "Liberation Serif", "DejaVu Serif", serif'
    )
    sans_stack = (
        '"Inter", "Noto Sans SC", "PingFang SC", -apple-system, "Liberation Sans", sans-serif'
        if is_zh
        else '"Inter", -apple-system, "Liberation Sans", "DejaVu Sans", sans-serif'
    )
    mono_stack = (
        '"JetBrains Mono", "Noto Sans SC", "Liberation Mono", "DejaVu Sans Mono", monospace'
        if is_zh
        else '"JetBrains Mono", "Liberation Mono", "DejaVu Sans Mono", monospace'
    )
    eyebrow_transform = "none" if is_zh else "uppercase"
    eyebrow_tracking = "0.06em" if is_zh else "0.12em"

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={w}, initial-scale=1.0" />
<title>Folio Cover ({preset})</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="{google_fonts}" rel="stylesheet" />
<style>
  :root {{
    --paper: #F7F5F0;
    --dot: rgba(62, 57, 50, 0.11);
    --ink: #1F1B18;
    --body: #3E3831;
    --sub: #575049;
    --muted: #6A6259;
    --rule: #DFDAD0;
    --card-bg: #FFFEFA;
    --card-stroke: #D6D2C9;
    --focus-bg: #F1F7F4;
    --focus-stroke: #4B7A62;
    --focus-fg: #244A37;
    --pill-bg: #EFECE5;
    --pill-stroke: #D5CFC5;
    --shadow: rgba(46, 39, 31, 0.07);
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  html, body {{
    width: {w}px;
    height: {h}px;
    overflow: hidden;
    background: var(--paper);
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}

  .canvas {{
    position: relative;
    width: {w}px;
    height: {h}px;
    background-color: var(--paper);
    background-image: radial-gradient(circle, var(--dot) 1.15px, transparent 1.15px);
    background-size: 16px 16px;
    background-position: 4px 4px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .canvas::after {{
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: radial-gradient(ellipse 88% 92% at 50% 50%, transparent 66%, rgba(215, 207, 193, 0.18) 100%);
  }}

  .frame {{
    position: relative;
    z-index: 1;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}

  /* Preset geometry */
  .frame--16x9 {{
    padding: 58px 72px;
    gap: 52px;
  }}
  .frame--16x9 .typo-col {{
    width: 540px;
    gap: 18px;
  }}
  .frame--16x9 .title {{
    font-size: 62px;
    line-height: 1.07;
  }}
  .frame--16x9 .subtitle {{
    font-size: 18.5px;
    line-height: 1.55;
  }}

  .frame--github-og {{
    padding: 52px 64px;
    gap: 48px;
  }}
  .frame--github-og .typo-col {{
    width: 530px;
    gap: 16px;
  }}
  .frame--github-og .title {{
    font-size: 56px;
    line-height: 1.07;
  }}
  .frame--github-og .subtitle {{
    font-size: 17px;
    line-height: 1.52;
  }}

  .frame--readme-banner {{
    padding: 28px 52px;
    gap: 36px;
  }}
  .frame--readme-banner .typo-col {{
    width: 540px;
    gap: 10px;
  }}
  .frame--readme-banner .title {{
    font-size: 38px;
    line-height: 1.08;
  }}
  .frame--readme-banner .subtitle {{
    font-size: 14.5px;
    line-height: 1.45;
  }}
  .frame--readme-banner .meta-strip {{
    margin-top: 2px;
    padding-top: 10px;
    font-size: 11.5px;
  }}

  .frame--solo .typo-col {{
    width: auto;
    max-width: 920px;
  }}

  .typo-col {{
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}

  .eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 9px;
    font-family: {mono_stack};
    font-size: 12.5px;
    font-weight: 600;
    letter-spacing: {eyebrow_tracking};
    text-transform: {eyebrow_transform};
    color: var(--muted);
  }}

  .eyebrow-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--focus-stroke);
    flex-shrink: 0;
  }}

  .title {{
    font-family: {serif_stack};
    font-weight: 600;
    letter-spacing: -0.022em;
    color: var(--ink);
  }}

  .title em {{
    font-style: italic;
    font-weight: 500;
    color: #3C6350;
  }}

  .subtitle {{
    font-family: {sans_stack};
    font-weight: 400;
    color: var(--sub);
  }}

  .subtitle strong {{
    font-weight: 600;
    color: var(--body);
  }}

  .subtitle code {{
    font-family: {mono_stack};
    font-size: 0.9em;
    background: #EFECE5;
    border: 1px solid #DCD6CB;
    border-radius: 5px;
    padding: 1px 6px;
    color: var(--body);
  }}

  .pill-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 2px;
  }}

  .pill {{
    font-family: {mono_stack};
    font-size: 11.5px;
    font-weight: 500;
    padding: 4px 10px;
    border-radius: 6px;
    background: var(--pill-bg);
    border: 1px solid var(--pill-stroke);
    color: var(--body);
  }}

  .meta-strip {{
    margin-top: 6px;
    padding-top: 14px;
    border-top: 1px solid var(--rule);
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    font-family: {mono_stack};
    font-size: 12px;
    color: var(--muted);
  }}

  .meta-sep {{ color: #C7C0B5; }}

  /* Right visual container */
  .visual-col {{
    flex: 1;
    height: 100%;
    min-width: 0;
    display: flex;
    align-items: center;
    justify-content: flex-end;
  }}

  .visual-col--svg svg {{
    max-width: 100%;
    max-height: 100%;
    width: auto;
    height: auto;
  }}

  /* Wordless Editorial artwork blended seamlessly into paper */
  .visual-col--art {{
    justify-content: center;
    overflow: hidden;
  }}

  .art-plate {{
    display: block;
    max-width: 104%;
    max-height: 104%;
    width: 100%;
    height: auto;
    object-fit: contain;
    mix-blend-mode: multiply;
    filter: brightness(1.04) contrast(1.05);
    -webkit-mask-image: radial-gradient(ellipse closest-side at 50% 50%, #000 62%, transparent 100%);
    mask-image: radial-gradient(ellipse closest-side at 50% 50%, #000 62%, transparent 100%);
  }}

  .frame--readme-banner .art-plate {{
    height: 100%;
    width: auto;
    max-width: 100%;
  }}

  /* Editorial cards (github-og / 16x9 stack) */
  .card-stack {{
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}

  .card-row {{
    width: 100%;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
  }}

  .e-card {{
    background: var(--card-bg);
    border: 1.25px solid var(--card-stroke);
    border-radius: 13px;
    padding: 18px 22px;
    box-shadow: 0 3px 10px var(--shadow);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  .e-card--focus {{
    background: var(--focus-bg);
    border: 1.8px solid var(--focus-stroke);
  }}

  .e-card-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }}

  .e-card-tag {{
    font-family: {mono_stack};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
  }}

  .e-card--focus .e-card-tag {{
    color: var(--focus-stroke);
  }}

  .e-card-badge {{
    font-family: {mono_stack};
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 5px;
    background: var(--pill-bg);
    border: 1px solid var(--pill-stroke);
    color: var(--body);
  }}

  .e-card--focus .e-card-badge {{
    background: #E3F0E9;
    border-color: #9AC4AE;
    color: var(--focus-fg);
  }}

  .e-card-title {{
    font-family: {sans_stack};
    font-size: 17px;
    font-weight: 600;
    color: var(--ink);
  }}

  .e-card-desc {{
    font-family: {sans_stack};
    font-size: 13px;
    line-height: 1.45;
    color: var(--sub);
  }}

  /* Stat tiles (readme-banner row / 16x9 grid) */
  .stats-row {{
    width: 100%;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
  }}

  .stats-grid {{
    width: 100%;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
  }}

  .stat-card {{
    background: var(--card-bg);
    border: 1.25px solid var(--card-stroke);
    border-radius: 12px;
    padding: 18px 18px;
    box-shadow: 0 3px 8px var(--shadow);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 6px;
  }}

  .frame--readme-banner .stat-card {{
    min-height: 172px;
    padding: 18px 18px;
  }}

  .stat-card--focus {{
    background: var(--focus-bg);
    border: 1.8px solid var(--focus-stroke);
  }}

  .stat-label {{
    font-family: {mono_stack};
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
  }}

  .stat-card--focus .stat-label {{
    color: var(--focus-stroke);
  }}

  .stat-value {{
    font-family: {serif_stack};
    font-size: 38px;
    font-weight: 600;
    line-height: 1.05;
    letter-spacing: -0.02em;
    color: var(--ink);
  }}

  .frame--readme-banner .stat-value {{
    font-size: 28px;
  }}

  .stat-card--focus .stat-value {{
    color: var(--focus-fg);
  }}

  .stat-detail {{
    font-family: {sans_stack};
    font-size: 12.5px;
    line-height: 1.38;
    color: var(--sub);
  }}

  .diag-sans {{ font-family: {sans_stack}; }}
  .diag-mono {{ font-family: {mono_stack}; }}
  .diag-serif {{ font-family: {serif_stack}; }}
  .diag-card {{ filter: drop-shadow(0 3px 6px var(--shadow)); }}
</style>
</head>
<body>
  <div class="canvas">
    <div class="{frame_cls}">
      <div class="typo-col">
        <div class="eyebrow"><span class="eyebrow-dot"></span><span>{eyebrow}</span></div>
        <h1 class="title">{title_html}</h1>
        {subtitle_html}
        {pills_html}
        {meta_html}
      </div>
      {right_html}
    </div>
  </div>
</body>
</html>
"""


def read_png_dimensions(png_path: Path) -> tuple[int, int]:
    data = png_path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Output is not a valid PNG file: {png_path}")
    return struct.unpack(">II", data[16:24])


def convert_png_to_jpg(src_png: Path, dst_jpg: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-y", "-i", str(src_png), "-q:v", "2", str(dst_jpg)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0 and dst_jpg.is_file():
            return
    sips = shutil.which("sips")
    if sips:
        proc = subprocess.run(
            [sips, "-s", "format", "jpeg", "-s", "formatOptions", "92", str(src_png), "--out", str(dst_jpg)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0 and dst_jpg.is_file():
            return
    raise RuntimeError(
        "Exporting .jpg requires `ffmpeg` or `sips` on PATH. Use a .png output path or install ffmpeg."
    )


def render_cover(
    html_content: str,
    out_path: Path,
    logical_w: int,
    logical_h: int,
    scale: int,
    chromium_bin: str,
    budget_ms: int,
) -> tuple[int, int]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    is_jpg = out_path.suffix.lower() in {".jpg", ".jpeg"}
    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = Path(tmpdir) / "cover.html"
        html_path.write_text(html_content, encoding="utf-8")
        raw_png = (Path(tmpdir) / "cover.png") if is_jpg else out_path
        cmd = [
            chromium_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--force-device-scale-factor={scale}",
            f"--window-size={logical_w},{logical_h}",
            f"--virtual-time-budget={budget_ms}",
            f"--screenshot={raw_png.resolve()}",
            html_path.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not raw_png.is_file():
            err = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"Headless Chromium failed (exit {proc.returncode}): {err}")
        w, h = read_png_dimensions(raw_png)
        if is_jpg:
            convert_png_to_jpg(raw_png, out_path)
        return w, h


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render Folio Editorial Paper covers (16x9 / github-og / readme-banner) via Headless Chromium."
    )
    parser.add_argument(
        "--preset",
        choices=list(PRESETS.keys()),
        help="Canvas aspect preset: 16x9 (1344x756), github-og (1280x640), readme-banner (1200x300)",
    )
    parser.add_argument("--scale", type=int, choices=[1, 2], help="Device scale factor (default: 2)")
    parser.add_argument("--lang", choices=["en", "zh"], help="Typography language mode (default: en)")
    parser.add_argument("--eyebrow", help="Eyebrow tag text")
    parser.add_argument("--title", help="Main title ('|' or '\\n' for line breaks, *word* for sage italic)")
    parser.add_argument("--subtitle", help="Subtitle text (**word** for bold, `code` for inline code)")
    parser.add_argument("--pills", help="Comma- or '|'-separated pill tags")
    parser.add_argument("--meta", help="Meta strip items separated by '/' or '|'")
    parser.add_argument("--diagram-svg", help="Custom vector micro-diagram SVG for right visual slot")
    parser.add_argument(
        "--art",
        help="Wordless Editorial artwork preset (modular-stack|signal-routing|diagnostic-prism) or image path",
    )
    parser.add_argument("--spec-json", help="JSON spec file providing cover fields and optional cards/stats")
    parser.add_argument("--out", required=True, help="Output PNG or JPG path")
    parser.add_argument("--html-out", help="Optional path to also write intermediate HTML")
    parser.add_argument("--chromium", help="Optional explicit Chromium/Chrome binary path")
    parser.add_argument("--budget-ms", type=int, default=3000, help="Virtual time budget for font loading (ms)")
    args = parser.parse_args()

    spec: dict[str, Any] = {}
    if args.spec_json:
        spec_path = Path(args.spec_json)
        if not spec_path.is_file():
            print(f"ERROR: --spec-json file not found: {spec_path}", file=sys.stderr)
            return 1
        spec = json.loads(spec_path.read_text(encoding="utf-8"))

    if args.preset:
        spec["preset"] = args.preset
    spec.setdefault("preset", "16x9")
    if spec["preset"] not in PRESETS:
        print(f"ERROR: unknown preset '{spec['preset']}' (expected: {', '.join(PRESETS)})", file=sys.stderr)
        return 1

    scale = args.scale if args.scale is not None else int(spec.get("scale", 2))
    if scale not in (1, 2):
        print(f"ERROR: scale must be 1 or 2 (got {scale})", file=sys.stderr)
        return 1

    if args.lang:
        spec["lang"] = args.lang
    spec.setdefault("lang", "en")
    if args.eyebrow:
        spec["eyebrow"] = args.eyebrow
    if args.title:
        spec["title"] = args.title
    if args.subtitle:
        spec["subtitle"] = args.subtitle
    if args.pills:
        spec["pills"] = args.pills
    if args.meta:
        spec["meta"] = args.meta
    if args.diagram_svg:
        spec["diagram_svg"] = args.diagram_svg
    if args.art:
        spec["art"] = args.art

    if spec.get("diagram_svg") and not Path(spec["diagram_svg"]).is_file():
        print(f"ERROR: --diagram-svg file not found: {spec['diagram_svg']}", file=sys.stderr)
        return 1

    try:
        html_content = build_cover_html(spec)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.html_out:
        html_out = Path(args.html_out)
        html_out.parent.mkdir(parents=True, exist_ok=True)
        html_out.write_text(html_content, encoding="utf-8")

    logical_w, logical_h = PRESETS[spec["preset"]]
    expected_w, expected_h = logical_w * scale, logical_h * scale
    out_path = Path(args.out)

    try:
        chromium_bin = find_chromium(args.chromium)
        w, h = render_cover(html_content, out_path, logical_w, logical_h, scale, chromium_bin, args.budget_ms)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if (w, h) != (expected_w, expected_h):
        print(f"ERROR: Expected {expected_w}x{expected_h}, got {w}x{h} at {out_path}", file=sys.stderr)
        return 1

    print(f"OK: rendered {spec['preset']} ({spec['lang']}, {scale}x) cover -> {out_path} ({w}x{h} px)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
