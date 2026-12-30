#!/usr/bin/env python3
"""Render Editorial Paper dual-theme SVG previews (Light + Dark HTML, standalone SVGs, and QA PNGs).

Zero third-party Python dependencies. Uses local headless Chromium (preferred, full CSS custom
properties + drop-shadow fidelity) or rsvg-convert / cairosvg fallback on token-resolved SVGs
when --png-dir is requested.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

LIGHT_TOKENS: dict[str, str] = {
    "--diag-page-bg": "hsl(42 18% 97.5%)",
    "--diag-bg": "hsl(42 22% 97%)",
    "--diag-dot": "hsl(34 10% 22% / 0.10)",
    "--diag-fg": "hsl(30 10% 18%)",
    "--diag-muted": "hsl(32 7% 46%)",
    "--diag-band": "hsl(40 16% 94%)",
    "--diag-band-border": "hsl(36 11% 80%)",
    "--diag-node-bg": "hsl(42 35% 99.5%)",
    "--diag-node-stroke": "hsl(36 11% 82%)",
    "--diag-node-fg": "hsl(30 10% 18%)",
    "--diag-sub-bg": "hsl(40 18% 95%)",
    "--diag-sub-stroke": "hsl(36 10% 83%)",
    "--diag-sub-fg": "hsl(30 8% 34%)",
    "--diag-code-bg": "hsl(38 16% 92%)",
    "--diag-code-stroke": "hsl(36 12% 80%)",
    "--diag-code-fg": "hsl(30 12% 24%)",
    "--diag-focus-bg": "hsl(152 24% 96.5%)",
    "--diag-focus-stroke": "hsl(154 28% 40%)",
    "--diag-hero-bg": "hsl(30 10% 22%)",
    "--diag-hero-stroke": "hsl(32 10% 30%)",
    "--diag-hero-title": "hsl(40 24% 94%)",
    "--diag-hero-inner-bg": "hsl(30 9% 28%)",
    "--diag-hero-inner-stroke": "hsl(32 10% 38%)",
    "--diag-hero-inner-fg": "hsl(40 18% 90%)",
    "--diag-blue-bg": "hsl(204 32% 93.5%)",
    "--diag-blue-stroke": "hsl(204 24% 74%)",
    "--diag-blue-fg": "hsl(206 36% 30%)",
    "--diag-green-bg": "hsl(152 26% 92%)",
    "--diag-green-stroke": "hsl(152 22% 69%)",
    "--diag-green-fg": "hsl(154 34% 26%)",
    "--diag-red-bg": "hsl(12 36% 94%)",
    "--diag-red-stroke": "hsl(12 28% 74%)",
    "--diag-red-fg": "hsl(12 38% 35%)",
    "--diag-purple-bg": "hsl(268 24% 94%)",
    "--diag-purple-stroke": "hsl(268 20% 74%)",
    "--diag-purple-fg": "hsl(268 28% 34%)",
    "--diag-amber-bg": "hsl(38 40% 92.5%)",
    "--diag-amber-stroke": "hsl(36 30% 70%)",
    "--diag-amber-fg": "hsl(34 40% 30%)",
    "--diag-edge": "hsl(32 8% 52%)",
    "--diag-edge-strong": "hsl(154 24% 38%)",
    "--diag-edge-muted": "hsl(34 8% 68%)",
    "--diag-label-bg": "hsl(42 22% 97%)",
    "--diag-label-fg": "hsl(30 8% 36%)",
    "--diag-shadow": "hsl(30 14% 16% / 0.06)",
}

DARK_TOKENS: dict[str, str] = {
    "--diag-page-bg": "hsl(30 6% 7.5%)",
    "--diag-bg": "hsl(30 6% 10%)",
    "--diag-dot": "hsl(40 16% 90% / 0.09)",
    "--diag-fg": "hsl(40 14% 92%)",
    "--diag-muted": "hsl(34 6% 60%)",
    "--diag-band": "hsl(30 6% 12.5%)",
    "--diag-band-border": "hsl(32 6% 24%)",
    "--diag-node-bg": "hsl(30 6% 16.5%)",
    "--diag-node-stroke": "hsl(32 6% 27%)",
    "--diag-node-fg": "hsl(40 14% 92%)",
    "--diag-sub-bg": "hsl(30 6% 14%)",
    "--diag-sub-stroke": "hsl(32 6% 23%)",
    "--diag-sub-fg": "hsl(36 8% 76%)",
    "--diag-code-bg": "hsl(30 7% 11.5%)",
    "--diag-code-stroke": "hsl(34 7% 22%)",
    "--diag-code-fg": "hsl(38 14% 84%)",
    "--diag-focus-bg": "hsl(154 18% 17.5%)",
    "--diag-focus-stroke": "hsl(152 38% 58%)",
    "--diag-hero-bg": "hsl(30 8% 8%)",
    "--diag-hero-stroke": "hsl(34 14% 32%)",
    "--diag-hero-title": "hsl(40 20% 93%)",
    "--diag-hero-inner-bg": "hsl(30 7% 12.5%)",
    "--diag-hero-inner-stroke": "hsl(32 8% 24%)",
    "--diag-hero-inner-fg": "hsl(38 16% 87%)",
    "--diag-blue-bg": "hsl(206 24% 20%)",
    "--diag-blue-stroke": "hsl(206 28% 42%)",
    "--diag-blue-fg": "hsl(204 52% 82%)",
    "--diag-green-bg": "hsl(154 22% 18.5%)",
    "--diag-green-stroke": "hsl(152 24% 40%)",
    "--diag-green-fg": "hsl(150 40% 80%)",
    "--diag-red-bg": "hsl(12 24% 20%)",
    "--diag-red-stroke": "hsl(12 30% 44%)",
    "--diag-red-fg": "hsl(14 48% 82%)",
    "--diag-purple-bg": "hsl(270 18% 21%)",
    "--diag-purple-stroke": "hsl(268 24% 44%)",
    "--diag-purple-fg": "hsl(268 38% 83%)",
    "--diag-amber-bg": "hsl(36 24% 19.5%)",
    "--diag-amber-stroke": "hsl(36 30% 42%)",
    "--diag-amber-fg": "hsl(38 50% 80%)",
    "--diag-edge": "hsl(34 7% 54%)",
    "--diag-edge-strong": "hsl(152 34% 60%)",
    "--diag-edge-muted": "hsl(32 6% 38%)",
    "--diag-label-bg": "hsl(30 6% 10%)",
    "--diag-label-fg": "hsl(36 8% 76%)",
    "--diag-shadow": "hsl(0 0% 0% / 0.34)",
}

THEMES = {"light": LIGHT_TOKENS, "dark": DARK_TOKENS}


def resolve_css_vars(text: str, tokens: dict[str, str]) -> str:
    """Resolve var(--diag-..., optional fallback) with balanced-paren support for hsl()/nested var()."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        idx = text.find("var(", i)
        if idx == -1:
            out.append(text[i:])
            break
        out.append(text[i:idx])
        # Find matching ')' respecting nested parentheses
        depth = 0
        j = idx + 3
        end = -1
        while j < n:
            ch = text[j]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    end = j
                    break
            j += 1
        if end == -1:
            out.append(text[idx:])
            break
        inner = text[idx + 4 : end].strip()
        # Split on top-level comma
        comma_pos = -1
        cdepth = 0
        for k, ch in enumerate(inner):
            if ch == "(":
                cdepth += 1
            elif ch == ")":
                cdepth -= 1
            elif ch == "," and cdepth == 0:
                comma_pos = k
                break
        if comma_pos != -1:
            var_name = inner[:comma_pos].strip()
            fallback = inner[comma_pos + 1 :].strip()
        else:
            var_name = inner
            fallback = ""
        if var_name in tokens:
            out.append(tokens[var_name])
        elif fallback:
            out.append(resolve_css_vars(fallback, tokens))
        else:
            out.append(text[idx : end + 1])
        i = end + 1
    return "".join(out)


def parse_viewbox(svg_text: str) -> tuple[float, float, float, float]:
    root = ET.fromstring(svg_text)
    vb_raw = root.attrib.get("viewBox", "").strip()
    parts = re.split(r"[\s,]+", vb_raw)
    if len(parts) != 4:
        raise ValueError(f'Missing or invalid viewBox="{vb_raw}".')
    vx, vy, vw, vh = (float(p) for p in parts)
    if vw <= 0 or vh <= 0:
        raise ValueError(f'Invalid viewBox dimensions: "{vb_raw}".')
    return vx, vy, vw, vh


def tokens_to_css_block(selector: str, tokens: dict[str, str]) -> str:
    body = "\n".join(f"  {k}: {v};" for k, v in tokens.items())
    return f"{selector} {{\n{body}\n}}"


CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
GOOGLE_FONTS_CJK_LINK = (
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    'family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600'
    '&family=Noto+Sans+SC:wght@400;500;600&display=swap" />'
)


def shared_diag_css() -> str:
    return """
.diag-sans {
  font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", sans-serif;
}
.diag-mono {
  font-family: "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, Consolas, "PingFang SC", "Noto Sans SC", monospace;
}
.diag-serif {
  font-family: "Newsreader", Georgia, "Times New Roman", "Songti SC", "Noto Serif SC", serif;
}
.diag-card {
  filter: drop-shadow(0 2px 4px var(--diag-shadow));
}
"""


def scope_svg_ids(svg_text: str, prefix: str) -> str:
    """Prefix local id/url(#...)/href="#..." so two SVGs can coexist in one HTML page."""
    ids = set(re.findall(r'\bid="([^"]+)"', svg_text))
    scoped = svg_text
    for orig in sorted(ids, key=len, reverse=True):
        new_id = f"{prefix}-{orig}"
        scoped = scoped.replace(f'id="{orig}"', f'id="{new_id}"')
        scoped = scoped.replace(f"url(#{orig})", f"url(#{new_id})")
        scoped = scoped.replace(f'href="#{orig}"', f'href="#{new_id}"')
        scoped = scoped.replace(f'xlink:href="#{orig}"', f'xlink:href="#{new_id}"')
    return scoped


def resolve_standalone_svg(svg_text: str, theme: str) -> str:
    """Substitute var(--diag-*) tokens and inject typography styles + solid canvas background."""
    tokens = THEMES[theme]
    vx, vy, vw, vh = parse_viewbox(svg_text)

    resolved = resolve_css_vars(svg_text, tokens)
    style_block = (
        "<style>"
        '.diag-sans{font-family:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Noto Sans CJK SC",sans-serif;}'
        '.diag-mono{font-family:"JetBrains Mono","SFMono-Regular",ui-monospace,Menlo,Consolas,monospace;}'
        '.diag-serif{font-family:"Newsreader",Georgia,"Times New Roman",serif;}'
        f".diag-card{{filter:drop-shadow(0 2px 4px {tokens['--diag-shadow']});}}"
        "</style>"
        f'<rect x="{vx:g}" y="{vy:g}" width="{vw:g}" height="{vh:g}" rx="10" fill="{tokens["--diag-bg"]}" />'
    )
    # Insert right after opening <svg ...>
    return re.sub(r"(<svg\b[^>]*>)", lambda m: m.group(1) + "\n  " + style_block, resolved, count=1)


def build_dual_preview_html(svg_text: str, title: str, vb: tuple[float, float, float, float]) -> str:
    _, _, vw, vh = vb
    light_svg = scope_svg_ids(svg_text, "light")
    dark_svg = scope_svg_ids(svg_text, "dark")
    esc_title = html.escape(title)
    font_link = GOOGLE_FONTS_CJK_LINK if CJK_RE.search(svg_text) else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Editorial Paper Preview — {esc_title}</title>
  {font_link}
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 28px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #e9e5dc;
      color: #1c1917;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 20px;
    }}
    header h1 {{
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }}
    header code {{
      font-size: 12px;
      color: #57534e;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 24px;
    }}
    .panel {{
      border-radius: 14px;
      padding: 20px;
      border: 1px solid rgba(28, 25, 23, 0.12);
    }}
    .panel-light {{
      background: {LIGHT_TOKENS['--diag-page-bg']};
      color: {LIGHT_TOKENS['--diag-fg']};
    }}
    .panel-dark {{
      background: {DARK_TOKENS['--diag-page-bg']};
      color: {DARK_TOKENS['--diag-fg']};
      border-color: rgba(245, 240, 232, 0.12);
    }}
    .badge {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      opacity: 0.72;
      margin-bottom: 12px;
    }}
    .stage {{
      background: var(--diag-bg);
      border-radius: 12px;
      padding: 12px;
      border: 1px solid var(--diag-band-border);
    }}
    .stage svg {{
      display: block;
      width: 100%;
      max-width: {int(vw)}px;
      height: auto;
      margin: 0 auto;
    }}
    {tokens_to_css_block('.panel-light', LIGHT_TOKENS)}
    {tokens_to_css_block('.panel-dark', DARK_TOKENS)}
    {shared_diag_css()}
  </style>
</head>
<body>
  <header>
    <h1>Editorial Paper Dual-Theme QA — {esc_title}</h1>
    <code>viewBox: 0 0 {vw:g} {vh:g}</code>
  </header>
  <main class="grid">
    <section class="panel panel-light">
      <div class="badge">Light Theme · Botanical Sage &amp; Warm Linen · Canvas hsl(42 22% 97%)</div>
      <div class="stage">{light_svg}</div>
    </section>
    <section class="panel panel-dark">
      <div class="badge">Dark Theme · Botanical Sage &amp; Warm Linen · Canvas hsl(30 6% 10%)</div>
      <div class="stage">{dark_svg}</div>
    </section>
  </main>
</body>
</html>
"""


def build_single_theme_html(svg_text: str, theme: str, vw: float, vh: float, pad: int = 16) -> str:
    tokens = THEMES[theme]
    font_link = GOOGLE_FONTS_CJK_LINK if CJK_RE.search(svg_text) else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  {font_link}
  <style>
    html, body {{
      margin: 0;
      padding: 0;
      width: {int(round(vw)) + pad * 2}px;
      height: {int(round(vh)) + pad * 2}px;
      overflow: hidden;
      background: {tokens['--diag-page-bg']};
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .wrap {{
      width: {int(round(vw))}px;
      height: {int(round(vh))}px;
      background: var(--diag-bg);
      border-radius: 10px;
    }}
    .wrap svg {{
      display: block;
      width: {int(round(vw))}px;
      height: {int(round(vh))}px;
    }}
    {tokens_to_css_block(':root', tokens)}
    {shared_diag_css()}
  </style>
</head>
<body>
  <div class="wrap">{svg_text}</div>
</body>
</html>
"""


def find_chromium() -> str | None:
    candidates = [
        "chromium",
        "chromium-browser",
        "google-chrome",
        "google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/google-chrome",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for cand in candidates:
        found = shutil.which(cand) if "/" not in cand else (cand if Path(cand).is_file() else None)
        if found:
            return found
    return None


def render_png_chromium(
    chromium_bin: str,
    svg_text: str,
    theme: str,
    out_png: Path,
    vw: float,
    vh: float,
    scale: float,
) -> None:
    pad = 16
    win_w = int(round(vw)) + pad * 2
    win_h = int(round(vh)) + pad * 2
    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = Path(tmpdir) / f"{theme}.html"
        html_path.write_text(build_single_theme_html(svg_text, theme, vw, vh, pad=pad), encoding="utf-8")
        cmd = [
            chromium_bin,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--virtual-time-budget=5000",
            f"--force-device-scale-factor={scale:g}",
            f"--window-size={win_w},{win_h}",
            f"--screenshot={out_png}",
            html_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if proc.returncode != 0 or not out_png.is_file():
            raise RuntimeError(
                f"Chromium screenshot failed ({proc.returncode}): {(proc.stderr or proc.stdout).strip()}"
            )


def render_png_fallback(svg_text: str, theme: str, out_png: Path, vw: float, scale: float) -> str:
    resolved = resolve_standalone_svg(svg_text, theme)
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_svg = Path(tmpdir) / f"{theme}.svg"
            tmp_svg.write_text(resolved, encoding="utf-8")
            cmd = [rsvg, "-w", str(int(round(vw * scale))), "-o", str(out_png), str(tmp_svg)]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if proc.returncode == 0 and out_png.is_file():
                return "rsvg-convert"
    try:
        import cairosvg  # type: ignore

        cairosvg.svg2png(bytestring=resolved.encode("utf-8"), write_to=str(out_png), scale=scale)
        return "cairosvg"
    except ImportError:
        pass
    raise RuntimeError(
        "No PNG renderer found (tried chromium/google-chrome, rsvg-convert, cairosvg). "
        "Use --html-out or --resolve-dir instead."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate Editorial Paper Light/Dark HTML previews, standalone SVGs, and QA PNGs."
    )
    parser.add_argument("svg", type=Path, help="Input Editorial Paper SVG file")
    parser.add_argument("--html-out", type=Path, help="Write self-contained Light+Dark preview HTML")
    parser.add_argument("--resolve-dir", type=Path, help="Write token-resolved light/dark standalone SVGs into dir")
    parser.add_argument("--png-dir", type=Path, help="Render light/dark QA PNGs into dir")
    parser.add_argument("--scale", type=float, default=2.0, help="PNG render scale factor (default: 2.0)")
    args = parser.parse_args(argv)

    if not args.svg.is_file():
        print(f"ERROR: Input SVG not found: {args.svg}", file=sys.stderr)
        return 1

    if not (args.html_out or args.resolve_dir or args.png_dir):
        print("ERROR: Specify at least one of --html-out, --resolve-dir, or --png-dir.", file=sys.stderr)
        return 1

    svg_text = args.svg.read_text(encoding="utf-8")
    try:
        vb = parse_viewbox(svg_text)
    except (ET.ParseError, ValueError) as exc:
        print(f"ERROR: Invalid SVG: {exc}", file=sys.stderr)
        return 1

    _, _, vw, vh = vb
    stem = args.svg.stem

    if args.html_out:
        args.html_out.parent.mkdir(parents=True, exist_ok=True)
        args.html_out.write_text(build_dual_preview_html(svg_text, args.svg.name, vb), encoding="utf-8")
        print(f"HTML preview: {args.html_out}")

    if args.resolve_dir:
        args.resolve_dir.mkdir(parents=True, exist_ok=True)
        for theme in ("light", "dark"):
            out_svg = args.resolve_dir / f"{stem}-{theme}.svg"
            out_svg.write_text(resolve_standalone_svg(svg_text, theme), encoding="utf-8")
            print(f"Resolved SVG ({theme}): {out_svg}")

    if args.png_dir:
        args.png_dir.mkdir(parents=True, exist_ok=True)
        chromium_bin = find_chromium()
        for theme in ("light", "dark"):
            out_png = args.png_dir / f"{stem}-{theme}.png"
            try:
                if chromium_bin:
                    render_png_chromium(chromium_bin, svg_text, theme, out_png, vw, vh, args.scale)
                    engine = Path(chromium_bin).name
                else:
                    engine = render_png_fallback(svg_text, theme, out_png, vw, args.scale)
                print(f"PNG ({theme}, {engine}): {out_png}")
            except RuntimeError as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
