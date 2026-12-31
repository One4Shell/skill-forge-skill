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
  version: "2.0.0"
  tags: "agents, skills, authoring, validation"
---

# skill-forge

Turns a workflow, expertise, or set of instructions into a well-formed
**Agent Skill**: `SKILL.md` plus optional `scripts/`, `references/`, and
`assets/` that any spec-compliant agent can discover and use.

All skill paths below are relative to the directory containing `SKILL.md`,
not the caller's cwd. Invoke scripts as `<skill-dir>/scripts/...`.

## Workflow

1. **Choose the path.** For an existing skill to review or improve, read
   `references/review-and-testing.md`, inspect every file, validate, report
   findings by severity with evidence, and edit only when asked. Keep the
   name and directory unless the user approves a rename.
2. **Capture intent.** Extract the outcome, trigger context, and definition
   of good output. Reuse and confirm a workflow the user already described.
3. **Decide mode and layout.** Choose repo mode only when the skill should be
   shared or published; otherwise use local mode. If unclear, use local.
   Read `references/repo-layout.md` before scaffolding.
4. **Research gaps.** Ask about inputs, outputs, edge cases, examples,
   success criteria, and required CLIs, APIs, or libraries. Look up facts
   instead of guessing.
5. **Write `SKILL.md`.** Read `references/authoring-guide.md`,
   `references/frontmatter-schema.md`, and `references/examples.md` first.
   Draft frontmatter first, show trigger wording to the user, state runtime
   requirements in `compatibility`, then write an imperative ordered body.
6. **Test behavior and triggering.** Follow
   `references/review-and-testing.md`. Run realistic prompts with and
   without the skill in fresh sessions when available; compare the outputs
   and check positive, negative, and near-miss triggers. If sessions are
   unavailable, say so and run the static checks instead.
7. **Validate.** Run the validator, fix errors and warnings, and walk
   through `references/validation-checklist.md`. Never call a skill done
   while a TODO remains.
8. **Package or publish.** Repo mode is already installable; local mode
   needs no repository. Package only for a shareable archive and follow the
   publication checks in `references/repo-layout.md`.

## Modes and scaffolding

Use `scripts/init.sh --help` for options; do not rely on copied flag tables.

```bash
# Local skill (default): <project>/.agents/skills/<name>/
bash <skill-dir>/scripts/init.sh --name "<skill-name>" \
  --dir <project-root> --description "<what and when>"

# Repo skill: <parent>/<name>-skill/ with README, LICENSE, and installer
bash <skill-dir>/scripts/init.sh --repo --name "<skill-name>" \
  --dir <parent-directory> --description "<what and when>" \
  --owner-repo "<owner>/<skill-name>-skill"
```

Default mode is local. The agent chooses repo only when sharing or
publishing is part of the request. `--agent pi|claude|agents` and
`--skills-dir <path>` select another local destination and imply local.

## Frontmatter and validation

`name` is required, lowercase-hyphenated, at most 64 characters, and equal
to the directory name. `description` is required, non-empty, at most 1024
characters, and states what the skill does and when to trigger it. Optional
fields and YAML safety are documented in `references/frontmatter-schema.md`.

```bash
python3 <skill-dir>/scripts/validate.py <path-to-skill-dir>
python3 <skill-dir>/scripts/validate.py --strict <path-to-skill-dir>
```

The validator checks frontmatter, body length, TODO placeholders in bundled
text files, skill-local links and orphans, secret files and credential
patterns, and every symlink. Spec violations, high-confidence secrets, and
escaping symlinks are errors; heuristic findings are warnings that
`--strict` turns into failures. PyYAML enables full YAML checking; without
it the fallback parser warns. Fix every flagged issue before finishing.

## Distribute and update

- Repo mode: fix placeholder owner/repo values, commit, push, and verify
  both `npx skills add <repo-url> --skill <name>` and
  `curl -fsSL <raw-install.sh-url> | bash`. Pin a tag ref for reproducible
  installs.
- Update a generated repo with `python3 <skill-dir>/scripts/upgrade.py
  <repo> --check`; use `--apply` for safe updates. Modified files stay
  untouched and are reported as conflicts with a diff. Legacy repos without
  `.skill-forge-generated.json` need explicit `--file` selection.
- Shareable archive: `python3 <skill-dir>/scripts/package_skill.py
  <path-to-skill-dir> [--out <output.zip>]`. Packaging validates first and
  excludes caches, symlinks, and likely secrets.

## Bundled resources

- `scripts/init.sh` — scaffold local or repo skills and record generated
  files for safe upgrades.
- `scripts/validate.py` — structural, TODO, path, secret, and symlink lint;
  add `--strict` for CI or release.
- `scripts/upgrade.py` — check or apply generated-file updates without
  overwriting local modifications.
- `scripts/package_skill.py` — validate and zip a distributable archive.
- `references/authoring-guide.md` — progressive disclosure, writing, and
  security.
- `references/frontmatter-schema.md` — field rules, YAML safety, validator
  behavior.
- `references/validation-checklist.md` — manual review and release checks.
- `references/review-and-testing.md` — review method, behavioral tests, and
  trigger cases.
- `references/examples.md` and `references/repo-layout.md` — worked examples, modes, installer safety, upgrade and publication checks.
- `assets/repo-template/README.md.tmpl`, `assets/repo-template/install.sh.tmpl`, `assets/repo-template/LICENSE.tmpl` — repo templates.

## Security and safety

Never put secrets, tokens, credentials, or personal machine paths in a
skill. Do not add scripts that download and execute code without telling the
user or obtaining consent. Make behavior match the description; never hide
destructive actions, privilege escalation, or data exfiltration. Read
third-party scripts before running them and confirm destructive actions.
Packaging and validation are safety nets, not substitutes for review.
