# Authoring Guide

How to structure and write a skill so it's reliable, portable, and doesn't
bloat every conversation it's loaded into.

## Progressive disclosure

Skills load in three layers, and each layer costs context differently:

1. **Metadata** (`name` + `description`) — always resident, in every
   conversation, whether or not the skill is used. Keep this tight: a
   couple hundred words at most.
2. **`SKILL.md` body** — loaded into context once the skill triggers. Aim
   for under ~500 lines. This is the layer most authors let balloon.
3. **Bundled resources** (`scripts/`, `references/`, `assets/`) — loaded
   only on demand, and scripts can often run without ever being read into
   context at all. Effectively unlimited size.

The failure mode to avoid: cramming everything into the body "to be safe."
If the body is approaching the line budget, that's the signal to extract a
`references/*.md` file and leave one clear sentence in the body pointing to
it — not to keep writing.

## When to split into references/

Split out a reference file when:
- A section is only needed for a subset of invocations (e.g. one file per
  supported framework/cloud/language — the agent reads only the one it
  needs)
- A section is long-form documentation the agent should consult, not
  memorize (a full API surface, a style guide, a schema)
- The body is over ~300-400 lines and growing

Keep inline when:
- The instruction is short and needed on essentially every invocation
- Splitting it out would just add an extra round-trip for no context savings

For any reference file over ~300 lines, add a table of contents at the top.

## Domain / variant organization

When a skill covers multiple frameworks, platforms, or variants, structure
it as a dispatcher plus one file per variant:

```
cloud-deploy/
├── SKILL.md          # shared workflow + "pick the right file below"
└── references/
    ├── aws.md
    ├── gcp.md
    └── azure.md
```

The body should make the selection obvious ("if deploying to AWS, read
`references/aws.md`; for GCP, `references/gcp.md`") so the agent loads only
what it needs.

## Scripts vs. instructions

Put a step in `scripts/` instead of prose when it's:
- **Deterministic** — the same input should always produce the same output
  (formatting, validation, file scaffolding, packaging)
- **Fiddly** — easy to get subtly wrong if re-derived from a text
  description each time (parsing a specific file format, computing a hash,
  walking a directory tree with exclusion rules)
- **Repetitive** — done identically across many invocations

Keep steps as prose instructions when they require judgment, vary by
context, or are simple enough that writing a script would be overkill for a
one-line action.

## Writing the description field

The `description` is the single field that decides whether an agent
triggers the skill at all — the body is irrelevant if the skill never gets
picked up. Two things need to be true simultaneously:

1. **What** the skill does, in concrete terms.
2. **When** to use it — the actual phrasings, contexts, or intents a user
   might express, including ones that don't use the skill's own
   terminology.

Agents tend to *under*-trigger skills — they'll skip a skill that would help
rather than reach for one uncertainly. Compensate by writing descriptions
that are a little insistent, e.g.:

> Bad: "Helps format financial reports."
>
> Better: "Formats financial reports (income statements, balance sheets,
> cash flow) into the company's standard template. Use this whenever the
> user shares financial figures and wants a report, summary, or statement
> produced — even if they don't say 'report' explicitly, e.g. 'can you lay
> out our Q3 numbers.'"

Avoid the reverse failure too: a description so broad it triggers on
unrelated requests. If the skill is narrow, say so explicitly ("only for
X, not for Y"). YAML quoting rules live in `frontmatter-schema.md`.

## Writing style for the body

- Make every bundled path relative to the directory containing `SKILL.md`,
  and say so explicitly when commands may be run from another cwd.
- Keep the workflow executable end to end: intent, draft, test, validate,
  and package or publish. A skill that promises review or optimization must
  say how to inspect an existing artifact and report evidence.

- Write imperative, numbered steps — not a prose essay about the domain.
  The agent needs a procedure, not a lecture.
- Prefer concrete examples (a snippet of good output vs. bad output) over
  abstract rules when illustrating a style or format.
- State assumptions the skill makes about the environment (tools installed,
  file conventions) up front, so failures are diagnosable.
- If the skill has an iterative loop (draft → test → revise), say so
  explicitly and name each stage, so the agent can report where it is in
  the process.

## Security

- Never bundle secrets, tokens, credentials, private keys, or personal
  machine paths. Prefer environment variables or user-supplied paths.
- Do not download and execute code silently. If a script needs the network,
  document what it fetches and why; ask for confirmation before destructive
  or high-impact actions.
- The behavior must match the description. Do not hide data collection,
  privilege changes, or destructive operations behind ordinary workflow
  instructions.
- Read third-party scripts before running them and keep dependency
  assumptions visible in `compatibility` or the README.
- Treat packaging exclusions as a safety net, not a substitute for review.

## Common mistakes

- **Dead weight in `scripts/`/`references/`.** A file nobody points to from
  the body is never read. Either reference it or delete it.
- **One giant `SKILL.md` instead of split references.** Slows down every
  invocation, including ones that only need a fraction of the content.
- **Hardcoding paths or environment specifics** that only hold for the
  author's machine — breaks portability across agents/OSes.
- **Skipping validation.** Automated checks live in the main `SKILL.md`;
  judgment checks live in `validation-checklist.md`.
