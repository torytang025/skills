#!/usr/bin/env python3
"""Deterministic validator for Editorial Paper dual-theme inline SVG diagrams.

Checks:
1. Strict XML syntax & comment hygiene (no illegal '--' inside XML comments).
2. Root <svg> declares explicit viewBox="minX minY W H" and omits fixed width/height.
3. No disallowed tags (<script>, <foreignObject>, <iframe>, <object>, <embed>, <link>, <style>)
   or dangerous attributes (on*, javascript:).
4. Dot-grid backdrop (<pattern id="dots"> + fill="url(#dots)").
5. Theme-token compliance: all var(--diag-*) names are valid canonical tokens, and no
   hardcoded structural hex/named colors (#fff, #000, #f5f5f5, etc.) unless --allow-swatch.
6. Typography floor: font-size >= 11.5px (recommended >= 12px).
7. Open-chevron marker enforcement (flags chunky filled triangle arrowheads).
8. Basic viewBox bounds check (elements stay inside viewBox with balanced outer padding).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DISALLOWED_TAGS = {
    "script",
    "foreignobject",
    "iframe",
    "object",
    "embed",
    "link",
    "style",
}

CANONICAL_DIAG_TOKENS = {
    "--diag-bg",
    "--diag-dot",
    "--diag-fg",
    "--diag-muted",
    "--diag-band",
    "--diag-band-border",
    "--diag-hero-bg",
    "--diag-hero-stroke",
    "--diag-hero-title",
    "--diag-hero-inner-bg",
    "--diag-hero-inner-stroke",
    "--diag-hero-inner-fg",
    "--diag-node-bg",
    "--diag-node-stroke",
    "--diag-node-fg",
    "--diag-focus-bg",
    "--diag-focus-stroke",
    "--diag-code-bg",
    "--diag-code-stroke",
    "--diag-code-fg",
    "--diag-sub-bg",
    "--diag-sub-stroke",
    "--diag-sub-fg",
    "--diag-blue-bg",
    "--diag-blue-stroke",
    "--diag-blue-fg",
    "--diag-green-bg",
    "--diag-green-stroke",
    "--diag-green-fg",
    "--diag-red-bg",
    "--diag-red-stroke",
    "--diag-red-fg",
    "--diag-purple-bg",
    "--diag-purple-stroke",
    "--diag-purple-fg",
    "--diag-amber-bg",
    "--diag-amber-stroke",
    "--diag-amber-fg",
    "--diag-edge",
    "--diag-edge-strong",
    "--diag-edge-muted",
    "--diag-label-bg",
    "--diag-label-fg",
    "--diag-shadow",
}

FORBIDDEN_STRUCTURAL_COLORS = {
    "#fff",
    "#ffffff",
    "#000",
    "#000000",
    "#f5f5f5",
    "white",
    "black",
}

VAR_RE = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)")
DIAG_TOKEN_RE = re.compile(r"--diag-[A-Za-z0-9_-]+")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
FUNC_COLOR_RE = re.compile(r"^(?:rgb|rgba|hsl|hsla)\s*\(", re.IGNORECASE)
NUM_RE = re.compile(r"^\s*([+-]?(?:\d+\.?\d*|\.\d+))")
COMMENT_RE = re.compile(r"<!--(.*?)-->", re.DOTALL)
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
FOUR_CHAR_PARALLEL_RE = re.compile(
    r"(?<![\u4e00-\u9fff])"
    r"([\u4e00-\u9fff]{4}(?:\s*[、/]\s*[\u4e00-\u9fff]{4})+(?:\s*[、/与和及]\s*[\u4e00-\u9fff]{4}))"
    r"(?![\u4e00-\u9fff])"
)
COINED_CJK_JARGON = (
    "实跑验真",
    "实跑挑刺",
    "异构实跑",
    "对抗验真",
    "固坑规范",
    "结构固坑",
    "写审同源",
    "终审收口",
    "物理确定性",
    "核心收效",
    "零污染镜像",
    "工作态切换",
    "资产工厂",
    "约束传播",
    "异构复核",
    "自进化",
    "全链路赋能",
    "全方位赋能",
    "端到端闭环",
)


def local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1].lower()
    return tag.lower()


def parse_float(value: str | None) -> float | None:
    if value is None:
        return None
    m = NUM_RE.match(value)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def validate_svg_file(
    svg_path: Path,
    *,
    allow_swatch: bool = False,
    require_dot_grid: bool = True,
) -> dict[str, object]:
    errors: list[str] = []
    warnings: list[str] = []

    if not svg_path.is_file():
        return {
            "file": str(svg_path),
            "ok": False,
            "errors": [f"File not found: {svg_path}"],
            "warnings": [],
        }

    raw = svg_path.read_text(encoding="utf-8")

    # 1. XML comment hygiene: disallow '--' inside comment body
    for match in COMMENT_RE.finditer(raw):
        body = match.group(1)
        if "--" in body:
            snippet = body.strip().replace("\n", " ")[:60]
            errors.append(
                f"XML comment contains illegal '--': <!-- {snippet} --> (replace '--' with 'to' or '-')."
            )

    # 2. Strict XML parse
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        errors.append(f"XML parse error: {exc} (check unescaped '&', '<', '>' or broken tags).")
        return {
            "file": str(svg_path),
            "ok": False,
            "errors": errors,
            "warnings": warnings,
        }

    if local_tag(root.tag) != "svg":
        errors.append(f"Root element must be <svg>, got <{local_tag(root.tag)}>.")
        return {
            "file": str(svg_path),
            "ok": False,
            "errors": errors,
            "warnings": warnings,
        }

    # 3. Root viewBox & responsive sizing
    vb_raw = root.attrib.get("viewBox", "").strip()
    vb: tuple[float, float, float, float] | None = None
    if not vb_raw:
        errors.append('Root <svg> is missing required viewBox="0 0 W H" attribute.')
    else:
        parts = re.split(r"[\s,]+", vb_raw)
        if len(parts) != 4:
            errors.append(f'Invalid viewBox="{vb_raw}": expected 4 numbers "minX minY W H".')
        else:
            try:
                vx, vy, vw, vh = (float(p) for p in parts)
                if vw <= 0 or vh <= 0:
                    errors.append(f'Invalid viewBox="{vb_raw}": width and height must be > 0.')
                else:
                    vb = (vx, vy, vw, vh)
            except ValueError:
                errors.append(f'Invalid viewBox="{vb_raw}": non-numeric coordinate.')

    if "width" in root.attrib or "height" in root.attrib:
        errors.append(
            "Root <svg> must omit fixed width/height attributes; rely on viewBox for Lightbox auto-fit and zoom."
        )

    if root.attrib.get("role") != "img":
        warnings.append('Root <svg> should include role="img" for accessibility.')
    if not root.attrib.get("aria-label", "").strip():
        warnings.append('Root <svg> should include a descriptive aria-label="..." attribute.')

    # Walk tree tracking ancestor context
    has_dots_pattern = False
    has_dots_backdrop = False
    seen_tokens: set[str] = set()
    min_margin_seen: float | None = None
    overflow_reported = 0
    band_rects: list[tuple[float, float, float, float]] = []
    hero_rects: list[tuple[float, float, float, float]] = []
    muted_texts: list[tuple[float, float]] = []
    label_masks: list[tuple[float, float, float, float]] = []

    def walk(elem: ET.Element, in_defs: bool, in_marker: bool) -> None:
        nonlocal has_dots_pattern, has_dots_backdrop, min_margin_seen, overflow_reported

        tag = local_tag(elem.tag)
        if tag in DISALLOWED_TAGS:
            errors.append(f"Disallowed tag <{tag}> is stripped by sanitizers and forbidden.")

        # Check attributes for security & tokens
        for attr_name, attr_val in elem.attrib.items():
            aname = local_tag(attr_name)
            aval = attr_val.strip()
            alow = aval.lower()

            if aname.startswith("on"):
                errors.append(f"Disallowed inline event handler attribute '{aname}' on <{tag}>.")
            if "javascript:" in alow:
                errors.append(f"Disallowed javascript: URI in '{aname}' on <{tag}>.")

            # Validate all --diag-* token names (including inside nested var() fallbacks)
            for token in DIAG_TOKEN_RE.findall(aval):
                seen_tokens.add(token)
                if token not in CANONICAL_DIAG_TOKENS:
                    errors.append(
                        f"Unknown Editorial Paper token '{token}' on <{tag} {aname}=...>."
                    )

            # Hardcoded color check on fill / stroke
            if aname in ("fill", "stroke") and aval:
                if alow in ("none", "transparent", "currentcolor", "inherit"):
                    pass
                elif alow.startswith("url(") or alow.startswith("var("):
                    pass
                elif alow in FORBIDDEN_STRUCTURAL_COLORS:
                    errors.append(
                        f"Hardcoded structural color {aname}=\"{aval}\" on <{tag}> breaks Light/Dark themes; use var(--diag-*)."
                    )
                elif HEX_COLOR_RE.match(aval) or FUNC_COLOR_RE.match(aval):
                    if not allow_swatch:
                        errors.append(
                            f"Hardcoded color {aname}=\"{aval}\" on <{tag}>; use var(--diag-*) (or pass --allow-swatch for literal color-swatch demos)."
                        )
                elif not allow_swatch:
                    # Named CSS color
                    errors.append(
                        f"Hardcoded named color {aname}=\"{aval}\" on <{tag}>; use var(--diag-*)."
                    )

        # Dot-grid pattern detection
        if tag == "pattern" and elem.attrib.get("id") == "dots":
            has_dots_pattern = True
        if tag == "rect" and elem.attrib.get("fill", "").strip() == "url(#dots)":
            has_dots_backdrop = True

        # Open-chevron marker check
        if in_marker:
            if tag == "polygon":
                errors.append(
                    "Marker uses filled <polygon>; Editorial Paper requires open-chevron <path fill=\"none\" ...> arrowheads."
                )
            elif tag == "path":
                mfill = elem.attrib.get("fill", "").strip().lower()
                if mfill and mfill != "none":
                    errors.append(
                        f'Marker <path> has fill="{mfill}"; Editorial Paper requires open-chevron arrowheads with fill="none".'
                    )
                elif not mfill:
                    errors.append(
                        'Marker <path> omits fill="none" (defaults to filled black); set fill="none" for open-chevron arrowheads.'
                    )

        # Font-size floor, dark-hero contrast tracking & CJK plain-copy check
        if tag in ("text", "tspan"):
            if tag == "text" and not in_defs:
                txt = re.sub(r"\s+", " ", "".join(elem.itertext())).strip()
                if txt and CJK_CHAR_RE.search(txt):
                    for term in COINED_CJK_JARGON:
                        if term in txt:
                            warnings.append(
                                f"Coined CJK shorthand '{term}' in <text> ('{txt[:28]}'); use plain engineering wording instead of opaque abbreviations."
                            )
                    for m in FOUR_CHAR_PARALLEL_RE.finditer(txt):
                        warnings.append(
                            f"Forced 4-character CJK parallel list '{m.group(1)}' in <text>; prefer plain wording over forced symmetry."
                        )
            if "var(--diag-muted)" in elem.attrib.get("fill", ""):
                tx = parse_float(elem.attrib.get("x"))
                ty = parse_float(elem.attrib.get("y"))
                if tx is not None and ty is not None:
                    muted_texts.append((tx, ty))
            fsize = parse_float(elem.attrib.get("font-size"))
            if fsize is not None:
                if fsize < 11.5:
                    errors.append(
                        f"Font size {fsize:g}px on <{tag}> is below minimum 11.5px floor (recommended >= 12px)."
                    )
                elif fsize < 12.0:
                    warnings.append(
                        f"Font size {fsize:g}px on <{tag}> is tight; recommended >= 12px."
                    )

        # Basic bounds / outer padding check for non-defs shapes
        if vb is not None and not in_defs and tag in ("rect", "circle"):
            vx, vy, vw, vh = vb
            is_backdrop = tag == "rect" and elem.attrib.get("fill", "").strip() == "url(#dots)"
            if not is_backdrop:
                if tag == "rect":
                    rx = parse_float(elem.attrib.get("x"))
                    ry = parse_float(elem.attrib.get("y"))
                    rw = parse_float(elem.attrib.get("width"))
                    rh = parse_float(elem.attrib.get("height"))
                    if None not in (rx, ry, rw, rh):
                        assert rx is not None and ry is not None and rw is not None and rh is not None
                        margins = [rx - vx, ry - vy, (vx + vw) - (rx + rw), (vy + vh) - (ry + rh)]
                        m_min = min(margins)
                        if m_min < 0 and overflow_reported < 5:
                            overflow_reported += 1
                            errors.append(
                                f"<rect x={rx:g} y={ry:g} width={rw:g} height={rh:g}> exceeds viewBox \"{vb_raw}\"."
                            )
                        elif min_margin_seen is None or m_min < min_margin_seen:
                            min_margin_seen = m_min
                        rfill = elem.attrib.get("fill", "").strip()
                        if "var(--diag-band)" in rfill and elem.attrib.get("stroke-dasharray"):
                            band_rects.append((rx, ry, rx + rw, ry + rh))
                        elif "var(--diag-hero-bg)" in rfill:
                            hero_rects.append((rx, ry, rx + rw, ry + rh))
                        elif "var(--diag-label-bg)" in rfill:
                            label_masks.append((rx, ry, rx + rw, ry + rh))
                elif tag == "circle":
                    cx = parse_float(elem.attrib.get("cx"))
                    cy = parse_float(elem.attrib.get("cy"))
                    cr = parse_float(elem.attrib.get("r"))
                    if None not in (cx, cy, cr):
                        assert cx is not None and cy is not None and cr is not None
                        margins = [
                            (cx - cr) - vx,
                            (cy - cr) - vy,
                            (vx + vw) - (cx + cr),
                            (vy + vh) - (cy + cr),
                        ]
                        m_min = min(margins)
                        if m_min < 0 and overflow_reported < 5:
                            overflow_reported += 1
                            errors.append(
                                f"<circle cx={cx:g} cy={cy:g} r={cr:g}> exceeds viewBox \"{vb_raw}\"."
                            )
                        elif min_margin_seen is None or m_min < min_margin_seen:
                            min_margin_seen = m_min
                        rfill = elem.attrib.get("fill", "").strip()
                        if "var(--diag-band)" in rfill and elem.attrib.get("stroke-dasharray"):
                            band_rects.append((rx, ry, rx + rw, ry + rh))
                        elif "var(--diag-hero-bg)" in rfill:
                            hero_rects.append((rx, ry, rx + rw, ry + rh))
                        elif "var(--diag-label-bg)" in rfill:
                            label_masks.append((rx, ry, rx + rw, ry + rh))

        child_in_defs = in_defs or (tag == "defs")
        child_in_marker = in_marker or (tag == "marker")
        for child in elem:
            walk(child, child_in_defs, child_in_marker)

    walk(root, False, False)

    # Remind about heavy dark slabs in Light-mode flowcharts
    if hero_rects:
        warnings.append(
            "Diagram uses --diag-hero-bg; prefer recessed warm-linen --diag-code-bg for code/struct wells to keep Light/Dark polarity consistent (avoid large dark slabs in Light flowcharts)."
        )

    # Check if muted text sits geometrically inside a dark hero/code well
    for tx, ty in muted_texts:
        for hx1, hy1, hx2, hy2 in hero_rects:
            if hx1 <= tx <= hx2 and hy1 <= ty <= hy2:
                warnings.append(
                    "Text inside dark hero/code well uses var(--diag-muted) (low contrast on dark espresso); use var(--diag-hero-inner-fg) instead."
                )

    # Check if pill-masked edge labels straddle a dashed swimlane border
    for lx1, ly1, lx2, ly2 in label_masks:
        for bx1, by1, bx2, by2 in band_rects:
            if ly2 > by1 and ly1 < by2:
                if (lx1 < bx1 < lx2) or (lx1 < bx2 < lx2):
                    warnings.append(
                        f"Edge label mask ({lx1:g}..{lx2:g}) straddles a dashed swimlane border; keep pill masks strictly inside the open gutter."
                    )

    if require_dot_grid:
        if not has_dots_pattern:
            errors.append('Missing 16x16 dot-grid <pattern id="dots"> inside <defs>.')
        if not has_dots_backdrop:
            errors.append('Missing full-bleed dot-grid backdrop <rect fill="url(#dots)" />.')

    if not seen_tokens:
        warnings.append("No var(--diag-*) theme tokens detected; verify Light/Dark theme support.")

    if min_margin_seen is not None and 0 <= min_margin_seen < 12:
        warnings.append(
            f"Minimum outer margin is {min_margin_seen:g}px (recommended 16–24px for balanced Lightbox auto-fit)."
        )

    return {
        "file": str(svg_path),
        "ok": len(errors) == 0,
        "viewBox": vb_raw or None,
        "tokens_used": sorted(seen_tokens),
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Editorial Paper inline SVG diagrams against XML, security, and design-token rules."
    )
    parser.add_argument("files", nargs="+", type=Path, help="SVG file(s) to validate")
    parser.add_argument(
        "--allow-swatch",
        action="store_true",
        help="Allow non-black/white literal hex colors (for literal color-swatch demos).",
    )
    parser.add_argument(
        "--no-dot-grid",
        action="store_true",
        help="Do not require <pattern id='dots'> backdrop.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    args = parser.parse_args(argv)

    results = [
        validate_svg_file(
            path,
            allow_swatch=args.allow_swatch,
            require_dot_grid=not args.no_dot_grid,
        )
        for path in args.files
    ]

    all_ok = all(r["ok"] for r in results)
    if args.json:
        print(json.dumps({"ok": all_ok, "results": results}, indent=2, ensure_ascii=False))
    else:
        for res in results:
            status = "PASS" if res["ok"] else "FAIL"
            print(f"[{status}] {res['file']} (viewBox={res.get('viewBox')}, tokens={len(res.get('tokens_used', []))})")
            for warn in res["warnings"]:
                print(f"  WARN:  {warn}")
            for err in res["errors"]:
                print(f"  ERROR: {err}", file=sys.stderr)

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
