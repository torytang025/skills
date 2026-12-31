# Editorial Paper Design Tokens & Cover Blueprint

Complete color, typography, and composition specification for both **16:9 Article Covers** and **Dual-Theme `--diag-*` Inline SVG Diagrams**.

---

## 1. Inline SVG Theme Token System (`--diag-*`) — Botanical Sage & Warm Linen

Default palette: **Botanical Sage & Warm Linen（暖亚麻 + 苔藓绿 · 森系档案馆风）**. Never hardcode light/dark page colors (`#ffffff`, `#000000`, `#f5f5f5`) for structural backgrounds, borders, or text. Reference the CSS variables below so a single inline SVG preserves **identical visual hierarchy and polarity** across Light and Dark themes.

> **Sole exception**: Literal color-swatch demos (e.g., displaying hex palette samples inside a color guide) may use explicit hex colors for the swatch squares themselves; pass `--allow-swatch` to `scripts/validate_svg.py`.

| Role | CSS Variable | Light Value | Dark Value | Typical Usage |
| :--- | :--- | :--- | :--- | :--- |
| Page background (host) | *(page wrapper)* | `hsl(42 18% 97.5%)` | `hsl(30 6% 7.5%)` | Surrounding article canvas |
| Canvas background | `var(--diag-bg)` | `hsl(42 22% 97%)` | `hsl(30 6% 10%)` | Applied by outer diagram wrapper |
| Dot-grid pattern | `var(--diag-dot)` | `hsl(34 10% 22% / 0.10)` | `hsl(40 16% 90% / 0.09)` | `<pattern id="dots">` background dots |
| Primary text | `var(--diag-fg)` | `hsl(30 10% 18%)` | `hsl(40 14% 92%)` | Section titles, brackets, strong labels |
| Muted text | `var(--diag-muted)` | `hsl(32 7% 46%)` | `hsl(34 6% 60%)` | Subtitles, stage headers, axis labels |
| Swimlane / group fill | `var(--diag-band)` | `hsl(40 16% 94%)` | `hsl(30 6% 12.5%)` | Dashed stage containers & numbered bands |
| Swimlane / group stroke | `var(--diag-band-border)` | `hsl(36 11% 80%)` | `hsl(32 6% 24%)` | Dashed stage borders (`stroke-dasharray="5 4"`) |
| **Standard Card** | `--diag-node-bg` / `-stroke` / `-fg` | `hsl(42 35% 99.5%)` / `hsl(36 11% 82%)` / `hsl(30 10% 18%)` | `hsl(30 6% 16.5%)` / `hsl(32 6% 27%)` / `hsl(40 14% 92%)` | Default elevated diagram cards (~85% of surfaces) |
| **Recessed Code / Struct Well** | `--diag-code-bg` / `-stroke` / `-fg` | `hsl(38 16% 92%)` / `hsl(36 12% 80%)` / `hsl(30 12% 24%)` | `hsl(30 7% 11.5%)` / `hsl(34 7% 22%)` / `hsl(38 14% 84%)` | Code / JSON / struct slots (recessed in **both** Light and Dark; use `var(--diag-code-bg, var(--diag-sub-bg))` for backward compatibility with older host CSS) |
| **Primary Focal Card (Sage)** | `--diag-focus-bg` / `--diag-focus-stroke` | `hsl(152 24% 96.5%)` / `hsl(154 28% 40%)` | `hsl(154 18% 17.5%)` / `hsl(152 38% 58%)` | Single primary focal stage (`stroke-width="1.8"`; use `var(--diag-focus-bg, var(--diag-green-bg))` fallback) |
| Sub / Secondary Card | `--diag-sub-bg` / `-stroke` / `-fg` | `hsl(40 18% 95%)` / `hsl(36 10% 83%)` / `hsl(30 8% 34%)` | `hsl(30 6% 14%)` / `hsl(32 6% 23%)` / `hsl(36 8% 76%)` | Auxiliary nodes (metadata, queues, caches, helpers) |
| **Blue Semantic** | `--diag-blue-bg` / `-stroke` / `-fg` | Soft dusty sky (`204°`) | Deep slate-sky (`206°`) | Reuse / Match / Cache Hit / Read / Info pill |
| **Green Semantic (Sage)** | `--diag-green-bg` / `-stroke` / `-fg` | Soft botanical sage (`152°`) | Deep forest-sage (`154°`) | Active Focal Tag / Create / Commit / Enqueue / Success |
| **Red Semantic** | `--diag-red-bg` / `-stroke` / `-fg` | Soft terracotta-rose (`12°`) | Deep muted clay (`12°`) | Delete / Reject / Error / Removal (often dashed card border) |
| **Purple Semantic** | `--diag-purple-bg` / `-stroke` / `-fg` | Soft archival lavender (`268°`) | Deep muted plum (`270°`) | Move / Route / Transform / Rewrite |
| **Amber Semantic** | `--diag-amber-bg` / `-stroke` / `-fg` | Soft warm oat-amber (`38°`) | Deep warm ochre (`36°`) | Retry / Pending / Review / Auxiliary accent |
| Connectors | `--diag-edge` / `-strong` / `-muted` | Warm taupe / Botanical Sage (`154°`) / light stone | Soft stone / Luminous Sage (`152°`) / muted stone | Secondary, primary focal path, and muted arrows |
| Edge Label Mask | `--diag-label-bg` / `-fg` | Matches `--diag-bg` | Matches `--diag-bg` | Solid mask `<rect>` behind text sitting on lines |
| Card Shadow | `var(--diag-shadow)` | `hsl(30 14% 16% / 0.06)` | `hsl(0 0% 0% / 0.34)` | Used by `.diag-card` `drop-shadow(0 2px 4px ...)` |
| *Optional Dark Terminal* | `--diag-hero-bg` / `-stroke` / `-title` / `-inner-*` | Warm espresso (`30° 22%`) | Deep obsidian (`30° 8%`) | Retained for legacy compatibility or literal CLI terminal screenshots only; **do not** use large dark slabs in Light-mode flowcharts |

See [../assets/editorial-paper-tokens.css](../assets/editorial-paper-tokens.css) for the complete drop-in CSS definitions and `.diag-sans`, `.diag-mono`, `.diag-serif`, `.diag-card` classes.

---

## 2. Article Cover Specification (`16:9` Static Raster)

Covers establish the Editorial Paper identity from full-width hero view down to `256×144` card thumbnails.

### Dimensions & Framing
- **Format**: Static 16:9 JPG (`1344×756` preferred, or `1200×675`).
- **Framing**: Full-bleed edge-to-edge editorial paper canvas. **Zero** outer frame, device mockup bezel, or browser window chrome.
- **Thumbnail legibility**: Every cover must remain immediately scannable at `256×144`—keep text minimal, contrast crisp, and diagram silhouettes bold enough to read when small.

### Palette
- **Canvas**: Warm off-white linen editorial paper (`#F7F5F0`) with a faint architectural dot grid.
- **Primary ink**: Deep warm charcoal `#2B2622` (editorial serif title, crisp anchors).
- **Elevated standard cards**: Crisp warm ivory `#FFFDF9` with subtle warm linen hairline border and gentle soft drop shadow.
- **Code / struct wells**: Recessed warm linen `#EAE6DD` with crisp dark monospace ink (avoid oversized jet-black blocks; reserve compact dark charcoal `#2E2A26` only when illustrating a literal CLI terminal window).
- **Signature focal & Morandi accents** (pick Botanical Sage as primary focal + at most 1–2 secondary semantic tints):
  - Botanical Sage (`#4B7A62` / soft sage tint) — primary focal stage / create / synced / clean
  - Dusty Sky Blue — reuse / cache hit / read / active state
  - Muted Terracotta-Coral — warning / delete / reject / breaking
  - Warm Oat / Amber — retry / pending / secondary / auxiliary

### Typography Block (Top-Left or Left)
1. **Eyebrow**: Small muted uppercase monospace topic or series tag (optionally paired with a minimal muted topic icon), e.g.:
   - `SYSTEM ARCHITECTURE · PART 2`
   - `ENGINEERING RFC · WORKFLOW`
   - `AI AGENTS · ORCHESTRATION`
2. **Title**: Bold deep charcoal (`#1C1917`) editorial serif (`Newsreader`-like), **1–2 concise lines**. Shorten long article headlines cleanly rather than cramming 3+ lines.
3. **Subtitle**: One concise warm-gray sans-serif takeaway line clarifying the mechanism.

### Visual Centerpiece (Lower-Center or Right)
- Visualize the **concrete mechanism, architecture, comparison, or pipeline** from the article.
- Compose with elevated crisp warm-ivory cards (`#FFFDF9`), **recessed warm-linen code/struct wells (`#EAE6DD`)**, **one Botanical Sage (`#4B7A62` border + soft sage wash) focal highlight card**, restrained archival Morandi status pills (dusty sky blue, sage green, muted terracotta-rose, warm oat), and thin hairline connectors starting from small circular dot origins (`●───▶`) with open chevron tips.
- Avoid: heavy oversized black slabs that break warm-linen harmony, abstract swirls, neon cyberpunk glow, decorative stock gradients, 3D glassmorphism blobs, or emoji-heavy slide layouts.

### Deterministic Vector Cover Renderer (`scripts/render_cover_16x9.py`)

For zero-typo covers (or code-only environments without an image generator), render directly at 2× DPR via Headless Chromium:
- **Presets (`--preset`)**: `16x9` (`1344×756`, default), `github-og` (`1280×640`), `readme-banner` (`1200×300`), with `--scale 2` (default) or `--scale 1` and `.png`/`.jpg` output.
- **Right visual slot**: `--diagram-svg <path>`, `--art <modular-stack|signal-routing|diagnostic-prism|path>` (wordless Editorial plates blended into `#F7F5F0` via `mix-blend-mode: multiply` + radial feather mask), or `--spec-json` (`cards` / `stats`).

### Image-Generation Prompt Blueprint

Assemble prompts using this concrete structure before calling `image-generator` or any image model:

```text
Editorial magazine technical illustration in warm minimalist Editorial Paper (Botanical Sage & Warm Linen) style, full-bleed 16:9 aspect ratio (1344x756), zero outer frame or border.

Canvas: Warm off-white linen editorial paper (#F7F5F0) with a faint architectural dot grid across the entire background.

Typography (top-left):
- Eyebrow: small muted warm-taupe uppercase monospace label "<SERIES · TOPIC>" [optional: paired with a minimal muted icon matching the article's domain].
- Title: bold deep warm-charcoal (#2B2622) editorial serif typeface (Newsreader-like), clean 1–2 lines: "<CONCISE TITLE>".
- Subtitle: concise muted warm-gray sans-serif takeaway line: "<SHORT TAKEAWAY>".

Visual centerpiece (lower-center / right):
<Describe the exact concrete technical mechanism: 3–5 labeled elevated crisp warm-ivory cards (#FFFDF9) with warm linen hairline borders and subtle soft drop shadows, recessed warm-linen code/struct wells (#EAE6DD) with crisp dark monospace text (no oversized black blocks), ONE Botanical Sage focal card (soft sage wash #F1F7F4, sage border #4B7A62, compact sage badge), restrained archival Morandi status pills (dusty sky blue / sage green / muted terracotta-rose), connected by thin warm-taupe and botanical-sage hairline orthogonal arrows starting from small dot origins (●───▶) with open chevron tips.>

Quality constraints: crisp vector-like print clarity, exact spelling on every label, generous editorial whitespace, legible even scaled down to a 256x144 thumbnail, flat clean archival print lighting, no heavy black slabs, no 3D gloss, no decorative gradients, no browser window frame.
```

### Cover Metadata (`alt`)
- Write a clear English description of the concrete mechanism depicted (e.g., `"Editorial Paper diagram illustrating an event gateway routing payloads through a policy evaluator into cache, async queue, or reject outcomes"`), unless the article is explicitly Chinese and the user requests Chinese metadata.
