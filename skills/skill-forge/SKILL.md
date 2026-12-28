---
name: skill-forge
description: >-
  Designs, writes, reviews, validates, and packages complete Agent Skills
  (SKILL.md bundles) for AI coding agents such as Claude Code, OpenCode,
  Codex, Cursor, and any other spec-compliant agent. Use this whenever the
  user wants to create a new skill, turn a workflow or set of instructions
  into a reusable skill, improve, optimize, or refactor an existing skill,
  add scripts, references, or assets to a skill, validate or lint a skill,
  tune a skill's trigger description, or package a skill for distribution.
  Trigger on phrasings such as "make a skill", "turn this into a reusable
  skill", "write SKILL.md", "review my skill", "crea una skill", "trasforma
  questo workflow in una skill", "ottimizza questa skill", "migliora questa
  skill", and "valida questa skill", even when the user does not use the
  word "skill" explicitly. Do not use for one-off questions about a domain
  or for ordinary code edits unrelated to reusable skill artifacts.
---

# skill-forge

Turns a workflow, expertise, or set of instructions into a well-formed
**Agent Skill**: `SKILL.md` plus optional `scripts/`, `references/`, and
`assets/` that any spec-compliant agent can discover and use.

## When to use

Use when the user wants to create a skill, capture a repeatable workflow,
improve or refactor an existing `SKILL.md`, add bundled resources, tune
triggering, validate a skill, or package one for distribution.

Do not use for a one-off domain question or an ordinary code edit: the
deliverable must be a reusable skill artifact.

## Workflow

1. **Capture intent.** Extract what the skill should let an agent do, when
   it should trigger, and what good output looks like. If the user already
   described a workflow in the conversation, reuse those details and confirm
   instead of re-asking from scratch.
2. **Research gaps.** Ask about inputs, outputs, edge cases, example files,
   success criteria, and required CLIs/APIs/libraries. Look up known tools
   or conventions instead of guessing.
3. **Choose the layout.** Default to repo mode; choose local only when the
   skill lives inside the current project. Read `references/repo-layout.md`
   before scaffolding.
4. **Write `SKILL.md`.** Frontmatter first, then imperative, ordered body.
   Read `references/authoring-guide.md` before drafting and
   `references/frontmatter-schema.md` for field rules. Use
   `references/examples.md` for pattern matching.
5. **Validate.** Run the validator, fix all errors and warnings, then walk
   through `references/validation-checklist.md` for judgment calls.
6. **Package or publish.** Repo mode is already installable; local mode
   needs no repository. Use the packaging script only for a shareable
   archive. Show the frontmatter before drafting if the user is still
   deciding trigger phrasing.

## Choose repo or local mode

- **Repo mode (default):** creates `<dir>/<name>-skill/` with `LICENSE`,
  `README.md`, `install.sh`, and `skills/<name>/`. Use for a shareable or
  publishable skill.
- **Local mode:** creates `<dir>/.pi/skills/<name>/` with only `SKILL.md`
  and resource directories. Use for a project-local skill discovered by Pi.
  `--bare` is a deprecated alias for `--local`.

Scaffold in repo mode:

```bash
bash scripts/init.sh --name "<skill-name>" --dir <parent-directory> \
  --description "<one-line trigger description>" \
  --owner-repo "<github-owner>/<skill-name>-skill"
```

Scaffold in local mode:

```bash
bash scripts/init.sh --name "<skill-name>" --dir <project-root> --local \
  --description "<one-line trigger description>"
```

`--name` must be lowercase-hyphenated and at most 64 characters; invalid
names fail immediately. `--owner-repo` is ignored in local mode.

## Frontmatter rules

- `name`: required, lowercase letters/digits separated by single hyphens,
  at most 64 characters, identical to the skill directory name.
- `description`: required, non-empty, at most 1024 characters; state both
  what the skill does and when it should trigger, with realistic user
  phrasings. A `>-` block scalar or single quotes avoid YAML errors from
  `: `, `#`, and quotes.
- Other fields are optional; check `references/frontmatter-schema.md` for
  spec fields and agent-specific support.

## Validation

```bash
python3 scripts/validate.py <path-to-skill-dir>
python3 scripts/validate.py --strict <path-to-skill-dir>
```

The validator checks YAML frontmatter (using PyYAML when installed; without
it, a fallback parser runs with an explicit warning), required spec fields,
body length, skill-local path references, and orphaned bundled files.
Spec violations are blocking errors; heuristic checks are warnings.
`--strict` turns warnings into a non-zero exit, useful before publishing
or in CI. Fix every flagged issue before calling the skill done.

## Package and distribute

- **Repo mode:** replace placeholder `--owner-repo` values, commit, and push.
  Confirm both `npx skills add <repo-url> --skill <name>` and
  `curl -fsSL <raw-install.sh-url> | bash` work.
- **Local mode:** validate and confirm there are no leftover TODOs. No repo
  preparation is needed.
- **Shareable archive:** run:

```bash
python3 scripts/package_skill.py <path-to-skill-dir> [--out <output.zip>]
```

Packaging validates first and refuses skills with blocking errors unless
`--allow-invalid` is passed. It excludes cache/VCS/junk files, refuses an
output path inside the skill directory, and refuses to overwrite an existing
archive unless `--force` is passed.

## Reference files

- `references/authoring-guide.md` — progressive disclosure, writing style,
  splitting resources, common mistakes.
- `references/frontmatter-schema.md` — required and optional fields, YAML
  safety, validator behavior.
- `references/validation-checklist.md` — manual judgment checks to run
  after automated validation.
- `references/examples.md` — minimal, reference-heavy, and script-heavy
  worked examples.
- `references/repo-layout.md` — installable-repo layout, init behavior, and
  pre-publish checks.

## Scripts

- `scripts/init.sh` — scaffold a repo-mode or local-mode skill.
- `scripts/validate.py` — lint frontmatter, structure, references, and
  orphaned resources.
- `scripts/package_skill.py` — validate and zip a skill into a distributable
  `.skill`/`.zip` archive.

## Assets

- `assets/repo-template/` — templates used by `scripts/init.sh` for the repo
  wrapper: `README.md.tmpl`, `install.sh.tmpl`, and `LICENSE.tmpl`.
