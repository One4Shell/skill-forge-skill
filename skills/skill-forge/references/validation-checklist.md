# Validation Checklist

Run `scripts/validate.py` first for mechanical checks, then review this
list by hand. These are judgment calls a linter cannot reliably make.

## Triggering

- [ ] `description` states both *what* the skill does and *when* to use it
- [ ] It includes realistic trigger phrasing a user might actually type,
      not only formal terminology
- [ ] It is not so broad that it fires on unrelated requests
- [ ] It is not so narrow that it misses reasonable paraphrases
- [ ] The skill does not trigger for one-off domain questions or unrelated
      code edits

## Body and behavior

- [ ] Instructions are imperative and ordered, not descriptive prose
- [ ] Environment assumptions (installed tools, expected layout) are stated
      explicitly
- [ ] Edge cases from the user's request are handled, not just the happy
      path
- [ ] The agent can tell where it is in any iterative loop (draft, test,
      revise) and what to report when blocked

## Structure

- [ ] `scripts/` is used for deterministic, fiddly, or repetitive steps,
      not as a dumping ground for logic that works fine as prose
- [ ] Each `references/` file has one clear purpose; overlapping files
      should be merged or separated
- [ ] For multi-variant skills, the body makes reference selection
      unambiguous
- [ ] Reference files over roughly 300 lines have a table of contents

## Testing

- [ ] Draft 2-3 realistic prompts covering different phrasings of the
      intended trigger
- [ ] Walk through the instructions against at least one prompt end to end
      and compare the result with what the user called "good"
- [ ] For subjective output, confirm style expectations with the user
      instead of assuming your judgment matches theirs
- [ ] For objectively verifiable output, define concrete acceptance
      criteria and check them

## Before publishing

- [ ] No leftover TODO placeholders or machine-specific hardcoded paths
- [ ] License and attribution match how the skill will be distributed
- [ ] Dependencies beyond files copied by the installer are documented in
      `README.md` or `compatibility`
- [ ] For a generated repo, `README.md`, `install.sh`, and the actual
      installation have been tried once
- [ ] For local mode, skills do not reference files the local layout does
      not create
