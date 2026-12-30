<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&color=0d1117&height=130&section=header&text=skill-forge&fontSize=56&fontColor=e6edf3&fontAlignY=42&desc=Forge%20complete%20Agent%20Skills%20for%20AI%20coding%20agents&descAlignY=68&descSize=16&animation=fadeIn" width="100%" alt="skill-forge banner — Forge complete Agent Skills for AI coding agents" />

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=38BDF8&center=true&vCenter=true&width=600&lines=Design%2C%20review%2C%20validate%2C%20package%20Agent%20Skills;Bash%20%2B%20Python%20toolchain;Install%20with%20npx%20skills%20or%20install.sh" alt="Typing tagline: design, review, validate, package Agent Skills; Bash + Python toolchain; install with npx skills or install.sh" />

<p>
  <a href="https://github.com/One4Shell/skill-forge-skill"><img src="https://img.shields.io/github/stars/One4Shell/skill-forge-skill?style=for-the-badge&logo=github&logoColor=white" alt="GitHub stars" /></a>
  <a href="https://github.com/One4Shell/skill-forge-skill/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/One4Shell/skill-forge-skill/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white" alt="CI status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
</p>

<p>
  <img src="https://skillicons.dev/icons?i=bash,python&theme=light" alt="Technologies: Bash, Python" />
</p>

<p>
  <a href="#installation">Installation</a> ·
  <a href="#what-gets-installed">What gets installed</a> ·
  <a href="#after-installation">Usage</a> ·
  <a href="#validation-and-packaging">Validation &amp; packaging</a> ·
  <a href="#development">Development</a> ·
  <a href="#license">License</a>
</p>

</div>

# skill-forge

Installs the **skill-forge** agent skill into any project: `SKILL.md`, the
reference documents in `references/` (authoring guide, frontmatter schema,
validation checklist, review and testing guide, examples), and `scripts/`
with an `init.sh` that generates the skeleton of a new skill in seconds.

The skill teaches your coding agent (Claude Code, OpenCode, Codex, Cursor,
and 70+ others) to **design, review, test, validate, and package complete
skills** for AI agents — following the [Agent Skills specification](https://agentskills.io)
— instead of producing an improvised, inconsistent `SKILL.md` each time. See
[`skills/skill-forge/SKILL.md`](skills/skill-forge/SKILL.md) for the complete
workflow.

---

## Installation

### Recommended: `npx skills`

This repository follows the [Agent Skills specification](https://agentskills.io),
so it installs with a single command via [`npx skills`](https://github.com/vercel-labs/skills)
— no cloning and no configuration:

```bash
npx skills add https://github.com/One4Shell/skill-forge-skill --skill skill-forge
```

`npx skills` automatically detects which coding agents you have installed
and copies (or creates a symlink for) the skill into the correct directory
for each one — `.agents/skills/` for OpenCode/Codex/Cursor/Amp,
`.claude/skills/` for Claude Code, and so on. Add `-a <agent>` to target a
specific agent, or `-g` for a global installation instead of a per-project
one.

### Without npm: the shell installer

Use the installer included in this repository:

```bash
curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash
```

To pass options through the pipe, use `bash -s --`:

```bash
curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash -s -- --claude
```

Alternatively, clone the repository and run the installer locally (no
network access is required at install time):

```bash
git clone https://github.com/One4Shell/skill-forge-skill.git
cd skill-forge-skill
./install.sh --dir /path/to/your/project
```

### `install.sh` options

```text
--dir <path>     Project root to install into (default: current directory)
--path <path>    Custom install path, relative to --dir
                  (default: .agents/skills/skill-forge)
--claude         Shorthand for --path .claude/skills/skill-forge
--ref <ref>      Branch, tag, or full ref to fetch (default: main)
--force          Overwrite existing files (default: skip files that already exist)
--prune          With --force, delete installed files absent from the source
-h, --help       Show help
```

Environment variables (used only in the `curl | bash` case, i.e. without a
local checkout):

| Variable | Purpose |
| --- | --- |
| `SKILL_FORGE_REPO` | GitHub `owner/repo` to fetch from (default built into `install.sh`) |
| `SKILL_FORGE_REF` | Branch, tag, or full ref to fetch (default: `main`) |
| `SKILL_FORGE_BRANCH` | Deprecated fallback for the ref |

> [!NOTE]
> When run through a pipe, the installer ignores any local `skills/` directory
> in the current working directory and downloads the configured repository.
> Both methods never overwrite existing files unless `--force` is passed, so
> they are safe to re-run. Add `--prune` with `--force` to remove files left
> over from an older version; the installer refuses symlink destinations,
> root, and the home directory.

Release tags follow `vX.Y.Z` (see [`CHANGELOG.md`](CHANGELOG.md)); pass one
to `--ref` for a reproducible install.

---

## What gets installed

```text
skills/skill-forge/                 # repository layout — also discoverable as .agents/skills/skill-forge
├── SKILL.md                        # entry point the agent reads
├── scripts/
│   ├── init.sh                     # scaffolds a repo skill, or a local skill (default .agents/skills/<name>/) with --local
│   ├── validate.py                 # enforces spec fields and warns on structure, paths, TODOs, and references
│   └── package_skill.py            # validates and packages a skill, excluding symlinks and likely secrets
├── references/
│   ├── authoring-guide.md          # progressive disclosure, writing, security
│   ├── frontmatter-schema.md       # YAML frontmatter schema and field rules
│   ├── validation-checklist.md     # manual review, security, testing, and pre-release checklist
│   ├── review-and-testing.md       # reviewing existing skills, behavioral tests, trigger cases
│   ├── examples.md                 # three example skills of increasing complexity
│   └── repo-layout.md              # repo/local layout, installers, and pre-publish checks
└── assets/repo-template/
    ├── README.md.tmpl               # template used by init.sh to generate the new skill's README
    ├── install.sh.tmpl              # template used by init.sh to generate the new skill's installer
    └── LICENSE.tmpl                 # license template (MIT by default)
```

---

## After installation

Point your agent at a project containing the skill, then ask it to generate
a new skill in one of two modes.

### Mode 1 — complete GitHub repository (default)

Generates `LICENSE` + `README.md` + `install.sh` + `skills/<name>/`, using
the same installable structure as this repository:

```bash
bash .agents/skills/skill-forge/scripts/init.sh \
  --name "my-skill" \
  --dir ./output \
  --description "What it does and when to use it" \
  --owner-repo "your-org/my-skill-skill"
```

`--name` must be lowercase-hyphenated and at most 64 characters; invalid
names are rejected before anything is created. The result
(`./output/my-skill-skill/`) is immediately installable once published to
GitHub, both via `npx skills add <url> --skill my-skill` and via its own
`install.sh` — no subsequent restructuring is required.

### Mode 2 — project-local skill

Generates only a local skill folder (with `SKILL.md`, `scripts/`,
`references/`, `assets/`), without `LICENSE`, `README.md`, or `install.sh`:

```bash
bash .agents/skills/skill-forge/scripts/init.sh \
  --name "my-skill" \
  --dir . \
  --local \
  --description "What it does and when to use it"
```

The result (`./.agents/skills/my-skill/`) is ready for agents that discover
`.agents/skills/`. Use `--agent pi` for `.pi/skills/`, `--agent claude` for
`.claude/skills/`, or `--skills-dir <path>` for an explicit directory; these
options imply `--local` and cannot be combined with each other. `--bare`
remains a deprecated Pi-specific alias for `--local --agent pi`.

Your agent will use the `SKILL.md` from there to guide you through the
requirements interview, authoring, automated validation, and — in repo
mode — the final publication step.

---

## Validation and packaging

`validate.py` treats Agent Skills specification violations as blocking
errors: missing/mismatched/invalid `name`, missing/empty `description`,
malformed YAML, wrong types for `license`, `compatibility`, `metadata`, or
`allowed-tools`, and `compatibility` over 500 characters or `description`
over 1024. `metadata` must map strings to strings. Unknown top-level fields,
trigger phrasing, body length, `TODO` placeholders, missing bundled paths,
local Markdown links, and orphaned bundled files are warnings; use `--strict`
to make warnings blocking. Project paths such as `src/index.js` are ignored,
and binary assets are matched by their skill-relative path. Malformed YAML is
an error when PyYAML is available; without it the validator warns and skips
structured-field checks.

`package_skill.py` validates the skill before writing the archive and
refuses skills with blocking errors unless `--allow-invalid` is passed. It
excludes `.git`, caches, `.DS_Store`, `.gitkeep`, `.pyc`, and `.pyo`, skips
symlinks and likely secrets (`.env`, `.env.*` except examples, `.pem`,
`.key`, `id_rsa*`) with warnings, refuses an output path inside the skill
directory, and only overwrites an existing archive when `--force` is passed:

```bash
python3 .agents/skills/skill-forge/scripts/package_skill.py path/to/my-skill
```

---

## Development

Run the local test suite (Python standard library and optional PyYAML):

```bash
python3 -m unittest discover -s tests -v
```

To treat validator warnings as errors:

```bash
python3 skills/skill-forge/scripts/validate.py --strict skills/skill-forge
```

Full YAML validation requires PyYAML; without it, the validator emits an
explicit warning and uses its fallback parser. CI runs the suite on Python
3.10–3.13 with and without PyYAML, self-checks `--strict`, runs `shellcheck`,
and checks the reference `skills-ref` validator. Trigger cases for
skill-forge itself live in [`evals/skill-forge-trigger.md`](evals/skill-forge-trigger.md)
and are run manually in fresh agent sessions.

The root `install.sh` is a rendered copy of `install.sh.tmpl`: regenerate it
with `python3 tools/render_installer.py` when the template changes. See
[`CHANGELOG.md`](CHANGELOG.md) for versions and release notes.

---

## License

[MIT](LICENSE) — see the [LICENSE](LICENSE) file for details.