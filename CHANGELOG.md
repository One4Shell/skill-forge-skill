# Changelog

All notable changes are documented here. Versions follow
[Semantic Versioning](https://semver.org/); release tags are `vX.Y.Z`.
Version numbers in `SKILL.md` metadata and in this file must match.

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
