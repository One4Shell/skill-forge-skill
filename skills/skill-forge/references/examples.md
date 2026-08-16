# Worked Examples

Three skills at increasing complexity. Pattern-match a new skill against
whichever tier fits, rather than defaulting to the most elaborate one.

## Tier 1 — Minimal (SKILL.md only)

No bundled resources needed when the instructions are short and don't
depend on anything deterministic enough to script.

```
commit-message-writer/
└── SKILL.md
```

```markdown
---
name: commit-message-writer
description: 'Writes git commit messages following Conventional Commits format (type(scope): summary). Use whenever the user asks for a commit message, wants help committing changes, or asks you to "write a commit" for a diff or set of changes.'
---

# commit-message-writer

Given a diff or a description of changes, write a Conventional Commits
message.

## Format

`<type>(<scope>): <summary>`

Types: feat, fix, docs, style, refactor, perf, test, chore, build, ci

## Rules

1. Summary is imperative mood, lowercase, no trailing period, under 72 chars.
2. Scope is optional; omit parens if there's no clear single scope.
3. If the change is breaking, add `!` after the scope and a `BREAKING
   CHANGE:` footer explaining the break.
4. Body (optional, blank line after summary) explains *why*, not *what* —
   the diff already shows what changed.
5. If given multiple unrelated changes, say so and suggest splitting into
   separate commits rather than writing one message that covers everything.
```

That's the whole skill. No scripts or references earn their place here —
the logic is simple enough to hold in the body.

## Tier 2 — Reference-heavy (multi-variant)

Used when a skill covers several frameworks/platforms and each variant has
enough detail to warrant its own file.

```
api-client-scaffold/
├── SKILL.md
└── references/
    ├── python.md
    ├── typescript.md
    └── go.md
```

`SKILL.md` body (abridged):

```markdown
## Choosing a variant

Ask which language the client should target if it isn't obvious from the
project. Then read only the matching reference file:

- Python → `references/python.md`
- TypeScript → `references/typescript.md`
- Go → `references/go.md`

Each reference file covers the same scaffold (auth handling, retries,
typed request/response models) adapted to that language's idioms.
```

The dispatcher pattern keeps the body short and means the agent only ever
loads the one variant file it actually needs, not all three.

## Tier 3 — Script-heavy (deterministic sub-steps)

Used when parts of the workflow are fiddly or must be exactly reproducible,
so they're implemented as scripts rather than re-derived from prose each
time.

```
release-notes/
├── SKILL.md
├── scripts/
│   ├── collect_commits.py   # deterministic: walks git log between two tags
│   └── render.py            # deterministic: renders commits into the template
└── references/
    └── template.md           # the house-style output template
```

`SKILL.md` body (abridged):

```markdown
## Workflow

1. Ask which two refs (tags/commits) to compare, defaulting to the latest
   tag and HEAD if the user doesn't specify.
2. Run `python3 scripts/collect_commits.py <from> <to>` — this parses
   `git log` deterministically into categorized JSON (feat/fix/breaking/
   other) so categorization doesn't drift between runs.
3. Read `references/template.md` for the exact output format expected.
4. Run `python3 scripts/render.py <commits.json> --template
   references/template.md` to produce the final markdown.
5. Show the result to the user before treating the release notes as final —
   commit categorization from message prefixes alone is imperfect and
   sometimes needs a human correction.
```

Note step 5: even a script-heavy skill should surface a checkpoint for
human review when the deterministic step can't fully guarantee correctness
(e.g. a commit mis-tagged with the wrong type by its author).

## Choosing a tier

- Start at Tier 1. Only add `references/` when the body would otherwise
  exceed the line budget or needs to branch by variant.
- Only add `scripts/` when a step is deterministic, fiddly, or repetitive
  enough that re-deriving it from prose each time risks drift or errors.
- Don't pre-emptively build Tier 3 structure for a skill that's really a
  Tier 1 skill — it adds maintenance overhead without benefit.
