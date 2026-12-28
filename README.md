# skill-forge

Installs the **skill-forge** agent skill into any project: `SKILL.md`,
the reference documents in `references/` (authoring guide, frontmatter
schema, validation checklist, examples), and `scripts/init.sh` to generate
the skeleton of a new skill in seconds.

The skill teaches your coding agent (Claude Code, OpenCode, Codex, Cursor,
and 70+ others) to **design, write, validate, and package complete skills**
for AI agents — following the [Agent Skills specification](https://agentskills.io)
and the conventions used by Anthropic for Claude — instead of producing an
improvised, inconsistent `SKILL.md` each time. See
`skills/skill-forge/SKILL.md` for the complete workflow.

## Installation (recommended)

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

## Installation (without npm)

If you prefer not to depend on the `skills` CLI, use the shell installer
included in this repository:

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

```
--dir <path>     Project root to install into (default: current directory)
--path <path>    Custom install path, relative to --dir
                  (default: .agents/skills/skill-forge)
--claude         Shorthand for --path .claude/skills/skill-forge
--force          Overwrite existing files (default: skip files that already exist)
-h, --help       Show help
```

Environment variables (used only in the `curl | bash` case, i.e. without a
local checkout):

```
SKILL_FORGE_REPO     GitHub "owner/repo" to fetch from (default built into install.sh)
SKILL_FORGE_BRANCH   Branch/ref to fetch (default: main)
```

Both methods never overwrite existing files unless `--force` is passed, so
they are safe to re-run.

## What gets installed

```
skills/skill-forge/                 # repository layout — also discoverable as .agents/skills/skill-forge
├── SKILL.md                        # entry point the agent reads
├── scripts/
│   ├── init.sh                     # generates a complete installable repo for a new skill (default), or a local .pi/skills/<name>/ with --local
│   ├── validate.py                 # enforces Agent Skills spec fields and warns on structure/reference issues
│   └── package_skill.py            # validates and packages a skill into a distributable .skill/.zip archive
├── references/
│   ├── authoring-guide.md          # how to write an effective SKILL.md (progressive disclosure, etc.)
│   ├── frontmatter-schema.md       # YAML frontmatter schema and fields
│   ├── validation-checklist.md     # pre-release review checklist
│   ├── examples.md                 # three example skills of increasing complexity
│   └── repo-layout.md              # the installable-repo pattern (LICENSE + README + install.sh + skills/<name>/)
└── assets/repo-template/
    ├── README.md.tmpl               # template used by init.sh to generate the new skill's README
    ├── install.sh.tmpl              # template used by init.sh to generate the new skill's installer
    └── LICENSE.tmpl                 # license template (MIT by default)
```

## After installation

Point your agent at a project containing the skill, then ask it to generate
a new skill in one of two modes:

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

### Mode 2 — project-local skill (`.pi/skills/`)

Generates only `.pi/skills/<name>/` (with `SKILL.md`, `scripts/`,
`references/`, `assets/`), without `LICENSE`, `README.md`, or `install.sh`:

```bash
bash .agents/skills/skill-forge/scripts/init.sh \
  --name "my-skill" \
  --dir . \
  --local \
  --description "What it does and when to use it"
```

The result (`./.pi/skills/my-skill/`) is discovered automatically by Pi in
the current project. `--bare` remains accepted as a deprecated alias for
`--local`.

Your agent will use the `SKILL.md` from there to guide you through the
requirements interview, authoring, automated validation, and — in repo
mode — the final publication step.

## Validation and packaging behavior

`validate.py` treats Agent Skills specification violations as blocking
errors: missing/mismatched/invalid `name` (including over 64 characters) and
missing/empty `description` (including over 1024 characters). Malformed YAML
is an error when PyYAML is available. Trigger phrasing, body length,
skill-local paths, and orphaned bundled files are warnings; use `--strict`
to make warnings blocking.

`package_skill.py` validates the skill before writing the archive and
refuses skills with blocking errors unless `--allow-invalid` is passed. It
excludes `.git`, caches, `.DS_Store`, `.gitkeep`, `.pyc`, and `.pyo`, refuses
an output path inside the skill directory, and only overwrites an existing
archive when `--force` is passed:

```bash
python3 .agents/skills/skill-forge/scripts/package_skill.py path/to/my-skill
```

## Development

Run the local test suite (Python standard library only):

```bash
python3 -m unittest discover -s tests -v
```

To treat validator warnings as errors:

```bash
python3 skills/skill-forge/scripts/validate.py --strict skills/skill-forge
```

Full YAML validation requires PyYAML; without it, the validator emits an
explicit warning and uses its fallback parser. The test suite covers the
validator, `init.sh` end-to-end, `package_skill.py`, and a self-check of
this skill.

## License

MIT
