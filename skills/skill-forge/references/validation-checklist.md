# Validation Checklist

Run `scripts/validate.py` first for mechanical checks: frontmatter, TODOs in
bundled text files, local links and orphans, `.env` files and high-confidence
secrets, and every symlink. Use `--strict` to turn warnings into failures.
Then review this
list by hand. These are judgment calls a linter cannot reliably make.

## Triggering

- [ ] `description` states both *what* the skill does and *when* to use it
- [ ] It includes realistic trigger phrasing a user might actually type,
      not only formal terminology
- [ ] It is not so broad that it fires on unrelated requests
- [ ] It is not so narrow that it misses reasonable paraphrases
- [ ] The skill does not trigger for one-off domain questions or unrelated
      code edits

## Review and body behavior

- [ ] For an existing skill, every file was read before any edit and findings
      were reported with severity and evidence
- [ ] The original name and directory were preserved unless a rename was
      requested
- [ ] The workflow covers the full promise in the description, including
      review, testing, and iteration when those are advertised
- [ ] Bundled paths are relative to the directory containing `SKILL.md`, and
      examples work from the user's project root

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

## Security

- [ ] No secrets, tokens, credentials, private keys, or personal machine
      paths are present in the skill or its assets
- [ ] No script downloads and executes code without telling the user
- [ ] Behavior matches the description; destructive, privileged, or
      data-collecting actions are explicit and confirmed
- [ ] Third-party scripts were read before execution

## Testing

- [ ] Draft 2-3 realistic prompts covering different phrasings of the
      intended trigger
- [ ] Run each prompt with and without the skill in a fresh context when
      available, and compare with the user's definition of good
- [ ] Build positive, negative, and near-miss trigger cases, not only
      keyword matches
- [ ] Walk through the instructions against at least one prompt end to end
      if empirical runs are unavailable, and state that limitation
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
