# Frontmatter Schema

The YAML block at the top of every `SKILL.md`, delimited by `---` lines.
Only `name` and `description` are universally required by the
[Agent Skills specification](https://agentskills.io); everything else is
optional and support varies by agent.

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

| Field         | Type   | Rules |
|---------------|--------|-------|
| `name`        | string | Lowercase, hyphen-separated (`my-skill`, not `MySkill` or `my_skill`). Must exactly match the containing directory's name. |
| `description` | string | Non-empty. States both *what* the skill does and *when* to use it. No hard length limit in the spec, but keep it tight — long descriptions cost context on every single conversation, whether or not the skill fires, and some agent UIs truncate for display. A few hundred words is a reasonable ceiling. |

**YAML-safety:** a plain (unquoted) description breaks the moment it
contains `: ` (colon+space), `#`, or quote characters — the classic symptom
is `Error in user YAML: mapping values are not allowed in this context`.
Since most real descriptions contain a colon somewhere, always write the
value either single-quoted (escaping any inner `'` as `''`) or as a `>-`
block scalar, as in the examples throughout this file. The same applies to
any other free-text field (`license`, `author`, ...).

## Optional fields

| Field           | Type         | Purpose |
|-----------------|--------------|---------|
| `version`       | string       | Semver for the skill itself, useful once you're iterating and distributing updates. |
| `license`       | string       | SPDX identifier (`MIT`, `Apache-2.0`, ...) if the skill is distributed separately from its parent project. |
| `compatibility` | string/list  | Declares required tools/runtimes (e.g. `python3`, `node>=18`, a specific CLI). Rarely needed — only add it when the skill genuinely won't function without something not universally present. |
| `author`        | string       | Attribution for shared/distributed skills. |
| `tags`          | list         | Free-form categorization, useful for skill registries/marketplaces that list many skills. |

Not every agent reads every optional field — `name` and `description` are
the only ones you can rely on universally. Treat the rest as documentation
for humans and for agents sophisticated enough to use them, not as
guaranteed behavior.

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
version: 1.2.0
license: MIT
compatibility: git
tags: [git, release, documentation]
---
```

## Validation

`scripts/validate.py` checks:
- Frontmatter block exists and parses as real YAML when PyYAML is
  installed (an unquoted description containing `: ` is reported as an
  error, matching what agents' YAML loaders reject). Without PyYAML it
  emits an explicit warning and uses a simple fallback parser that handles
  quoted and block scalars but cannot detect YAML syntax errors.
- `name` is present and matches the directory name; invalid
  lowercase-hyphenated patterns and names over 64 chars are warnings
- `description` is present, not obviously missing trigger language, and
  under the 1024-char soft limit
- Body length against the ~500-line guideline
- That skill-local relative paths mentioned in the body exist (URLs,
  placeholders, and partial names inside longer extensions are ignored),
  and that bundled files are referenced from the body

Pass `--strict` to make warnings produce a non-zero exit code. This is
useful in CI or before publishing. It does not validate optional fields
beyond presence — review those by hand.
