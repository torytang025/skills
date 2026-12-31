![torytang025/skills — Curated Agent Skills for Engineering Craft](assets/readme-banner.png)

# skills

A curated collection of reusable [Agent Skills](https://agentskills.io/) for daily engineering workflows — compatible with Antigravity, Claude Code, Codex, Cursor, OpenCode, and other agents supporting the `SKILL.md` open standard.

## Install

### Option 1: Install via `skills` CLI (Recommended)

Works across 70+ coding agents via [vercel-labs/skills](https://github.com/vercel-labs/skills):

```bash
# Interactive install (choose skills and target agents)
npx skills add torytang025/skills

# Install a specific skill globally
npx skills add torytang025/skills --skill pixel-pr-reels -g
```

### Option 2: Claude Code Plugin Marketplace

```text
/plugin marketplace add torytang025/skills
```

### Option 3: Local Symlink (For Development)

```bash
git clone https://github.com/torytang025/skills.git ~/code/skills
~/code/skills/scripts/link-local.sh
```

## Available Skills

| Skill | Description | Path |
| :--- | :--- | :--- |
| **`pixel-pr-reels`** | Turn any GitHub PR, GitLab MR, or local `git diff` into a Pixel Barista-styled, Reels-like vertical short-video review feed covering both new features / behavior changes and user-impacting bugs, with side-by-side Before/After playback, triage receipt, and direct PR/MR comment handoff. | [skills/pixel-pr-reels/SKILL.md](skills/pixel-pr-reels/SKILL.md) |
| **`folio-design`** | Editorial Paper visual design and engineering system (`v1.2.0`) for deterministic 16:9 / GitHub OG / README Banner covers (`render_cover_16x9.py` + 3 wordless print plates) and Light/Dark theme-adaptive inline SVG diagrams (`--diag-*` CSS tokens, 6 golden masters, deterministic SVG linter, and dual-theme visual QA previewer). | [skills/folio-design/SKILL.md](skills/folio-design/SKILL.md) |
| **`folio-video-studio`** | Compose Editorial Paper (`16:9` portrait-split, `16:9` landscape-stage, `9:16` compact) explainer, feature-demo, promo, or walkthrough videos from raw MP4 screen recordings + storyboard JSON via headless Chromium + FFmpeg, with Botanical Sage step rail, freeze-tail holds, and time-windowed privacy blurs. | [skills/folio-video-studio/SKILL.md](skills/folio-video-studio/SKILL.md) |

## Repository Structure

```text
skills/
├── .claude-plugin/
│   └── marketplace.json      # Claude Code plugin marketplace manifest
├── .github/workflows/
│   └── validate.yml          # CI validation for all skills
├── skills/
│   └── <skill-name>/         # Self-contained skill package (kebab-case)
│       ├── SKILL.md          # Required: frontmatter + concise instructions (<= 500 lines)
│       ├── scripts/          # Optional: executable scripts
│       ├── references/       # Optional: detailed docs loaded on demand
│       ├── assets/           # Optional: static templates/resources
│       └── examples/         # Optional: sample inputs (used in CI smoke tests)
├── template/
│   └── SKILL.md.tmpl         # Starter template for new skills (.tmpl avoids CLI auto-discovery)
├── scripts/
│   ├── validate_skills.py    # Structure, frontmatter, security, and smoke-test validator
│   └── link-local.sh         # Symlink all skills into ~/.agents/skills/
└── AGENTS.md                 # Guidelines for AI agents contributing to this repo
```

## Contributing / Adding a New Skill

See [AGENTS.md](AGENTS.md) for authoring rules and run validation before opening a PR:

```bash
python3 scripts/validate_skills.py
```

## License

[MIT](LICENSE)
