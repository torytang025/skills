# Folio Editorial Paper Video Tokens & Visual QA Checklist

This skill adapts the `folio-design` **Editorial Paper (Botanical Sage & Warm Linen)** visual language to motion graphics without introducing heavy JS video bundlers.

## Core Design Principles (Inherited from `folio-design`)

1. **Warm Archival Paper Canvas**: Light mode `#F9F7F2` (`hsl(42 22% 97%)`) with subtle `16×16` architectural dot grid (`--diag-dot`); Dark mode `hsl(30 6% 10%)` with matching dark `--diag-*` tokens (`meta.theme: "dark"`).
2. **Zero Heavy Black Slabs**: Keep ~85% of step cards calm warm ivory/linen (`--diag-node-bg` / `--diag-sub-bg`). Highlight **only the currently active step** with Botanical Sage (`--diag-focus-bg` + `2px solid --diag-focus-stroke`).
3. **Recessed Warm-Linen Log Well**: Place execution logs, API paths, tap coordinates, and JSON assertions inside `--diag-code-bg` with `--diag-code-stroke` and monospace typography—recessed polarity in both Light and Dark themes.
4. **Restrained Typography & CJK/Latin Baseline Alignment**:
   - Eyebrow / timestamps / logs / pills: Monospace (`JetBrains Mono` / `SFMono-Regular` / `Menlo`).
   - Pure-Latin headings: Editorial Serif (`Newsreader` / `Georgia` / `Times New Roman`).
   - CJK or mixed CJK+Latin headings: `PingFang SC` / `Hiragino Sans GB` / `Noto Sans CJK SC` with proportional punctuation (`font-feature-settings: "palt" 1`)—avoids macOS `Songti SC`'s raised-Latin baseline mismatch (`Mobile 钱包` aligns cleanly).
   - Body copy & step rail: Clean Sans (`PingFang SC` / `Hiragino Sans GB` / `Inter`).
   - Keep frames scannable in 1–2 seconds while watching the video: inactive steps stay 1 quiet line; never stuff filler cards to fill empty paper space.
5. **Anti-Aliased Rounded Cutouts**: The compositor renders a full-canvas rounded mask via Chrome and applies FFmpeg `alphamerge`, yielding crisp rounded device/window corners without chromakey fringe or Chrome min-window-width bugs.

## Host Environment & Font Guidance

- **macOS (Recommended for Chinese/CJK demos)**: Native `Songti SC` + `PingFang SC` + `Menlo` + Homebrew FFmpeg (`>= 5.0` with `xfade`/`tpad`) + `/Applications/Google Chrome.app` produce publication-grade CJK rendering even when the Mac screen is locked.
- **Linux (Headless Server / CI)**: Works out of the box with `/usr/bin/chromium` + modern `ffmpeg` (`>= 4.4`, required for `xfade` and `tpad`). For Chinese text on Linux, ensure a CJK font package (e.g., `fonts-noto-cjk`) is installed; otherwise inspect QA frames for missing-glyph boxes (`□`) and render on a host with CJK fonts.

## Optional ScreenKite Synergy (macOS Only)

When a high-profile launch video needs smooth camera zoom or cursor highlighting on a mobile/desktop clip:
1. Export a clean zoomed clip from ScreenKite (or another macOS screen recorder) **without** ScreenKite's text overlays.
2. Pass that exported clip as `source.video` into `compose_folio_video.py` to wrap it in the Folio 16:9 Editorial spread, intro/outro cards, and synced log explanation panel.

## Mandatory Visual QA Gate

Before delivering any `.mp4`, inspect the extracted `--qa-dir` PNGs (`qa_00_intro.png`, every `qa_0X_segX.png`, and `qa_99_outro.png`):

1. **Typography & Glyphs**: Zero tofu/missing-glyph boxes (`□`), zero clipped headings, zero overlapping pills or timestamps.
2. **Timeline Sync**: At every segment midpoint (`qa_0X_segX.png`), the video frame on the left actually shows the UI state described by the highlighted Botanical Sage card on the right (watch out for slow WebView loaders—shift `t0/t1` when needed).
3. **Framing & Corners**: Video fills the rounded bezel cleanly with zero black pillarboxes, stretching, or jagged edges.
4. **Privacy Masks**: Every sensitive field (handles, account IDs, balances, tokens, emails, phone numbers) is fully blurred during its visible window and **not** mistakenly blurring unrelated screens.
5. **Clean Ending**: No accidental trailing debug overlay, notification banner, or blank frame—use `trim_end` + `freeze_tail_sec` when the raw recording ends abruptly or pops a debug toast.
