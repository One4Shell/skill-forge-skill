# Changelog

All notable changes are documented here. Versions follow
[Semantic Versioning](https://semver.org/); release tags are `vX.Y.Z`.
Version numbers in `SKILL.md` metadata and in this file must match.

## [2.0.0] - 2026-12-31

### Added

- Automatic trigger-eval runner with a structured adapter contract and
  description-candidate evaluation on dev/holdout cases. Description changes
  are written only on explicit request and only when holdout does not worsen.
- `scripts/upgrade.py`: hash-backed updates for generated repos. Modified
  files become conflicts; legacy repos require explicit per-file selection.
- Generator metadata in new generated skills and repositories.

### Changed

- `init.sh` now defaults to local mode. Repo mode is explicit with `--repo`.
  This is a breaking change for callers that omitted the mode flag.
- SKILL.md body reduced below 100 non-blank lines; option descriptions are
  no longer duplicated between scripts and documentation.

## [1.4.0] - 2026-12-31

### Changed

- Generated-file metadata and upgrading support.
- Single source for option lists: `init.sh --help` and `install.sh --help`.
- Default scaffolding mode changed to local in the agent workflow.

## [1.3.0] - 2026-12-31

### Added

- Three behavioral eval cases and a versioned with/without-skill results
  protocol, plus a lightweight schema and fixture checker.

## [1.2.0] - 2026-12-31

### Fixed

- Validator now detects `.env` files and high-confidence secrets, checks
  every symlink, and reports TODO placeholders in all bundled text files.
- Documentation matches the implemented checks and severities.

## [1.1.1] - 2026-12-31

### Fixed

- `--prune` no longer deletes arbitrary files under the destination. Installs
  record owned files and hashes in `.skill-install-manifest.json`; prune
  deletes only unmodified owned files absent from the source. Unlisted,
  modified, and symlinked files are retained.
- Prune refuses destinations without a valid matching manifest. `--adopt`
  records an existing matching installation without modifying files.
- Generated installers inherit the fix from the shared template.

### Upgrade note

Repositories generated with earlier versions still contain the old installer.
Replace it from the updated template or regenerate the repo, then run
`./install.sh --adopt` before using `--prune`.

## [1.1.0] - 2026-12-28

First versioned release.

### Fixed

- Installers ignore a local `skills/` directory in the current working
  directory when run through stdin or `curl | bash`; local source is used
  only from a real script path. Remote tarballs are extracted with the
  top-level directory stripped and checked for `SKILL.md`.
- Generated installers work when a skill name starts with a digit by
  prefixing the environment variable name with `SKILL_`.
- Generated README `cd` commands use the repository basename instead of the
  skill name.
- Packaging skips symlinks and likely secret files and reports them.
- Validation handles non-UTF-8 files without a traceback.
- Validation no longer treats binary assets as orphans or flags ordinary
  project paths such as `src/index.js`.
- `init.sh` rejects descriptions over 1024 characters before creating files.

### Added

- Review-and-test workflow, behavioral test procedure, trigger cases, and
  security guidance.
- Optional frontmatter field type/length checks, `TODO` warnings, unknown
  field warnings, and corrected string-only `metadata` examples.
- `--agent` and `--skills-dir` local initialization options; `.agents/skills`
  is the neutral local default, while `--bare` preserves Pi behavior.
- Installer `--ref` support for branches/tags, `--prune` with `--force`,
  and a maintainer renderer/parity test for the root installer.
- CI with unit tests, strict validation, PyYAML/no-PyYAML runs, shellcheck,
  and the upstream `skills-ref` validator.
- Version metadata, release/changelog conventions, and trigger evaluation
  cases for skill-forge.

### Changed

- `--local` default changed from `.pi/skills/` to `.agents/skills/`.
- Validator path checks are limited to bundled roots and local Markdown
  links; optional fields that violate the specification are blocking errors.
- Skill instructions now cover review, testing, iteration, path resolution,
  and security instead of creation only.
