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
license: MIT
compatibility: Requires bash and python3; PyYAML is recommended for full YAML validation.
metadata:
  version: "1.1.0"
  tags: "agents, skills, authoring, validation"
---

# skill-forge

Turns a workflow, expertise, or set of instructions into a well-formed
**Agent Skill**: `SKILL.md` plus optional `scripts/`, `references/`, and
`assets/` that any spec-compliant agent can discover and use.

All skill paths in this document (`scripts/`, `references/`, `assets/`)
are relative to the directory that contains `SKILL.md`, not to the caller's
working directory. When that directory is not the cwd, invoke scripts as
`<skill-dir>/scripts/...`.

## Workflow

1. **Choose the path.** For a new skill, continue with capture intent. For
   an existing skill that should be reviewed or improved, read
   `references/review-and-testing.md`, inspect every file, run the
   validator and checklist, report findings by severity with evidence, and
   edit only if the user asked for changes. Keep the `name` and directory
   unchanged unless the user approves a rename.
2. **Capture intent.** Extract what the skill should let an agent do, when
   it should trigger, and what good output looks like. Reuse a workflow the
   user already described and confirm it instead of re-asking from scratch.
3. **Research gaps and choose the layout.** Ask about inputs, outputs, edge
   cases, example files, success criteria, and required CLIs/APIs/libraries.
   Look up known tools or conventions instead of guessing. Default to repo
   mode; choose local only when the skill lives inside the current project.
   Read `references/repo-layout.md` before scaffolding.
4. **Write `SKILL.md`.** Read `references/authoring-guide.md` and
   `references/frontmatter-schema.md` first; use `references/examples.md`
   for pattern matching. Draft the frontmatter before the body and show the
   frontmatter to the user while trigger phrasing is still being decided.
   State environment requirements in `compatibility`, then write an
   imperative, ordered body.
5. **Test behavior and triggering.** Follow the procedure in
   `references/review-and-testing.md`. Write 2-3 realistic prompts, run
   each with and without the skill in a fresh session or subagent when
   available, compare the outputs with the user's definition of good, then
   revise and repeat. Check positive, negative, and near-miss trigger
   phrasings. If a fresh context is unavailable, say so and do the static
   checks instead.
6. **Validate.** Run the validator, fix all errors and warnings, then walk
   through `references/validation-checklist.md` for judgment calls and
   security checks. Do not call the skill done while a `TODO` remains.
7. **Package or publish.** Repo mode is already installable; local mode
   needs no repository. Use the packaging script only for a shareable
   archive. Follow the publication checks in `references/repo-layout.md`.

## Choose repo or local mode

- **Repo mode (default):** creates `<dir>/<name>-skill/` with `LICENSE`,
  `README.md`, `install.sh`, and `skills/<name>/`. Use for a shareable or
  publishable skill.
- **Local mode:** creates a skill folder with only `SKILL.md` and resource
  directories. Default location is `<dir>/.agents/skills/<name>/`.
  `--agent pi|claude|agents` selects `.pi/skills/`, `.claude/skills/`, or
  `.agents/skills/`; `--skills-dir <path>` picks an explicit directory
  (relative to `--dir` or absolute). `--agent` and `--skills-dir` imply
  `--local` and are mutually exclusive. `--bare` is a deprecated
  Pi-specific alias for `--local --agent pi`.

Scaffold in repo mode:

```bash
bash <skill-dir>/scripts/init.sh --name "<skill-name>" \
  --dir <parent-directory> \
  --description "<one-line trigger description>" \
  --owner-repo "<github-owner>/<skill-name>-skill"
```

Scaffold in local mode:

```bash
bash <skill-dir>/scripts/init.sh --name "<skill-name>" \
  --dir <project-root> --local \
  --description "<one-line trigger description>"
```

Use `--agent pi` (or `--skills-dir <path>`) to select another destination.
`--name` must be lowercase-hyphenated and at most 64 characters;
`--description` must be at most 1024 characters. Invalid input fails before
anything is created. `--owner-repo` is ignored in local mode.

## Frontmatter rules

- `name`: required, lowercase letters/digits separated by single hyphens,
  at most 64 characters, identical to the skill directory name.
- `description`: required, non-empty, at most 1024 characters; state both
  what the skill does and when it should trigger, with realistic user
  phrasings. A `>-` block scalar or single quotes avoid YAML errors from
  `: `, `#`, and quotes.
- `license`, `compatibility`, `metadata`, and `allowed-tools` are optional;
  see `references/frontmatter-schema.md` for types, limits, and YAML safety.
  `metadata` must contain string keys and string values.

## Validation

```bash
python3 <skill-dir>/scripts/validate.py <path-to-skill-dir>
python3 <skill-dir>/scripts/validate.py --strict <path-to-skill-dir>
```

The validator checks YAML frontmatter (using PyYAML when installed; without
it, a fallback parser runs with an explicit warning), required and optional
spec fields, body length, TODO placeholders, skill-local path references,
and orphaned bundled files. Spec violations are blocking errors; heuristic
checks are warnings. `--strict` makes warnings non-zero, useful before
publishing or in CI. Fix every flagged issue before calling the skill done.

## Package and distribute

- **Repo mode:** replace placeholder `--owner-repo` values, commit, and push.
  Confirm both `npx skills add <repo-url> --skill <name>` and
  `curl -fsSL <raw-install.sh-url> | bash` work. For a reproducible install,
  pass or set a tag ref such as `refs/tags/vX.Y.Z`.
- **Local mode:** validate and confirm there are no leftover TODOs. No repo
  preparation is needed.
- **Shareable archive:** run:

```bash
python3 <skill-dir>/scripts/package_skill.py <path-to-skill-dir> \
  [--out <output.zip>]
```

Packaging validates first and refuses skills with blocking errors unless
`--allow-invalid` is passed. It excludes cache/VCS/junk files, symlinks,
and likely secrets (`.env`, keys, private key files), reports skipped
entries on stderr, refuses an output path inside the skill directory, and
refuses to overwrite an existing archive unless `--force` is passed.

## Bundled resources

| Resource | Use it when |
| --- | --- |
| `scripts/init.sh` | Scaffold a repo-mode or local-mode skill, validate names/descriptions, and render the repo wrapper. |
| `scripts/validate.py` | Lint frontmatter, structure, TODOs, references, and orphaned resources; add `--strict` for CI or release. |
| `scripts/package_skill.py` | Validate and zip a skill into a distributable `.skill`/`.zip` archive without symlinks or secrets. |
| `references/authoring-guide.md` | Decide progressive disclosure, split references, write trigger text, and apply security rules. |
| `references/frontmatter-schema.md` | Check required and optional field rules, YAML safety, and validator behavior. |
| `references/validation-checklist.md` | Run manual review, security, testing, and pre-publication judgment checks. |
| `references/review-and-testing.md` | Review an existing skill, design behavioral tests, and build trigger positive/negative cases. |
| `references/examples.md` | Compare minimal, reference-heavy, and script-heavy worked examples. |
| `references/repo-layout.md` | Choose repo/local layout, understand init and installer behavior, and run pre-publish checks. |
| `assets/repo-template/README.md.tmpl` | Generate the repository README, install commands, and option documentation. |
| `assets/repo-template/install.sh.tmpl` | Generate the no-npm installer with safe local detection, ref pinning, force, and prune behavior. |
| `assets/repo-template/LICENSE.tmpl` | Generate the default MIT license wrapper for a new skill repository. |

## Security and safety

- Never put secrets, tokens, credentials, or personal machine paths in a
  skill or its bundled files.
- Do not add scripts that download and execute code without telling the
  user; document the network operation and get consent when it matters.
- Make behavior match the description. Do not hide destructive actions,
  privilege escalation, or data exfiltration behind ordinary instructions.
- Read third-party scripts before running them, and ask for confirmation
  before destructive actions. Packaging skips symlinks and likely secrets,
  but that is a safety net, not a substitute for review.
