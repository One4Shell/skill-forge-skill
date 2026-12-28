# The two modes: repo vs. project-local

skill-forge scaffolds skills in one of two modes, chosen by where the skill
should live:

| Mode | Flag | Output | Use when |
| --- | --- | --- | --- |
| Repo (default) | none | `<dir>/<name>-skill/` with `LICENSE`, `README.md`, `install.sh`, `skills/<name>/` | The skill should be shared/published as its own GitHub repo |
| Local | `--local` | `<dir>/.pi/skills/<name>/` with `SKILL.md` + resource dirs only | The skill only lives inside the current project |

`--bare` is a deprecated alias for `--local`: it produces the same
`<dir>/.pi/skills/<name>/` layout and prints a deprecation warning to stderr.

## Repo mode

Every skill meant to be distributed should be shaped as its own installable
repo — not just a loose folder someone has to manually place in the right
spot. This is the pattern used by
[One4Shell/llm-wiki-skill](https://github.com/One4Shell/llm-wiki-skill),
and it's what `scripts/init.sh` scaffolds by default.

A bare skill folder (`SKILL.md` + `scripts/` + `references/`) is easy to
write but awkward to *share*: the recipient has to know which agent-specific
directory to drop it into (`.claude/skills/`, `.agents/skills/`, ...), and
there's no standard install path. Wrapping it in a small repo fixes that:

- **`npx skills add <repo-url> --skill <name>`** works immediately, per the
  [Agent Skills specification](https://agentskills.io) — the installer
  auto-detects installed agents and places the skill correctly for each.
- **`curl -fsSL <raw-install.sh-url> | bash`** works for anyone who doesn't
  want an npm dependency at all.
- **`git clone` + `./install.sh`** works offline, for private/internal
  skills not meant to go through `npx`.

All three install paths point at the same underlying files — no
duplication, no drift.

## The shape

```
<skill-name>-skill/            # repo root
├── LICENSE                    # MIT by default (assets/repo-template/LICENSE.tmpl)
├── README.md                  # install instructions, generated from the template
├── install.sh                 # no-npm installer, generated from the template
└── skills/<skill-name>/       # the actual skill -- this is what gets installed
    ├── SKILL.md
    ├── scripts/                (if any)
    ├── references/             (if any)
    └── assets/                 (if any)
```

The nested `skills/<skill-name>/` path (rather than putting `SKILL.md` at
the repo root) matters: it's what lets `npx skills add <repo-url> --skill
<name>` target the right subtree, and it's what `install.sh` copies from.

## How `scripts/init.sh` builds this

By default (no `--local` flag), `init.sh`:

1. Creates `<dir>/<name>-skill/skills/<name>/` with a starter `SKILL.md`
   and empty `scripts/`, `references/`, `assets/`.
2. Renders `assets/repo-template/README.md.tmpl`,
   `install.sh.tmpl`, and `LICENSE.tmpl` into the repo root, substituting:
   - `{{SKILL_NAME}}` → the skill's name
   - `{{OWNER_REPO}}` → the `--owner-repo` value (or a `<your-org>/...`
     placeholder if omitted — **must be fixed before publishing**)
   - `{{ENV_PREFIX}}` → an uppercased, underscored version of the name, used
     for the `install.sh` environment variable names (e.g. `MY_SKILL_REPO`)
   - `{{DESCRIPTION}}` → the `--description` value, dropped into the README
   - `{{YEAR}}` → current year, for the license copyright line
3. Makes `install.sh` executable.

`init.sh` rejects invalid skill names (must be lowercase-hyphenated, at most
64 characters) and control characters/newlines in name, description, or
owner-repo. It also verifies the templates exist before creating any target
directory, so a broken template bundle cannot leave a partial scaffold.
Both `init.sh` and generated `install.sh` fail clearly when an option that
needs a value is missing one.

Pass `--local` to skip steps 2–3 and get only `<dir>/.pi/skills/<name>/`
with `SKILL.md` and the empty resource directories — appropriate when the
skill is meant to live inside this project's Pi skills directory rather
than ship as its own repo. `--bare` still works as a deprecated alias.

## Local mode

Local mode is the lightweight path: no `LICENSE`, `README.md`, or
`install.sh`, just the skill folder itself:

```
<project-root>/.pi/skills/<skill-name>/
├── SKILL.md
├── scripts/      (with .gitkeep if empty)
├── references/   (with .gitkeep if empty)
└── assets/       (with .gitkeep if empty)
```

Pi discovers skills placed under the project's `.pi/skills/` directory
automatically, so the skill works as soon as it is validated. Choose local
mode when the skill is project-specific, private, or the user doesn't want
repository boilerplate around it.

## Checklist before publishing a generated repo

- [ ] Replace the `<your-org>/<name>-skill` placeholder in `README.md` and
      `install.sh` with the real GitHub `owner/repo` (or pass `--owner-repo`
      to `init.sh` up front to avoid this step)
- [ ] `SKILL.md` frontmatter and body are filled in (no leftover `TODO`s)
- [ ] `python3 scripts/validate.py --strict skills/<name>` passes (with PyYAML installed for full YAML validation)
- [ ] `install.sh` was actually run once against a scratch directory to
      confirm it places files correctly — don't just eyeball it
- [ ] License in `LICENSE` matches what the user actually wants to release
      under (default is MIT; swap `assets/repo-template/LICENSE.tmpl`
      before scaffolding if the user wants something else)
- [ ] If the skill has real dependencies beyond what `install.sh` copies
      (a specific CLI, a runtime version), that's called out in
      `README.md` and/or the frontmatter's `compatibility` field

## Checklist before using a local-mode skill

- [ ] `SKILL.md` frontmatter and body are filled in (no leftover `TODO`s)
- [ ] `python3 scripts/validate.py --strict .pi/skills/<name>` passes (with PyYAML installed for full YAML validation)
- [ ] Any bundled script is executable and works from the project root
- [ ] The skill doesn't reference `LICENSE`/`README.md`/`install.sh`, since
      local mode doesn't create them
