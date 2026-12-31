# Storyboard Schema & Layout Reference

`compose_folio_video.py` uses an **optional-first** `storyboard.json` schema. Only `source.video` and `segments[].{t0, t1, title}` are required—every other visual slot collapses cleanly into calm archival paper whitespace when omitted.

## Minimal Valid Example

```json
{
  "meta": {
    "title": "移动端钱包入口体验"
  },
  "source": {
    "video": "/path/to/raw.mp4",
    "trim_start": 7.5,
    "trim_end": 40.0,
    "freeze_tail_sec": 2.0,
    "blurs": ["370,400,280,115@31.3-34.5"]
  },
  "segments": [
    { "t0": 0.0, "t1": 15.5, "title": "进入个人主页" },
    { "t0": 15.5, "t1": 20.8, "title": "展开右上角菜单" },
    { "t0": 20.8, "t1": 31.5, "title": "抽屉首项直达钱包" },
    { "t0": 31.5, "t1": 34.5, "title": "钱包主页与账单总览", "desc": "余额与近期明细同屏展示，减少二次跳转。" }
  ]
}
```

## Optional Slots (All Collapse Cleanly When Omitted)

### `meta`
- `layout`: `"auto"` (default) | `"portrait-split"` | `"landscape-stage"` | `"portrait-compact"`.
- `theme`: `"light"` (default) | `"dark"`.
- `eyebrow`, `title`, `subtitle`: Header text. Omit any unused line.
- `device_label`, `device_footnote`, `footer_right`: Quiet monospace captions. Omit for cleanest framing.
- `show_timestamps`: boolean (default `false`). Enable for QA / debug walkthroughs.
- `show_privacy_badge`: boolean (default `false`). Enable only when you explicitly want a `MASKED` badge on screen.
- `show_step_counter`: boolean (default `false`). Enable only if you want `02 / 04` top-right in addition to the numbered rail.
- `intro`: **Optional** (`{ "enabled": true, "duration": 1.8, "title": "...", "subtitle": "...", "badge": {...}, "chapters": [...] }`). Omit completely to open straight on the video. `chapters` is strictly opt-in.
- `outro`: **Optional** single-column closing card (`{ "enabled": true, "duration": 2.0, "headline": "...", "subtitle": "...", "summary_items": [...], "log_lines": [...] }`). Omit completely to end cleanly on the video. Never duplicate the same points across `summary_items` and `log_lines`.

### `segments[]`
- `t0`, `t1` *(required)*: Start/end seconds on the **trimmed timeline** (`0.0` = `source.trim_start`, extending through `freeze_tail_sec`).
- `title` *(required)*: Short chapter signpost (1 line). Inactive chapters show **only** this line.
- `desc` *(optional)*: Shown **only** while this chapter is active. Omit whenever the video already speaks for itself.
- `pill` *(optional)*: `{ "label": "...", "tone": "sage|blue|purple|amber|red" }`. Shown only while active.
- `log_lines` *(optional)*: Renders the recessed warm-linen log/code well (`[{ "key": "...", "value": "..." }]` or `["plain line"]`) for QA/API/CLI evidence.
- `callout` *(optional)*: Single crisp editorial callout (`"text"` or `{ "label": "...", "text": "..." }`) when highlighting one concrete fact or metric without a log box.

## Layout Matrix (`meta.layout`)

| Preset | Canvas | Best For | Spatial Composition |
| :--- | :--- | :--- | :--- |
| `auto` (default) | `1920×1080` | Any recording | Picks `portrait-split` when `src_h > src_w`, else `landscape-stage`. |
| `portrait-split` | `1920×1080` | Mobile portrait recordings | Left rounded device bezel (`max 446×888`) + vertical hairline + right calm chapter rail + optional bottom detail. |
| `landscape-stage` | `1920×1080` | Web, IDE, terminal, desktop | Left main viewport (`max 1220×780` without bottom detail; `1176×636` with bottom detail) + right chapter rail + optional bottom detail. |
| `portrait-compact` | `1080×1920` | Vertical mobile chat sharing | Centered portrait device above + single active Editorial card below. |

## Timing, Freeze Tail, and Privacy Blurs

- **`source.freeze_tail_sec`**: Clones the final trimmed frame for `N` seconds (`tpad=stop_mode=clone`) so you can trim out a trailing debug toast or abrupt ending and still give viewers clean reading time.
- **`source.blurs`**:
  - `"x,y,w,h"` — full clip (coordinates in **source video pixels** before scaling).
  - `"x,y,w,h@t0-t1"` — active only between `t0` and `t1` on the trimmed timeline (including `freeze_tail_sec`).
  - Narrow boxes (e.g., `60px` tall text rows) automatically clamp luma/chroma `boxblur` radii to prevent FFmpeg `Invalid chroma_radius` failures.
