#!/usr/bin/env python3
"""Render or locally serve a Pixel PR Reels review page from a Review Script JSON."""

from __future__ import annotations

import argparse
import http.server
import json
import subprocess
import sys
import webbrowser
from pathlib import Path

PRIMARY_TEMPLATES = {
    "screen",
    "flow",
    "compare",
    "data-diff",
    "custom",
}
LEGACY_TEMPLATES = {
    "page-crash",
    "rogue-field",
    "poof-vanish",
    "dead-click",
    "zombie-lock",
    "value-hijack",
    "multi-kiosk",
    "double-tap",
    "race-collision",
}
VALID_TEMPLATES = PRIMARY_TEMPLATES | LEGACY_TEMPLATES
VALID_KINDS = {"feature", "change", "bug"}
VALID_SEVERITIES = {"critical", "warning", "info"}
PLACEHOLDER = "/*__REELS_PAYLOAD__*/null/*__END_PAYLOAD__*/"


def validate_payload(data: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Top-level JSON must be an object."]
    if not isinstance(data.get("lang"), str) or not data["lang"].strip():
        errors.append("Missing required string field: 'lang' (e.g. 'zh-CN' or 'en').")
    meta = data.get("meta")
    if not isinstance(meta, dict) or not meta.get("title"):
        errors.append("Missing required object field: 'meta.title'.")
    reels = data.get("reels")
    if not isinstance(reels, list):
        errors.append("Missing required array field: 'reels'.")
        return errors

    seen_ids: set[str] = set()
    for i, r in enumerate(reels):
        prefix = f"reels[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{prefix}: must be an object.")
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not rid.strip():
            errors.append(f"{prefix}: missing string 'id'.")
        elif rid in seen_ids:
            errors.append(f"{prefix}: duplicate id '{rid}'.")
        else:
            seen_ids.add(rid)

        kind = r.get("kind", "bug")
        if kind not in VALID_KINDS:
            errors.append(f"{prefix}: invalid kind '{kind}'. Expected one of {sorted(VALID_KINDS)}.")

        tpl = r.get("template")
        if tpl not in VALID_TEMPLATES:
            errors.append(f"{prefix}: invalid template '{tpl}'. Expected one of {sorted(VALID_TEMPLATES)}.")

        sev = r.get("severity")
        if kind == "bug":
            if sev not in VALID_SEVERITIES:
                errors.append(f"{prefix}: invalid severity '{sev}'. Expected one of {sorted(VALID_SEVERITIES)}.")
        elif sev is not None and sev not in VALID_SEVERITIES:
            errors.append(f"{prefix}: invalid severity '{sev}'. Expected one of {sorted(VALID_SEVERITIES)}.")

        for req in ("title", "desc"):
            if not isinstance(r.get(req), str) or not r[req].strip():
                errors.append(f"{prefix}: missing required string '{req}'.")

        if kind == "bug":
            for req in ("fixHeadline", "fixBody"):
                if not isinstance(r.get(req), str) or not r[req].strip():
                    errors.append(f"{prefix}: missing required string '{req}'.")
        else:
            headline = r.get("detailHeadline") or r.get("fixHeadline")
            body = r.get("detailBody") or r.get("fixBody")
            if not isinstance(headline, str) or not headline.strip():
                errors.append(f"{prefix}: feature/change reel requires 'detailHeadline' (or 'fixHeadline').")
            if not isinstance(body, str) or not body.strip():
                errors.append(f"{prefix}: feature/change reel requires 'detailBody' (or 'fixBody').")

        for opt_str in ("relatedTo", "authorIntent"):
            if opt_str in r and r[opt_str] is not None and not isinstance(r[opt_str], str):
                errors.append(f"{prefix}: '{opt_str}' must be a string when provided.")

        if "scene" in r and not isinstance(r["scene"], dict):
            errors.append(f"{prefix}: 'scene' must be an object.")
        elif tpl == "custom":
            acts = (r.get("scene") or {}).get("acts")
            has_acts = isinstance(acts, dict) and any(acts.get(k) for k in ("bug", "fix", "before", "after"))
            if not has_acts:
                errors.append(f"{prefix}: 'custom' template requires 'scene.acts' with 'bug'/'fix' or 'before'/'after'.")
            else:
                raw_acts = json.dumps(acts, ensure_ascii=False).lower()
                if "<script" in raw_acts or "javascript:" in raw_acts:
                    errors.append(f"{prefix}: 'custom' scene HTML must not contain <script> or javascript: URLs.")

    overview = data.get("overview")
    if overview is not None:
        if not isinstance(overview, dict):
            errors.append("'overview' must be an object when provided.")
        elif overview.get("summary") is not None and not isinstance(overview["summary"], str):
            errors.append("'overview.summary' must be a string.")

    mr_ctx = data.get("mrContext")
    if mr_ctx is not None:
        if not isinstance(mr_ctx, dict):
            errors.append("'mrContext' must be an object when provided.")
        elif mr_ctx.get("url") and not isinstance(mr_ctx["url"], str):
            errors.append("'mrContext.url' must be a string.")

    return errors


def safe_json_for_script(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, indent=2)
    return raw.replace("</", "<\\/").replace("<!--", "<\\!--")


def post_single_comment(mr_ctx: dict, item: dict) -> dict:
    """Invoke the platform CLI using argv arrays (never shell=True)."""
    plat = str(mr_ctx.get("platform") or "github").lower()
    repo = str(mr_ctx.get("repo") or "")
    num = str(mr_ctx.get("number") or "")
    head_sha = str(mr_ctx.get("headCommit") or "")
    loc = item.get("location") or {}
    path = str(loc.get("path") or "")
    start_line = loc.get("startLine")
    end_line = loc.get("endLine")
    body = str(
        item.get("commentBody")
        or f"{item.get('title', '')}\n\n{item.get('detailHeadline') or item.get('fixHeadline', '')}: {item.get('detailBody') or item.get('fixBody', '')}"
    )

    if plat == "github":
        if path and start_line and head_sha:
            cmd = [
                "gh", "api", f"repos/{repo}/pulls/{num}/comments",
                "-f", f"body={body}",
                "-f", f"commit_id={head_sha}",
                "-f", f"path={path}",
                "-F", f"line={end_line or start_line}",
                "-f", "side=RIGHT",
            ]
        else:
            cmd = ["gh", "pr", "comment", num, "-R", repo, "--body", body]
    elif plat == "gitlab":
        loc_header = f"**{path}{f':{start_line}' if start_line else ''}**\n\n" if path else ""
        cmd = ["glab", "mr", "note", num, "-R", repo, "-m", loc_header + body]
    else:
        return {"title": item.get("title", ""), "ok": False, "detail": f"Unsupported direct CLI platform: {plat}"}

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            snippet = (proc.stdout or "Posted").strip().splitlines()[-1][:140]
            return {"title": item.get("title", ""), "ok": True, "detail": snippet}
        err = (proc.stderr or proc.stdout or f"Exit {proc.returncode}").strip()[:200]
        return {"title": item.get("title", ""), "ok": False, "detail": err}
    except FileNotFoundError:
        return {"title": item.get("title", ""), "ok": False, "detail": f"CLI binary '{cmd[0]}' not found in PATH"}
    except Exception as exc:
        return {"title": item.get("title", ""), "ok": False, "detail": str(exc)}


def serve_local(rendered_html: str, port: int, open_browser: bool) -> int:
    html_bytes = rendered_html.replace(
        "<script>",
        "<script>window.__REELS_LOCAL_SERVER__ = true;\n",
        1,
    ).encode("utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            pass

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
            else:
                self.send_error(404)

        def do_POST(self) -> None:
            if self.path != "/api/post-comments":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                req = json.loads(raw.decode("utf-8"))
                mr_ctx = req.get("mrContext") or {}
                items = req.get("items") or []
                results = [post_single_comment(mr_ctx, it) for it in items]
                resp = {"ok": all(r["ok"] for r in results), "results": results}
            except Exception as exc:
                resp = {"ok": False, "results": [{"title": "request", "ok": False, "detail": str(exc)}]}
            out = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    server = http.server.HTTPServer(("127.0.0.1", port), Handler)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"Pixel PR Reels local server running at {url} (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Render or serve Pixel PR Reels HTML from JSON script.")
    parser.add_argument("-i", "--input", required=True, help="Path to MR Review Script JSON file (or '-' for stdin)")
    parser.add_argument("-o", "--output", help="Output standalone HTML path (required unless --serve is set)")
    parser.add_argument("--serve", action="store_true", help="Launch a localhost server enabling direct 1-click MR comment posting")
    parser.add_argument("--port", type=int, default=0, help="Port for --serve (default: auto-pick free port)")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open browser in --serve mode")
    parser.add_argument(
        "--template",
        default=str(Path(__file__).resolve().parent.parent / "assets" / "player-template.html"),
        help="Optional custom player HTML template path",
    )
    args = parser.parse_args()

    if not args.serve and not args.output:
        parser.error("Either --output or --serve must be specified.")

    try:
        raw_text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except Exception as exc:
        print(f"Error reading JSON input: {exc}", file=sys.stderr)
        return 1

    errors = validate_payload(payload)
    if errors:
        print("Schema validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 2

    tpl_path = Path(args.template)
    if not tpl_path.exists():
        print(f"Template not found: {tpl_path}", file=sys.stderr)
        return 1

    tpl_html = tpl_path.read_text(encoding="utf-8")
    if PLACEHOLDER not in tpl_html:
        print(f"Placeholder {PLACEHOLDER!r} not found in template {tpl_path}", file=sys.stderr)
        return 1

    rendered = tpl_html.replace(PLACEHOLDER, safe_json_for_script(payload), 1)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"Rendered {len(payload['reels'])} reel(s) [{payload['lang']}] -> {out_path}")

    if args.serve:
        return serve_local(rendered, args.port, open_browser=not args.no_open)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
