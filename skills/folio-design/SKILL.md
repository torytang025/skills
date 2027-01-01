---
name: folio-design
description: >-
  Folio Design — Editorial Paper (杂志编辑风) visual system for 16:9 article covers and dual-theme
  inline SVG diagrams (--diag-* Light/Dark tokens, linting, QA rendering). Use when creating or
  styling article covers, architecture graphs, flowcharts, comparison visuals, or CMS diagrams
  ("封面图", "文章封面", "技术配图", "流程图", "架构图", "杂志编辑风", "Folio", "Editorial Paper",
  "双主题 SVG", "博客插图"). Not for raw UI/IDE screenshots or photography.
metadata:
  version: "1.2.1"
---

# Folio Design

Produce cohesive **Folio Design / Editorial Paper（杂志编辑风）** article covers and dual-theme technical diagrams that share one visual language across Light and Dark themes, from hero headers down to small card thumbnails.

## Step 1: Choose the Visual Medium

Classify every visual request before generating assets so static imagery, vector diagrams, and real screenshots are never mixed up:

| Visual Need | Target Format | Rule |
| :--- | :--- | :--- |
| **Article Cover** (`mainImage` / OG / RSS / Hero) | Static **16:9 JPG** (`1344×756` or `1200×675`) | Always static raster (OpenGraph / Twitter Card / RSS require raster). Follow **Step 2A**. |
| **Architecture / Data Structure / Diff / Multi-Stage Pipeline / Twin-Column Comparison** | **Inline SVG** (`engine: "svg"`) | Default for all technical diagrams. Uses theme-adaptive `--diag-*` tokens for seamless Light & Dark rendering and lossless zoom. Follow **Step 2B**. |
| **Simple Low-Density Linear Flowchart** | **Mermaid** (`engine: "mermaid"`) | Only when auto-layout suffices. Any aligned comparison, twin-column layout, swimlane, or code-pointer diagram **must** use inline SVG instead. |
| **Real Software UI / IDE / DevTools / Plugin Screenshots & Photos** | Static **PNG / WebP / JPG** | Never redraw real tool UIs as SVG; keep original raster screenshots. |

## Step 2A: Article Cover Workflow (16:9 Raster)

Read [references/design-tokens.md](references/design-tokens.md) for the full cover palette, typography hierarchy, and prompt blueprint.

Core rules (every cover must satisfy all five):
1. **Concrete mechanism, never abstract art**: Depict the actual architecture, data structure, before/after diff, or pipeline taught in the article (e.g., request routing pipeline, state machine, distributed consensus, data flow, or comparison). Never generate vague geometric gradients or generic emoji slides.
2. **Full-bleed 16:9 framing**: `1344×756` or `1200×675` with zero outer picture frame or browser window border; must remain legible scaled down to a `256×144` thumbnail.
3. **Editorial Paper canvas**: Warm off-white paper (`#F7F5F0`) with a subtle architectural dot grid.
4. **Structured typography block (top-left or left)**:
   - *Eyebrow*: muted uppercase monospace series/topic tag (optionally paired with a minimal muted icon matching the article's domain).
   - *Title*: bold deep charcoal (`#1C1917`) editorial serif (`Newsreader`-like), 1–2 concise lines (shorten long titles cleanly).
   - *Subtitle*: concise warm-gray sans-serif takeaway line.
5. **Visual centerpiece (lower-center or right)**: Elevated crisp warm-linen cards with hairline borders and soft shadow, **restrained Botanical Sage focal highlight**, recessed warm-linen code/JSON wells (or at most 1 compact muted charcoal snippet only when depicting a literal terminal), muted archival Morandi accents (botanical sage, dusty sky blue, muted terracotta-coral, warm oat/amber), and thin hairline connectors with dot origins (`●───▶`).

Generate the cover via one of two routes (always provide a concise `alt` description of the concrete mechanism depicted):
- **Deterministic Vector Route (Preferred for zero-typo covers or code-only agents)**: Run `scripts/render_cover_16x9.py` (Headless Chromium 2× DPR, zero third-party Python deps) with `--preset 16x9` (`1344×756` / `2688×1512`), `github-og` (`1280×640`), or `readme-banner` (`1200×300`), pairing left editorial typography with `--diagram-svg <path>`, `--art <modular-stack|signal-routing|diagnostic-prism|path>` (wordless Editorial plate blended via `multiply` + radial feather), or `--spec-json` (`cards` / `stats`).
- **Generative Route (Optional)**: When bespoke illustration is required, assemble the prompt blueprint in [references/design-tokens.md](references/design-tokens.md) and call the available image-generation tool.

## Step 2B: Technical Diagram Workflow (Inline SVG / Mermaid)

Read [references/design-tokens.md](references/design-tokens.md) for the complete `--diag-*` Light/Dark token table and [references/svg-patterns.md](references/svg-patterns.md) for copy-ready card, swimlane, arrow, and pill-mask snippets. **Pick the closest golden master below before starting from scratch** (or use [assets/diagram-template.svg](assets/diagram-template.svg) for bespoke layouts):

| Diagram Type | Golden Master | Primary Pattern |
| :--- | :--- | :--- |
| Multi-stage pipeline & fan-out | [examples/sample-pipeline.svg](examples/sample-pipeline.svg) | 3 dashed swimlanes + code well + `1→3` orthogonal fan-out |
| Layered system architecture | [examples/layered-architecture.svg](examples/layered-architecture.svg) | 4 horizontal tiers + single Botanical Sage core layer |
| Two-phase / RPC sequence | [examples/two-phase-sequence.svg](examples/two-phase-sequence.svg) | Lifelines + numbered phase bands + sync/async return arrows |
| State machine / lifecycle | [examples/state-machine.svg](examples/state-machine.svg) | Directed state graph + guard-fail return lane |
| Before/After or A/B comparison | [examples/twin-column-comparison.svg](examples/twin-column-comparison.svg) | Symmetric twin columns + contrast pills |
| Latency / waterfall breakdown | [examples/latency-breakdown.svg](examples/latency-breakdown.svg) | Horizontal span bars + bottleneck focal highlight |

### Editorial Paper SVG Signature (7 Required Patterns)

1. **Theme tokens only (`var(--diag-*)`)**: Never hardcode light/dark structural colors (`#fff`, `#000`, `#f5f5f5`). The sole exception is literal color-swatch demos (e.g., displaying palette hex samples inside a color specification article).
2. **16×16 dot-grid backdrop**: Every SVG begins with `<rect x="0" y="0" width="W" height="H" rx="10" fill="url(#dots)" />` backed by `<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">`.
3. **Typography classes & size floor**: Use `class="diag-sans"` (headings/prose), `class="diag-mono"` (APIs/code/filenames/edge verbs), and `class="diag-serif"` (optional editorial emphasis). Keep text `>= 12px` (never `< 11.5px`).
4. **Zero Black Slabs · Single Sage Focal Hierarchy (Botanical Sage & Warm Linen)**: Avoid heavy dark blocks in Light-mode flowcharts—they hijack focal gravity and invert polarity in Dark mode. Instead, keep ~85% of cards calm warm linen (`--diag-node-bg`), place code/struct snippets inside **recessed tonal linen wells** (`var(--diag-code-bg, var(--diag-sub-bg))`—same recessed polarity in both Light and Dark), highlight **one primary focal stage** with Botanical Sage (`var(--diag-focus-bg, var(--diag-green-bg))` + `--diag-focus-stroke`), and express outcome states via compact Morandi status pills (`blue`/`green`/`red`/`purple`/`amber`) on neutral cards.
5. **Dot-origin open-chevron arrows (`●───▶`)**: Place `<circle r="3" />` or `r="3.5"` on primary connector origins and use open-chevron `<marker>` arrowheads (`M 1.2 1.8 L 8.4 5 L 1.2 8.2`, `fill="none"`)—never chunky filled triangles. For `1 → N` fan-outs, route clean orthogonal trunks with rounded `Q` elbows instead of diagonal arrows crossing stems.
6. **Open-corridor pill-masked edge labels**: Whenever text sits over a connector line, render a rounded `<rect rx="5" fill="var(--diag-label-bg)" />` (or `var(--diag-band)` inside a swimlane) strictly inside the open corridor between swimlanes—never straddling dashed borders or colliding with fork junctions.
7. **Strict Z-order (paint order)**: Draw layers in exact order:
   1. Dot-grid backdrop
   2. Background swimlanes / dashed stage bands (`--diag-band` / `--diag-band-border`)
   3. Connectors & dot origins
   4. Elevated cards (`<g class="diag-card">`)
   5. Pill-masked edge labels

### Engineering & Security Rules

- **Mandatory `viewBox="0 0 W H"`** with balanced `16–24px` outer padding, and **omit fixed `width`/`height`** on `<svg>` so Lightbox containers auto-fit and zoom cleanly (50%–400%).
- **No disallowed tags or attributes**: Never include `<script>`, `<foreignObject>`, `<iframe>`, `<object>`, `<embed>`, `<link>`, `<style>`, `on*` handlers, or `javascript:` URIs.
- **Short local IDs**: Use simple IDs (`dots`, `arr`, `arr-strong`); host renderers scope IDs per diagram block automatically.
- **Strict XML hygiene**: Never write `--` inside XML comments (`<!-- step A to B -->`, not `<!-- step A -- B -->`); always escape `&amp;`, `&lt;`, `&gt;` in text nodes.
- **Plain engineering wording over forced symmetry**: Never compress ideas into opaque shorthand or coined 4-character slogans just to fit card widths.

### Mermaid Fallback Rules

When `engine: "mermaid"` is chosen for a simple linear flow: keep labels concise and **omit custom inline hex styling** (`style A fill:#fff`) so the host's Light/Dark warm `themeVariables` govern colors consistently.

## Step 3: Mandatory Pre-Publish QA Gate

Never deliver a cover or SVG diagram without passing both automated checks and visual inspection:

### For SVG Diagrams
```bash
# 1. Run deterministic XML, security, token, typography, and marker validation
python3 scripts/validate_svg.py path/to/diagram.svg
# (Add --allow-swatch only for literal color-swatch demos)

# 2. Generate Light + Dark side-by-side HTML preview and PNGs for visual inspection
python3 scripts/render_preview.py path/to/diagram.svg \
  --html-out /tmp/diagram-preview.html \
  --png-dir /tmp/diagram-qa
```

Visually inspect the rendered **Light** and **Dark** PNGs directly to confirm:
- Zero text/box overlap and zero clipped text near card edges.
- Zero swimlane backgrounds occluding bridging nodes or arrows.
- Clear contrast and identical visual hierarchy in both Light (`hsl(42 18% 97.5%)`) and Dark (`hsl(30 6% 7.5%)`) themes.
- Balanced `16–24px` outer padding inside `viewBox` for clean Lightbox auto-fit.
- Accurate technical symbols, arrows, and terminology.

### For Article Covers
Visually inspect the generated 16:9 image directly to confirm:
- Zero spelling errors, mangled code tokens, or broken arrows.
- Warm `#F7F5F0` dot-grid canvas with crisp editorial serif title, elevated warm-linen cards, and restrained Botanical Sage focal contrast.
- Legible hierarchy even at `256×144` thumbnail scale.

## Step 4: Delivery & Optional CMS Integration

- **Standalone delivery**: Return the final `.svg` (plus optional self-contained Light/Dark preview HTML or resolved Light/Dark `.svg` / `.png` exports from `scripts/render_preview.py`) or the 16:9 cover `.jpg` + `alt` text.
- **Host websites adopting the system**: Include [assets/editorial-paper-tokens.css](assets/editorial-paper-tokens.css) in global styles so inline `--diag-*` SVGs adapt automatically to Light and Dark themes.
- **Sanity CMS / Blog publishing**: Read [references/sanity-cms.md](references/sanity-cms.md) for the `_type: "diagram"` Portable Text JSON contract, backup-before-patch workflow, orphaned `sanity.imageAsset` cleanup check, and Markdown export verification.

## Bundled Resources

- [references/design-tokens.md](references/design-tokens.md) — Complete `--diag-*` Light/Dark token table & cover visual/prompt blueprint.
- [references/svg-patterns.md](references/svg-patterns.md) — Reusable SVG primitives, markers, cards, swimlanes, arrows, pill masks, and anti-patterns.
- [references/sanity-cms.md](references/sanity-cms.md) — Sanity Portable Text schema, sanitizer contract, asset hygiene, and `/md` export checks.
- [assets/editorial-paper-tokens.css](assets/editorial-paper-tokens.css) — Drop-in Light/Dark CSS tokens and `.diag-*` typography/shadow classes.
- [assets/diagram-template.svg](assets/diagram-template.svg) — Canonical Editorial Paper SVG starter template.
- `assets/artwork/` — 3 wordless Editorial plates (`modular-stack.jpg`, `signal-routing.jpg`, `diagnostic-prism.jpg`) for `render_cover_16x9.py --art`.
- `scripts/render_cover_16x9.py` — Deterministic 2× DPR cover renderer (`16x9` / `github-og` / `readme-banner`) supporting `--diagram-svg`, `--art`, and `--spec-json`.
- `scripts/validate_svg.py` — Deterministic SVG linter enforcing XML, security, token, font, and marker rules.
- `scripts/render_preview.py` — Dual-theme HTML previewer, standalone CSS-var resolver, and headless PNG renderer for visual QA.
- `examples/` — 6 verified golden SVG masters (`sample-pipeline.svg`, `layered-architecture.svg`, `two-phase-sequence.svg`, `state-machine.svg`, `twin-column-comparison.svg`, `latency-breakdown.svg`).
