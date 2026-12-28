# AGENTS.md

Guidelines for AI coding agents and contributors authoring or maintaining skills in this repository.

## Repository Layout

Every skill lives in its own self-contained directory under `skills/<skill-name>/`:

```text
skills/
  <skill-name>/           # kebab-case directory name (must match frontmatter `name`)
    SKILL.md              # Required: YAML frontmatter + instructions
    scripts/              # Optional: executable helper scripts
    references/           # Optional: detailed docs/schemas loaded on demand
    assets/               # Optional: static templates or visual assets
    examples/             # Optional: sample payloads / fixtures for smoke testing
```

## Authoring Rules

1. **Naming**:
   - Directory name and `SKILL.md` frontmatter `name` MUST be identical and `kebab-case` (e.g., `pixel-pr-reels`).
   - Entrypoint filename MUST be uppercase `SKILL.md`.
2. **Frontmatter (`SKILL.md`)**:
   - Required fields: `name` and `description`.
   - Write `description` for an AI router: state **what** the skill does and **when** to trigger it (include concrete user intents/phrases), while staying concise since descriptions are loaded in every session.
3. **Context Economy (Progressive Disclosure)**:
   - Keep `SKILL.md` under **500 lines**.
   - Move detailed schemas, platform guides, and large templates into `references/` and `assets/`.
   - Prefer runnable scripts in `scripts/` over long inline code blocks.
4. **Public & Generic Scope**:
   - This is a **public** repository. Every skill must work out of the box with standard public tooling (GitHub, GitLab, local git, standard CLIs) and MUST NOT contain private/corporate URLs, internal toolchains, credentials, or tokens.
   - Keep outputs language-adaptive (match the user's prompt language when applicable).

## Checklist When Adding or Updating a Skill

1. Scaffold from `template/SKILL.md.tmpl` into `skills/<skill-name>/SKILL.md`.
2. Update the **Available Skills** table in `README.md`.
3. Register the new skill path in `.claude-plugin/marketplace.json`.
4. Add example fixtures in `examples/` if the skill includes scripts, so CI can run a smoke test.
5. Run validation locally:
   ```bash
   python3 scripts/validate_skills.py
   ```
6. Use Conventional Commits scoped by skill name, e.g. `feat(pixel-pr-reels): ...` or `fix(pixel-pr-reels): ...`.
