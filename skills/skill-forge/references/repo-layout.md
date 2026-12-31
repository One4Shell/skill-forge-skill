# The two modes: repo vs. project-local

skill-forge scaffolds skills in one of two modes, chosen by where the skill
should live:

| Mode | Flag | Output | Use when |
| --- | --- | --- | --- |
| Local (default) | none or `--local` | `<dir>/.agents/skills/<name>/` by default, with `SKILL.md` + resource dirs only | The skill only lives inside the current project |
| Repo | `--repo` | `<dir>/<name>-skill/` with `LICENSE`, `README.md`, `install.sh`, `skills/<name>/` | The skill should be shared/published as its own GitHub repo |

Local mode can select another destination: `--agent pi|claude|agents`
maps to `.pi/skills/`, `.claude/skills/`, or `.agents/skills/`, while
`--skills-dir <path>` names a skills directory explicitly (relative to
`--dir`, or absolute). `--agent` and `--skills-dir` imply local mode and are
mutually exclusive with `--repo`. `--bare` is a deprecated Pi-specific alias
for `--local --agent pi`. Run `init.sh --help` for the canonical option list;
this document describes behavior rather than duplicating every flag.

## Repo mode

Every skill meant to be distributed should be shaped as its own installable
repo — not just a loose folder someone has to manually place in the right
spot. That is what `scripts/init.sh --repo` scaffolds.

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

With `--repo`, `init.sh`:

1. Creates `<dir>/<name>-skill/skills/<name>/` with a starter `SKILL.md`
   and empty `scripts/`, `references/`, `assets/`.
2. Renders `assets/repo-template/README.md.tmpl`,
   `install.sh.tmpl`, and `LICENSE.tmpl` into the repo root, substituting:
   - `{{SKILL_NAME}}` → the skill's name
   - `{{OWNER_REPO}}` → the `--owner-repo` value (or a `<your-org>/...`
     placeholder if omitted — **must be fixed before publishing**)
   - `{{ENV_PREFIX}}` → an uppercased, underscored version of the name, used
     for the `install.sh` environment variable names (e.g. `MY_SKILL_REPO`).
     Names starting with a digit get a `SKILL_` prefix so the variable is
     always valid shell syntax.
   - `{{REPO_NAME}}` → the basename of `--owner-repo`, used by the README's
     `cd` command
   - `{{DESCRIPTION}}` → the `--description` value, dropped into the README
   - `{{YEAR}}` → current year, for the license copyright line
3. Makes `install.sh` executable.
4. Records generated files and their hashes in `.skill-forge-generated.json`
   so `scripts/upgrade.py` can update untouched files later.

`init.sh` rejects invalid skill names (must be lowercase-hyphenated, at most
64 characters), descriptions over 1024 characters, and control
characters/newlines in name, description, owner-repo, or skills-dir. It also
verifies the templates exist before creating any target directory, so a
broken template bundle cannot leave a partial scaffold. Both `init.sh` and
generated `install.sh` fail clearly when an option that needs a value is
missing one.

Without `--repo`, `init.sh` creates only a local skill folder with
`SKILL.md`, a small generator marker, and empty resource directories. The
default is `<dir>/.agents/skills/<name>/`; use `--agent` or `--skills-dir`
for another destination. The agent chooses repo mode only when sharing or
publishing is part of the request; when unclear it uses local mode.

## Local mode

Local mode is the lightweight path: no `LICENSE`, `README.md`, or
`install.sh`, just the skill folder itself:

```
<project-root>/.agents/skills/<skill-name>/   # default
├── SKILL.md
├── scripts/      (with .gitkeep if empty)
├── references/   (with .gitkeep if empty)
└── assets/       (with .gitkeep if empty)
```

The neutral default is `.agents/skills/`. Select `.pi/skills/` with
`--agent pi`, `.claude/skills/` with `--agent claude`, or any directory with
`--skills-dir`. The chosen agent must discover that directory; validate the
skill once it is in place. Choose local mode when the skill is
project-specific, private, or the user doesn't want repository boilerplate.

## Installer behavior

Generated installers detect a local checkout only when the script path is
real and readable; when run through `curl | bash` they ignore the current
directory and always fetch the configured repository. The tarball is
extracted with its top-level directory stripped and checked for
`skills/<name>/SKILL.md` before copying.

Run `install.sh --help` for the option list. `--ref` selects a branch, tag,
or full ref (for example `refs/tags/v1.2.0`), with environment fallbacks
`<PREFIX>_REF` and the deprecated `<PREFIX>_BRANCH`; the default is `main`.
`--force` overwrites files, and destinations that are symlinks, root, or home
are refused.

Installs write `.skill-install-manifest.json` with the skill name and hashes
of files owned by the installer. `--prune --force` deletes only owned regular
files that are absent from the new source and whose hash is unchanged.
Unlisted files, modified files, and symlinks are kept with a message. Prune
refuses destinations without a valid matching manifest. For an installation
created before manifests existed, run `install.sh --adopt` once: it records
only files that match the source, without writing or deleting payload files.
Then `--prune` can be used safely.

## Updating a generated repo

From a skill-forge installation, run:

```bash
python3 <skill-dir>/scripts/upgrade.py <repo> --check
python3 <skill-dir>/scripts/upgrade.py <repo> --apply
```

The upgrade replaces a generated file only when its current hash still
matches the hash recorded in `.skill-forge-generated.json`. Locally modified
files are shown as conflicts with a diff and left untouched; missing files
are not restored without `--restore-missing`. Replaced files are copied to
`.skill-forge-backup/<timestamp>/` first.

A legacy repo without a marker is check-only. To replace specific files,
review the output and pass one or more `--file <relative-path>` options with
`--apply`; the command backs each file up before writing and records only
files it can verify as generated.

- [ ] Replace the `<your-org>/<name>-skill` placeholder in `README.md` and
      `install.sh` with the real GitHub `owner/repo` (or pass `--owner-repo`
      to `init.sh` up front to avoid this step)
- [ ] `SKILL.md` frontmatter and body are filled in (no leftover `TODO`s)
- [ ] `python3 scripts/validate.py --strict skills/<name>` passes (with PyYAML installed for full YAML validation)
- [ ] `python3 scripts/validate.py --strict` reports no TODO placeholders
      in any bundled text file, secret files or high-confidence credentials,
      symlinks, or undocumented bundled resources
- [ ] `install.sh` was actually run once against a scratch directory to
      confirm it places files correctly — don't just eyeball it
- [ ] For a release, the README or install instructions pin a tag ref and
      the installer was tested from that tag as well as from `main`
- [ ] License in `LICENSE` matches what the user actually wants to release
      under (default is MIT; swap `assets/repo-template/LICENSE.tmpl`
      before scaffolding if the user wants something else)
- [ ] If the skill has real dependencies beyond what `install.sh` copies
      (a specific CLI, a runtime version), that's called out in
      `README.md` and/or the frontmatter's `compatibility` field

## Checklist before using a local-mode skill

- [ ] `SKILL.md` frontmatter and body are filled in (no leftover `TODO`s)
- [ ] `python3 scripts/validate.py --strict <skills-dir>/<name>` passes
      (with PyYAML installed for full YAML validation), where `<skills-dir>`
      is the directory selected by `--local`, `--agent`, or `--skills-dir`
- [ ] Any bundled script is executable and works from the project root;
      paths are resolved relative to the directory containing `SKILL.md`
- [ ] The skill doesn't reference `LICENSE`/`README.md`/`install.sh`, since
      local mode doesn't create them
