#!/usr/bin/env python3
"""Convert Midscene execution dump JSON or YAML flow into a draft storyboard.json.

Zero third-party Python dependencies (Python 3.9+ stdlib only).
Supports:
  1. Midscene dump JSON (midscene_run/dump/*.json or grouped execution JSON) with real timestamps.
  2. Midscene YAML flow files (parses tasks/flow actions such as aiTap, aiInput, aiAssert, sleep).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ACTION_TONES = {
    "assert": ("ASSERT PASS", "sage"),
    "tap": ("UI ACTION", "blue"),
    "click": ("UI ACTION", "blue"),
    "input": ("INPUT", "purple"),
    "scroll": ("SCROLL", "amber"),
    "wait": ("WAIT", "amber"),
    "launch": ("LAUNCH", "blue"),
}


def probe_duration(video_path: Optional[Path]) -> Optional[float]:
    if not video_path or not video_path.exists():
        return None
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            text=True,
        ).strip()
        return float(out)
    except Exception:
        return None


def tone_for_action(kind: str, text: str) -> Tuple[str, str]:
    blob = f"{kind} {text}".lower()
    for key, pair in ACTION_TONES.items():
        if key in blob:
            return pair
    return ("STEP", "blue")


def parse_midscene_json(path: Path) -> List[Dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_tasks: List[Dict[str, Any]] = []

    if isinstance(data, dict):
        if isinstance(data.get("tasks"), list):
            raw_tasks = data["tasks"]
        elif isinstance(data.get("executions"), list):
            for ex in data["executions"]:
                if isinstance(ex, dict) and isinstance(ex.get("tasks"), list):
                    raw_tasks.extend(ex["tasks"])
        elif isinstance(data.get("dump"), dict) and isinstance(data["dump"].get("executions"), list):
            for ex in data["dump"]["executions"]:
                if isinstance(ex, dict) and isinstance(ex.get("tasks"), list):
                    raw_tasks.extend(ex["tasks"])
    elif isinstance(data, list):
        raw_tasks = [t for t in data if isinstance(t, dict)]

    if not raw_tasks:
        return []

    events: List[Dict[str, Any]] = []
    base_ts: Optional[float] = None

    for task in raw_tasks:
        timing = task.get("timing") or {}
        start_ms = timing.get("start") or task.get("startTime")
        end_ms = timing.get("end") or task.get("endTime")
        if isinstance(start_ms, (int, float)):
            if base_ts is None:
                base_ts = float(start_ms)
            t0 = max(0.0, (float(start_ms) - base_ts) / 1000.0)
            t1 = max(t0 + 1.0, (float(end_ms) - base_ts) / 1000.0) if isinstance(end_ms, (int, float)) else t0 + 3.0
        else:
            t0, t1 = None, None

        sub_type = str(task.get("subType") or task.get("type") or "Action")
        param = task.get("param")
        prompt = ""
        if isinstance(param, dict):
            prompt = str(param.get("prompt") or param.get("locate", {}).get("prompt") or param.get("value") or "")
        elif isinstance(param, str):
            prompt = param
        if not prompt:
            prompt = str(task.get("thought") or task.get("name") or sub_type)

        # Extract optional tap/locate center coordinates
        coord_str = ""
        locate = task.get("locate") or (task.get("output") if isinstance(task.get("output"), dict) else {})
        center = locate.get("center") if isinstance(locate, dict) else None
        if isinstance(center, list) and len(center) == 2:
            coord_str = f"tap({int(center[0])}, {int(center[1])})"

        events.append(
            {
                "kind": sub_type,
                "prompt": prompt.strip(),
                "coord": coord_str,
                "status": str(task.get("status") or "finished"),
                "t0": t0,
                "t1": t1,
            }
        )
    return events


def parse_midscene_yaml(path: Path) -> List[Dict[str, Any]]:
    """Lightweight regex parser for Midscene YAML flow actions (zero PyYAML dependency)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    events: List[Dict[str, Any]] = []
    action_re = re.compile(
        r"^\s*-\s*(aiTap|aiAssert|aiInput|aiAction|aiScroll|aiWaitFor|aiQuery|ai|launch|sleep)\s*:\s*(.*)$"
    )
    for line in lines:
        m = action_re.match(line)
        if not m:
            continue
        kind, val = m.group(1), m.group(2).strip().strip("\"'")
        if kind == "sleep":
            continue
        events.append(
            {
                "kind": kind,
                "prompt": val or kind,
                "coord": "",
                "status": "planned",
                "t0": None,
                "t1": None,
            }
        )
    return events


def build_storyboard(
    events: List[Dict[str, Any]],
    video_path: str,
    title: str,
    eyebrow: str,
    trim_start: float,
    trim_end: Optional[float],
    max_segments: int,
) -> Dict[str, Any]:
    if not events:
        raise ValueError("No Midscene tasks/actions found in the provided input.")

    # Coalesce into at most max_segments readable chapters
    if len(events) > max_segments:
        grouped: List[Dict[str, Any]] = []
        bucket_size = (len(events) + max_segments - 1) // max_segments
        for i in range(0, len(events), bucket_size):
            chunk = events[i : i + bucket_size]
            last = chunk[-1]
            t0s = [c["t0"] for c in chunk if c["t0"] is not None]
            t1s = [c["t1"] for c in chunk if c["t1"] is not None]
            grouped.append(
                {
                    "kind": last["kind"],
                    "prompt": last["prompt"],
                    "coord": next((c["coord"] for c in reversed(chunk) if c["coord"]), ""),
                    "status": last["status"],
                    "t0": min(t0s) if t0s else None,
                    "t1": max(t1s) if t1s else None,
                    "actions": [f"{c['kind']}: {c['prompt']}" for c in chunk],
                }
            )
        events = grouped

    has_real_timing = all(e["t0"] is not None and e["t1"] is not None for e in events)
    total_dur = (trim_end - trim_start) if trim_end is not None else (
        max(e["t1"] for e in events) if has_real_timing else len(events) * 5.0
    )
    total_dur = max(2.0, total_dur)

    segments: List[Dict[str, Any]] = []
    for idx, ev in enumerate(events):
        if has_real_timing:
            seg_t0 = round(max(0.0, float(ev["t0"]) - trim_start), 1)
            seg_t1 = round(min(total_dur, max(seg_t0 + 1.0, float(ev["t1"]) - trim_start)), 1)
        else:
            step = total_dur / len(events)
            seg_t0 = round(idx * step, 1)
            seg_t1 = round((idx + 1) * step, 1)

        label, tone = tone_for_action(ev["kind"], ev["prompt"])
        short_title = ev["prompt"][:36] + ("..." if len(ev["prompt"]) > 36 else "")
        log_lines: List[Dict[str, str]] = [
            {"key": ev["kind"], "value": ev["prompt"]},
        ]
        if ev.get("coord"):
            log_lines.append({"key": "locate", "value": ev["coord"]})
        if ev.get("actions") and len(ev["actions"]) > 1:
            log_lines.append({"key": "grouped", "value": " -> ".join(ev["actions"][:3])})
        log_lines.append({"key": "status", "value": ev.get("status", "finished")})

        segments.append(
            {
                "t0": seg_t0,
                "t1": seg_t1,
                "title": short_title,
                "short_desc": ev["prompt"][:72],
                "desc": ev["prompt"],
                "pill": {"label": label, "tone": tone},
                "log_title": "MIDSCENE EXECUTION LOG",
                "log_lines": log_lines,
            }
        )

    # Ensure contiguous non-overlapping timeline
    segments[0]["t0"] = 0.0
    for i in range(1, len(segments)):
        segments[i]["t0"] = segments[i - 1]["t1"]
    segments[-1]["t1"] = round(total_dur, 1)

    return {
        "_draft_notes": (
            "Auto-generated from Midscene logs. Verify segment t0/t1 against keyframes "
            "and add source.blurs before final render."
            if has_real_timing
            else "Timestamps evenly estimated from YAML (no runtime dump timing). "
            "Peek video frames and calibrate trim_start/trim_end and segment t0/t1 before final render."
        ),
        "meta": {
            "layout": "auto",
            "theme": "light",
            "eyebrow": eyebrow,
            "title": title,
            "subtitle": "Automated end-to-end walkthrough generated from Midscene execution trace.",
            "device_label": "LIVE CAPTURE",
            "footer_right": "FOLIO EDITORIAL · 1920×1080 · 30FPS",
            "intro": {
                "enabled": True,
                "duration": 2.0,
                "badge": {"label": "E2E WALKTHROUGH", "tone": "sage"},
            },
            "outro": {
                "enabled": True,
                "duration": 2.2,
                "badge": {"label": "VERIFIED", "tone": "sage"},
                "headline": "End-to-End Flow Complete",
                "summary_items": [
                    f"Executed {len(segments)} automated stages from Midscene trace.",
                    "Calibrate privacy masks and timestamps before external sharing.",
                ],
                "log_lines": [
                    f"source   : {Path(video_path).name}",
                    f"stages   : {len(segments)}",
                    f"duration : {total_dur:.1f}s (trimmed)",
                ],
            },
        },
        "source": {
            "video": video_path,
            "trim_start": trim_start,
            "trim_end": round(trim_start + total_dur, 1),
            "freeze_tail_sec": 0.0,
            "blurs": [],
        },
        "segments": segments,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert Midscene dump JSON or YAML flow into draft storyboard.json.")
    parser.add_argument("--dump-json", help="Path to Midscene execution dump JSON file")
    parser.add_argument("--yaml", help="Path to Midscene YAML flow file (fallback when dump JSON unavailable)")
    parser.add_argument("--video", required=True, help="Path to raw recording MP4")
    parser.add_argument("--output", required=True, help="Output draft storyboard.json path")
    parser.add_argument("--title", default="Automated Flow Walkthrough", help="Video main title")
    parser.add_argument("--eyebrow", default="E2E DEMO · MIDSCENE TRACE", help="Top monospace eyebrow")
    parser.add_argument("--trim-start", type=float, default=0.0, help="Trim start offset in seconds")
    parser.add_argument("--trim-end", type=float, help="Trim end offset in seconds (defaults to video duration)")
    parser.add_argument("--max-segments", type=int, default=5, help="Max chapter cards to emit (default 5)")
    args = parser.parse_args()

    if not args.dump_json and not args.yaml:
        parser.error("Provide at least one of --dump-json or --yaml.")

    events: List[Dict[str, Any]] = []
    if args.dump_json:
        events = parse_midscene_json(Path(args.dump_json))
    if not events and args.yaml:
        events = parse_midscene_yaml(Path(args.yaml))

    dur = args.trim_end if args.trim_end is not None else probe_duration(Path(args.video))
    sb = build_storyboard(
        events=events,
        video_path=args.video,
        title=args.title,
        eyebrow=args.eyebrow,
        trim_start=args.trim_start,
        trim_end=dur,
        max_segments=max(1, min(args.max_segments, 6)),
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"storyboard": str(out_path), "segments": len(sb["segments"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
