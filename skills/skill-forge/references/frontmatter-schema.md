# Frontmatter Schema

The YAML block at the top of every `SKILL.md`, delimited by `---` lines.
Only `name` and `description` are required by the
[Agent Skills specification](https://agentskills.io). Optional field support
varies by agent, so treat the rest as useful metadata rather than guaranteed
behavior.

## Required fields

```yaml
---
name: my-skill
description: >-
  What this skill does, and specifically when to use it. This is the only
  field that decides whether the skill triggers, so be concrete about
  trigger phrasing, not just a summary of functionality.
---
```

| Field | Rules |
|-------|-------|
| `name` | Lowercase letters/digits separated by single hyphens (`my-skill`, not `MySkill` or `my_skill`). No leading/trailing/double hyphens. Maximum 64 characters. Must exactly match the containing directory's name. |
| `description` | Non-empty string, maximum 1024 characters. States both *what* the skill does and *when* to use it, with realistic user phrasings. |

**YAML safety:** a plain unquoted scalar breaks on `: ` (colon+space), a
leading `#`, or certain quote patterns. The classic symptom is
`Error in user YAML: mapping values are not allowed in this context`.
Write free-text values as a `>-` block scalar or single-quoted string
(escaping inner `'` as `''`). This applies to every free-text field.

## Optional fields

Standard Agent Skills fields:

| Field | Type | Purpose |
|-------|------|---------|
| `license` | string | SPDX identifier (`MIT`, `Apache-2.0`, ...) when the skill is distributed separately from a parent project. |
| `compatibility` | string | Required tools/runtimes (e.g. `python3`, `node>=18`, a specific CLI), up to 500 characters. Add only when the skill genuinely cannot work without something. |
| `metadata` | mapping | Free-form string key/value data for human or registry use. Put custom fields such as version, author, or tags here instead of inventing top-level keys. |
| `allowed-tools` | string | Agent-specific tool restrictions, where supported (for example Claude Code). Ignored by agents that do not implement it. |

Non-standard top-level fields such as `version`, `author`, or `tags` may be
ignored by agents and registries. Prefer `metadata` for custom information:

```yaml
metadata:
  version: "1.2.0"
  author: your-org
  tags: "git, release, documentation"
```

`metadata` is a mapping from string keys to string values. Quote versions
and comma-separated values; a YAML list such as `tags: [git, release]` does
not satisfy the specification.

## Minimal valid example

```yaml
---
name: changelog-writer
description: 'Drafts a CHANGELOG.md entry from a set of git commits or a PR diff, following Keep a Changelog format. Use whenever the user asks for release notes, a changelog entry, or to summarize what changed for a release.'
---
```

## Fuller example

```yaml
---
name: changelog-writer
description: >-
  Drafts a CHANGELOG.md entry from a set of git commits or a PR diff,
  following Keep a Changelog format. Use whenever the user asks for release
  notes, a changelog entry, or to summarize what changed for a release.
license: MIT
compatibility: git
metadata:
  version: "1.2.0"
  tags: "git, release, documentation"
---
```

## Validation behavior

`scripts/validate.py` enforces the required Agent Skills rules as blocking
errors:

- `name` is present, a string, matches the directory name, follows the
  lowercase-hyphenated pattern, and is at most 64 characters.
- `description` is present, a string, non-empty, and at most 1024
  characters.

Optional fields are checked when present: `license`, `compatibility`, and
`allowed-tools` must be strings, `compatibility` is limited to 500
characters, and `metadata` must be a mapping of string keys to string
values. Unknown top-level fields are warnings, not errors.

Warnings cover heuristic checks: missing trigger phrasing (checked against
common English, Italian, Spanish, French, and German cues), body length,
`TODO` placeholders in bundled text files (a line can opt out with the
`validate:ignore-todo` marker), missing bundled paths, local Markdown link
targets, orphaned bundled files, low-confidence credential assignments, and
symlinks that stay inside the skill. `.env` files, high-confidence secrets,
and symlinks escaping the skill are errors. Generic project paths such as
`src/index.js` are not checked. Malformed YAML is an error when PyYAML is
installed; without PyYAML the validator warns, uses a limited fallback
parser, and does not validate structured fields such as `metadata`. Pass
`--strict` to make warnings fail.
