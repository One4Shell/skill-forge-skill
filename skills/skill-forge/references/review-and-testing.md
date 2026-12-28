# Review and Testing

Use this reference when improving an existing skill or before declaring a new
one done. Validation checks form; these procedures check behavior.

## Reviewing an existing skill

1. **Read before changing.** Read `SKILL.md` and every bundled file. Note
   what the skill promises, what it instructs an agent to do, and which
   dependencies it assumes.
2. **Preserve a comparison point.** Copy the skill directory aside (or use
   version control) so the old and new behavior can be compared. Do not
   overwrite the only copy.
3. **Check the mechanics.** Run `scripts/validate.py` and
   `scripts/validate.py --strict`, then walk through
   `references/validation-checklist.md`.
4. **Report findings first.** Group findings by severity (blocking, major,
   minor), cite file and line or a concrete command, and explain impact.
   Do not edit the skill unless the user asked for changes.
5. **Keep identity stable.** Preserve the `name` and directory name unless
   the user explicitly asks to rename the skill. Renaming changes trigger
   identity and install paths.
6. **If editing, work in small checks.** Fix one category, rerun the
   validator, then rerun the behavioral and trigger tests below. Compare
   results with the copy rather than relying on memory.

Review checks should cover: description accuracy, missing workflow steps,
dead references, scripts that fail outside the author's cwd, unsafe
commands, and documentation that promises more than the workflow delivers.

## Behavioral tests

Write 2-3 realistic user prompts that should trigger the skill, covering
different phrasings and at least one edge case. For each prompt:

1. Run it without the skill in a fresh session or subagent when available.
2. Run it with the skill in an equally fresh context.
3. Compare both outputs with the user's definition of good: required
   artifacts, constraints, and failure handling — not just prose quality.
4. Revise the skill and repeat until the with-skill result is reliably
   better or the remaining limitation is stated.

If the environment cannot provide a fresh context, say so explicitly.
Perform a static walkthrough instead: map every instruction in the body to
a concrete action, check paths and commands from the user's project root,
and report that empirical comparison was not run.

## Trigger tests

Build a small set of positive and negative prompts before tuning the
description. Include near-misses that share vocabulary but should not
trigger the skill.

- Positives: direct requests, paraphrases that avoid the skill's name,
  requests with the user's language or domain vocabulary, and a workflow
  that should be converted into a reusable skill.
- Negatives: one-off domain questions, ordinary code edits, requests for a
  different artifact (for example a standalone README or slash command),
  and tasks that mention "skill" only incidentally.
- Near-misses: keep the phrase that causes ambiguity and state the expected
  decision; these are the most useful cases when rewriting trigger text.

In the skill-forge source repository, use the versioned cases in
`evals/skill-forge-trigger.md`. For another skill or an installed copy,
create an equivalent set next to the skill's development files. Run each
case in a fresh agent session when available and record whether the skill
was selected. Do not claim trigger quality from the validator's keyword
heuristic alone.

## Iteration record

When revising, keep a short record of prompt, observed failure, change
made, and rerun result. This prevents repeated edits from fixing one case
while silently breaking another.
