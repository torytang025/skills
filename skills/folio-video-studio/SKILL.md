---
name: folio-video-studio
description: >-
  Compose Folio Design / Editorial Paper (杂志编辑风) explainer, feature-demo, promo, or
  walkthrough videos from mobile, Web, IDE, or terminal MP4 recordings + storyboard JSON via
  headless Chromium + FFmpeg (16:9 portrait-split, 16:9 landscape-stage, 9:16 compact; Botanical
  Sage step rail, freeze-tail, privacy blurs). Use for "杂志风视频", "Folio 剪辑", "宣传视频包装",
  "功能介绍视频", "功能演示视频", "带步骤说明的演示视频". Not for raw device capture or static covers/SVGs (use folio-design).
metadata:
  version: "1.1.1"
---

# Folio Video Studio

Turn any raw screen recording (`mobile`, `Web`, `IDE`, or `terminal`) into a calm, scannable **Folio Editorial Paper (杂志编辑风)** video without forcing a rigid script or copywriting template.

- **Pure visual container, never a copywriting straitjacket**:
  - Do **not** prescribe tone, voice, language, or marketing formulas—match whatever style the user or calling model wants.
  - Every copy slot (`intro`, `outro`, `eyebrow`, `subtitle`, `desc`, `pill`, `log_lines`, `callout`) is **optional** and collapses cleanly into warm archival paper whitespace when omitted.
  - **Audience information discipline**: let the video show *what happened*; use text only for brief orientation (short chapter signpost) or *invisible context* (why it matters, what rule/API fired, what changed), and use plain spoken engineering wording—never coined shorthand or forced 4-character slogans. Never narrate obvious clicks or pad empty slots with filler.
- **Separation of concerns**: raw device/screen capture stays with your platform recorder; static covers and SVGs stay in `folio-design`.
- **Zero third-party Python deps**: requires `python3` (3.9+), local headless Chrome/Chromium, and `ffmpeg`/`ffprobe` (`>= 4.4`, with `xfade` and `tpad`).

## 4-Step Workflow

### Step 1: Inspect Source Video & Pick Layout

Probe resolution and duration (`ffprobe`):

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate,duration:format=duration \
  -of json /path/to/raw.mp4
```

Choose `meta.layout` (default `auto`):
- **`portrait-split`** (`1920×1080`, auto when `height > width`): Left rounded device frame + right calm chapter rail (inactive steps stay 1 quiet line; only the active step expands) + optional bottom detail.
- **`landscape-stage`** (`1920×1080`, auto when `width >= height`): Main `16:9` Web/IDE/terminal viewport + right chapter rail + optional bottom detail (viewport grows larger automatically when bottom detail is omitted).
- **`portrait-compact`** (`1080×1920`): Vertical `9:16` format with device above and single active Editorial card below.

### Step 2: Author or Bootstrap `storyboard.json`

Read [references/storyboard-schema.md](references/storyboard-schema.md) for all optional slots, privacy blurs, and freeze-tail controls. Start from:
- [examples/feature-showcase.storyboard.json](examples/feature-showcase.storyboard.json) — Minimal product/feature demo (clean whitespace, zero log bar, single-column intro/outro).
- [examples/portrait-mobile.storyboard.json](examples/portrait-mobile.storyboard.json) — QA / test walkthrough (with recessed `log_lines` well and timestamps).
- [examples/landscape-web.storyboard.json](examples/landscape-web.storyboard.json) — Landscape Web / IDE / CLI stage.

If the recording came from **Midscene**, optionally bootstrap a draft from dump JSON or YAML:

```bash
python3 scripts/midscene_to_storyboard.py \
  --dump-json /tmp/demo/midscene_run/dump/latest.json \
  --video /tmp/demo/raw.mp4 \
  --trim-start 7.5 --trim-end 40.0 \
  --output /tmp/demo/storyboard.json
```

Before rendering:
1. Keep **3–5 contiguous segments** covering `0.0` through `(trim_end - trim_start) + freeze_tail_sec`.
2. Omit any optional field (`intro`, `outro`, `subtitle`, `desc`, `log_lines`, `callout`) that adds no real information.
3. Add `source.blurs` (`"x,y,w,h@t0-t1"` in source pixels on the trimmed timeline) for sensitive fields, and use `source.freeze_tail_sec` to hold a clean final frame when trimming out trailing debug toasts.

### Step 3: Compose Video & Extract QA Frames

```bash
python3 scripts/compose_folio_video.py \
  --storyboard /tmp/demo/storyboard.json \
  --output /tmp/demo/final-folio.mp4 \
  --qa-dir /tmp/demo/qa
```

Use `--render-only --mock-size 1080x2424 --keep-frames /tmp/demo/frames` to preview layout PNGs quickly without running FFmpeg, or `--chrome <path>` to specify Chrome/Chromium explicitly.

### Step 4: Mandatory Visual QA & Delivery

Inspect every PNG in `--qa-dir` against [references/visual-tokens-and-qa.md](references/visual-tokens-and-qa.md):
- **Typography & CJK/Latin alignment**: Zero tofu (`□`), crisp vertical alignment on mixed CJK + English titles, zero clipped text.
- **Scannability & zero clutter**: Viewers can read any frame in ~1–2 seconds while watching the video; no redundant text blocks.
- **Sync & privacy**: Every segment midpoint matches the highlighted chapter; all sensitive regions are masked inside their exact windows; ending is clean.

Deliver the final `.mp4` path (resolution, duration, file size) and QA keyframe paths.

## Bundled Resources

- `scripts/compose_folio_video.py` — Zero-dep Editorial Paper video compositor (`portrait-split`, `landscape-stage`, `portrait-compact`, optional single-column intro/outro, optional `log_lines`/`callout`, `freeze_tail_sec`, time-windowed `boxblur`, multi-point QA extractor).
- `scripts/midscene_to_storyboard.py` — Converts Midscene dump JSON or YAML flows into draft `storyboard.json`.
- [references/storyboard-schema.md](references/storyboard-schema.md) — Optional-first schema, layout matrix, freeze-tail and privacy blur rules.
- [references/visual-tokens-and-qa.md](references/visual-tokens-and-qa.md) — Folio Editorial Paper tokens (Light/Dark), CJK/Latin alignment notes, optional ScreenKite synergy, and QA checklist.
- [examples/feature-showcase.storyboard.json](examples/feature-showcase.storyboard.json) — Minimal clean demo example (whitespace-first).
- [examples/portrait-mobile.storyboard.json](examples/portrait-mobile.storyboard.json) — QA / test walkthrough example (with recessed log well).
- [examples/landscape-web.storyboard.json](examples/landscape-web.storyboard.json) — Landscape Web / IDE / CLI example.
