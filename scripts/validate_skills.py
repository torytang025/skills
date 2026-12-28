#!/usr/bin/env python3
"""Validate all Agent Skills in this repository.

Checks:
1. Every directory under skills/ contains a valid SKILL.md with YAML frontmatter.
2. Frontmatter `name` is kebab-case and matches the skill directory name.
3. Frontmatter `description` is non-empty and within a reasonable token budget.
4. SKILL.md stays within 500 lines (progressive disclosure rule).
5. .claude-plugin/marketplace.json (if present) is valid JSON and references existing skills.
6. Secret / credential leak scan (plus optional --deny-pattern / SKILLS_DENY_PATTERNS).
7. Smoke tests for skills providing render_reels.py + examples/*.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
MARKETPLACE_PATH = ROOT / ".claude-plugin" / "marketplace.json"

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_SKILL_LINES = 500
MAX_DESC_CHARS = 1500

SECRET_PATTERNS = [
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("OpenAI-style Secret Key", re.compile(r"\bsk-[A-Za-z0-9]{24,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]

TEXT_EXTS = {
    ".md", ".txt", ".json", ".yml", ".yaml", ".py", ".sh", ".js", ".mjs", ".ts", ".html", ".css"
}


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing opening '---' YAML frontmatter delimiter"

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, "missing closing '---' YAML frontmatter delimiter"

    fm_lines = lines[1:end_idx]
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            i += 1
            continue
        key, raw_val = m.group(1), m.group(2).strip()
        if raw_val in (">", ">-", "|", "|-"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith(" ") or fm_lines[i].startswith("\t") or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            joiner = "\n" if raw_val.startswith("|") else " "
            data[key] = joiner.join(part for part in block if part).strip()
            continue
        if (raw_val.startswith('"') and raw_val.endswith('"')) or (
            raw_val.startswith("'") and raw_val.endswith("'")
        ):
            raw_val = raw_val[1:-1]
        data[key] = raw_val
        i += 1
    return data, None


def validate_skills(errors: list[str], warnings: list[str]) -> list[str]:
    if not SKILLS_DIR.is_dir():
        errors.append("Missing required 'skills/' directory at repo root.")
        return []

    skill_dirs = sorted(
        p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")
    )
    if not skill_dirs:
        errors.append("No skill directories found under 'skills/'.")
        return []

    discovered: list[str] = []
    for sdir in skill_dirs:
        slug = sdir.name
        discovered.append(slug)
        if not KEBAB_RE.match(slug):
            errors.append(f"[{slug}] directory name must be kebab-case (got '{slug}').")

        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"[{slug}] missing required SKILL.md.")
            continue

        content = skill_md.read_text(encoding="utf-8")
        line_count = len(content.splitlines())
        if line_count > MAX_SKILL_LINES:
            errors.append(
                f"[{slug}] SKILL.md has {line_count} lines (max {MAX_SKILL_LINES}; move details to references/)."
            )

        fm, err = parse_frontmatter(content)
        if err or fm is None:
            errors.append(f"[{slug}] invalid SKILL.md frontmatter: {err}")
            continue

        name = fm.get("name", "").strip()
        desc = fm.get("description", "").strip()
        if not name:
            errors.append(f"[{slug}] frontmatter missing required 'name'.")
        elif name != slug:
            errors.append(f"[{slug}] frontmatter name '{name}' does not match directory '{slug}'.")

        if not desc:
            errors.append(f"[{slug}] frontmatter missing required 'description'.")
        elif len(desc) > MAX_DESC_CHARS:
            warnings.append(
                f"[{slug}] description is {len(desc)} chars (recommended <= {MAX_DESC_CHARS})."
            )

        # Smoke test: render_reels.py + examples/*.json
        renderer = sdir / "scripts" / "render_reels.py"
        examples_dir = sdir / "examples"
        if renderer.is_file() and examples_dir.is_dir():
            samples = sorted(examples_dir.glob("*.json"))
            with tempfile.TemporaryDirectory() as tmpdir:
                for sample in samples:
                    out_html = Path(tmpdir) / f"{sample.stem}.html"
                    proc = subprocess.run(
                        [sys.executable, str(renderer), "--input", str(sample), "--output", str(out_html)],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    if proc.returncode != 0:
                        errors.append(
                            f"[{slug}] smoke test failed for {sample.name}: {(proc.stderr or proc.stdout).strip()}"
                        )
                    elif not out_html.is_file() or out_html.stat().st_size < 1000:
                        errors.append(f"[{slug}] smoke test produced empty HTML for {sample.name}.")

    return discovered


def validate_marketplace(discovered: list[str], errors: list[str], warnings: list[str]) -> None:
    if not MARKETPLACE_PATH.is_file():
        return
    try:
        data = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f".claude-plugin/marketplace.json is invalid JSON: {exc}")
        return

    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        errors.append(".claude-plugin/marketplace.json must define a non-empty 'plugins' array.")
        return

    registered: set[str] = set()
    for plugin in plugins:
        for rel in plugin.get("skills", []):
            target = (ROOT / rel).resolve()
            if not (target / "SKILL.md").is_file():
                errors.append(f"marketplace.json references missing skill path: '{rel}'")
            else:
                registered.add(target.name)

    for slug in discovered:
        if slug not in registered:
            warnings.append(
                f"Skill '{slug}' exists under skills/ but is not listed in .claude-plugin/marketplace.json."
            )


def scan_leaks(extra_patterns: list[str], errors: list[str]) -> None:
    compiled = list(SECRET_PATTERNS)
    for pat in extra_patterns:
        if pat.strip():
            compiled.append((f"Denied pattern ({pat})", re.compile(pat, re.IGNORECASE)))

    self_path = Path(__file__).resolve()
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if ".git" in path.parts or "node_modules" in path.parts or "__pycache__" in path.parts:
            continue
        if path.resolve() == self_path:
            continue
        if path.suffix.lower() not in TEXT_EXTS:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT)
        for label, regex in compiled:
            m = regex.search(text)
            if m:
                errors.append(f"[security] {rel}: matched {label}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate skills repository.")
    parser.add_argument(
        "--deny-pattern",
        action="append",
        default=[],
        help="Additional regex pattern that must not appear in repo files (repeatable).",
    )
    args = parser.parse_args()

    env_patterns = [p for p in os.environ.get("SKILLS_DENY_PATTERNS", "").split(",") if p.strip()]
    extra_patterns = args.deny_pattern + env_patterns

    errors: list[str] = []
    warnings: list[str] = []

    discovered = validate_skills(errors, warnings)
    validate_marketplace(discovered, errors, warnings)
    scan_leaks(extra_patterns, errors)

    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"OK: validated {len(discovered)} skill(s): {', '.join(discovered)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
