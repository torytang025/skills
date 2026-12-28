---
name: pixel-pr-reels
description: >-
  Turn any Merge Request, Pull Request, or local git diff (frontend, backend, API, mobile,
  or SDK) into a Pixel Barista-styled, TikTok/Reels-like vertical short-video Review feed
  covering BOTH what the change brings (MR overview, new features, and behavior changes)
  AND real user/business-impacting bugs. Use this skill whenever the user asks to visually
  review an MR/PR/diff, understand what features or behavior changes a PR introduces, swipe
  through changes and bugs like short videos, generate a pixel-art MR review feed, or triage
  AI-generated code changes without reading raw diffs line by line. First-class support for
  GitHub PRs (`gh`), GitLab MRs (`glab`), and local `git diff` — zero repo lock-in,
  automatically matching the user's language.
---

# Pixel PR Reels

Turn any code change (Frontend, Backend/API, Mobile, SDK/CLI — from GitHub PR, GitLab MR,
or local `git diff`) into a scrollable, auto-playing **pixel-art short-video review feed**
that answers **both** questions a reviewer has:
1. **What does this PR / MR actually bring?** — An **Overview Deck** opening card (goal,
   clickable card deck of all changes/bugs, side-effect changes) + **Feature / Behavior
   Change Reels** (default simultaneous `Before ⇄ After` side-by-side or dual-flow view with
   `Looks Good` / `Flag for PR` controls).
2. **What could break for users?** — **Bug Reels** (`① Action → ② Failure → ③ Impact`
   linked back to their originating feature when relevant, optional 1-line `authorIntent`,
   live PROD HP meter, colored side-by-side Fix Diff, and *Papers, Please*-style final verdict stamp).

Architecture (designed for **100% repo coverage + low token cost**):
- **4 Universal Semantic Canvases (~85% of clips, minimal tokens)**: You output concise
  semantic JSON (actors, fields, states, steps — never pixel coordinates or keyframes).
  1. `screen` — Any Web / Mobile / App UI feature, behavior change, or bug.
  2. `flow` — Any Backend / API / Concurrency / Auth / Webhook / SDK flow (new pipeline
     or race/auth/retry bug).
  3. `compare` — Any side-by-side matrix (Old vs New behavior, Entry A vs Entry B, Web vs
     App, Role A vs Role B).
  4. `data-diff` — Any state, config, schema, API payload, pagination, or calculation delta.
- **`custom` 3-Act Escape Hatch (~15% edge cases)**: When a feature or bug genuinely does
  not fit the 4 canvases (e.g., drag-and-drop interaction, z-index overlay trap), set
  `template: "custom"` and provide 3 clean static HTML/SVG frames (`acts.before`/`acts.after`
  or `acts.bug`/`acts.fix`) using built-in `.px-box` / `.px-pill` classes. Zero `<script>`
  or `on*` handlers (sanitized by both validator and player).
- **Zero repo / MR lock-in & language adaptive**: Matches the user's prompt language
  automatically (`zh-CN` / `en` built-in, `uiStrings` override for others).

---

## Workflow

### Step 1: Detect User Language & Gather Context

1. **Match the user's language** (`lang` in the JSON payload):
   - Chinese prompt → `"lang": "zh-CN"`; English prompt → `"lang": "en"`.
   - Other languages → set BCP-47 `lang` and pass `uiStrings` overrides.

2. **Acquire diff, surrounding callers, and PR / MR metadata**:
   - **GitHub PR (Primary)**: Use `gh`:
     - Pull PR metadata, changed files, diff, comments, and checks (`gh pr view`, `gh pr diff`, `gh pr checks`).
     - Read surrounding callers & sibling files from the PR head branch/commit.
     - Pull linked issues or specs (`gh issue view`) when referenced.
     - Populate `mrContext` with `platform: "github"`, `url`, `repo` (`owner/repo`), `number`, `baseCommit`, `headCommit`.
   - **GitLab MR**: Use `glab`:
     - Pull MR metadata, diff, discussions, and pipeline checks (`glab mr view`, `glab mr diff`).
     - Populate `mrContext` with `platform: "gitlab"`, `url`, `repo`, `number`, `baseCommit`, `headCommit`.
   - **Local git diff**: Run `git diff` (or `git diff main...HEAD`) → omit `mrContext`.

### Step 2: Review Independently First, Then Structure Into Two Layers

**Review truth first, presentation second (anti-distortion rules):**
- **Do not limit or override your own review**: Use your full code-review judgment, any
  repo-specific rules, or findings already produced by another review skill / CI check —
  this skill is a visual presentation layer, not a narrow checklist.
- **Never let templates dictate findings**: Complete your technical assessment first, then
  map it to reels. Never fabricate or exaggerate issues to fill slots, and never drop a
  real issue just because it is hard to animate (use `custom` or note it in `overview`).
- **Be honest about certainty**: Set `verified: true` only when confirmed by tests or
  reproduction; otherwise set `verified: false` and present unconfirmed suspicions calmly
  as risks or questions for the author, never as guaranteed failures.

Read the diff **together with callers, shared state, and sibling paths**, then organize
your findings into two clean layers:

1. **Layer A — What Changed (`overview` + `kind: "feature"` / `"change"`)**:
   - Populate `overview` with a 1-sentence plain summary, `scope` chips (affected modules),
     and `sideEffects` (any implicit/collateral edits AI or the author touched outside the
     main ticket, such as shared utils, default configs, or dependencies).
   - Pick high-signal Feature / Behavior Change clips based on actual MR scope (typically
     **0–3** — omit if a tiny hotfix has none, or include more when genuinely needed):
     - `kind: "feature"` — New user-visible capability or API/SDK feature.
     - `kind: "change"` — Behavioral change to existing logic or defaults (especially easy
       to miss in AI-generated MRs).
   - **Anti-bloat rule**: Do not create reels for pure refactors, renames, formatting, or
     internal helper extractions; summarize those in `overview` if worth mentioning.
2. **Layer B — Real Bugs & Risks (`kind: "bug"`)**:
   - Surface real failures or risks that hurt end users, system reliability, or business
     invariants (e.g., UI blockers, concurrency/idempotency gaps, auth/IDOR leaks, config
     wipes, state traps — not limited to these).
   - Anchor every issue to exact file paths and line numbers; drop style nitpicks.
   - Order: **Feature / Change clips first**, then **Bug clips ordered `critical` →
     `warning` → `info`** (typically **0–6**, without padding a clean MR or artificially
     dropping real bugs). When a bug directly stems from a feature/change clip, set
     `relatedTo: "<feature-id>"`; when a diff comment reveals why the author wrote tricky
     code, include a concise 1-line `authorIntent`. Even a clean 0-bug MR still delivers a
     valuable visual feature/change walkthrough.

### Step 3: Author the MR Review Script JSON (Plain-Language Stage Gate)

Read `references/script-schema.md` for exact fields of `overview`, `kind`, the 4 canvases,
and `custom`. Follow these copy rules strictly:
- **Zero code jargon on stage**: `title`, `userImpact`, `scene.beforeOutcome`/`afterOutcome`/
  `bugOutcome`/`fixOutcome`, all stage labels, and `captions` MUST use plain everyday
  language — NEVER put function names, prop names, type names, or JS errors (`x-validator`,
  `undefined`, `useMemo`, `.map`) on the video stage.
- **No buzzwords, cryptic abbreviations, or AI clichés**:
  - Avoid corporate/dev buzzwords (黑话: 推演, 锚点, 护栏, 泛化, 契约一致性, 语义分叉, 兜底, 收口).
  - Avoid unexplained abbreviations on stage (`SFX`, `QTY`, `BAL`, `CURP`, `APP.EXE`, `切修后`, `发评`).
  - Avoid dramatic AI clichés (`丝滑`, `稳稳`, `精准`, `瞬间`, `彻底`, `一脸懵`, `体验断裂`, `实锤`, `干净清爽`) and exclamation-mark spam. Write like a calm engineer talking to a teammate.
- **Keep outcome banners short (<= 16 Chinese chars / 1 line)** for Act 3; put the full calm
  explanation in `userImpact` on the right panel.
- **Keep technical precision in developer slots**: Put exact symbols, implementation details
  or root cause (`detailHeadline`/`detailBody` or `fixHeadline`/`fixBody`), context-rich
  unified diffs (`fixDiff`), file/line anchors (`location`), `commentBody`, and `aiPrompt`
  in the right-hand panel and MR handoff fields.

### Step 4: Render or Serve Pixel PR Reels

```bash
# Mode A: Render standalone self-contained HTML (works offline & in artifact panes)
python3 <skill-dir>/scripts/render_reels.py \
  --input /path/to/mr-script.json \
  --output /path/to/output-reels.html

# Mode B: Local server enabling 1-click direct PR / MR comments via local gh / glab
python3 <skill-dir>/scripts/render_reels.py \
  --input /path/to/pr-script.json \
  --serve
```

- Present or open the rendered standalone HTML file (e.g., as a browser preview or artifact
  when supported by the host agent).

### Step 5: Post-Review Handoff

In the summary receipt, **adopted bugs** and **flagged feature/change questions** are
collected together as actionable PR / MR items:
- **Post to PR / MR**: Post each actionable item's `commentBody` to its exact `location` via
  `gh api repos/<owner>/<repo>/pulls/<num>/comments` / `gh pr comment`, or `glab mr note`.
- **Apply Fixes / Adjustments**: Patch code from the collected `aiPrompt` list and run
  relevant tests.

---

## Bundled Resources

- `references/script-schema.md` — Concise schema for `overview`, `kind` (`feature`/`change`/`bug`),
  the 4 universal canvases (`screen`, `flow`, `compare`, `data-diff`), and `custom`.
- `assets/player-template.html` — Self-contained Pixel Barista vertical Reels player with
  PR / MR Overview slide, top category filter (`All` / `Features` / `Bugs`), 3-act universal
  engine, colored side-by-side diff viewer, and direct PR / MR comment receipt.
- `scripts/render_reels.py` — Validates JSON, enforces safety checks on `custom` HTML,
  renders standalone HTML, and optionally serves local direct-comment mode (`--serve`).
- `examples/sample-zh.json` & `examples/sample-en.json` — Full-flow demo scripts combining
  Overview, Feature/Change clips, and Bug clips.
