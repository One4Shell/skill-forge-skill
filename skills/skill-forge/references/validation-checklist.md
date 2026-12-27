# Validation Checklist

Run `scripts/validate.py` first for the mechanical checks, then walk this
list by hand — these are judgment calls a linter can't make.

## Frontmatter

- [ ] `name` matches the directory name exactly
- [ ] `description` is valid YAML — single-quoted or a `>-` block scalar if
      it contains `: `, `#`, or quote characters (unquoted values cause
      "mapping values are not allowed in this context" at load time)
- [ ] `description` states both *what* the skill does and *when* to use it
- [ ] `description` includes realistic trigger phrasing a user might
      actually type — not just formal terminology
- [ ] `description` is not so broad it would fire on unrelated requests
- [ ] `description` is not so narrow it would fail to fire on reasonable
      paraphrases of the intended use case

## Body

- [ ] Instructions are imperative and ordered, not descriptive prose
- [ ] Under ~500 lines; if longer, detail has been moved to `references/`
      with clear pointers left behind
- [ ] Every file in `scripts/`, `references/`, `assets/` is referenced
      somewhere in the body — nothing bundled is orphaned
- [ ] Every file referenced from the body actually exists at that path
- [ ] Assumptions about the environment (installed tools, expected file
      layout) are stated explicitly, not implied
- [ ] Edge cases the user described in the interview are actually handled,
      not just the happy path

## Structure

- [ ] `scripts/` is used for deterministic/fiddly/repetitive steps, not as
      a dumping ground for logic that would work fine as prose
- [ ] `references/` files each have a single clear purpose; if two files
      overlap heavily, consider merging
- [ ] For multi-variant skills (multiple frameworks/platforms), the body
      makes selection unambiguous — the agent should never have to guess
      which reference file to read
- [ ] Reference files over ~300 lines have a table of contents

## Testing

- [ ] Draft 2-3 realistic test prompts covering different phrasings of the
      intended trigger
- [ ] Walk through the skill's instructions yourself against at least one
      test prompt, end to end, and check the output matches what the user
      described as "good"
- [ ] For skills with subjective output (writing style, creative work),
      confirm with the user rather than assuming your own judgment matches
      theirs
- [ ] For skills with objectively verifiable output (file transforms, code
      generation, fixed workflows), define what "correct" means concretely
      enough to check it

## Before shipping / packaging

- [ ] `scripts/validate.py <skill-dir>` passes with no errors; review the
      warnings, or run with `--strict` to make them blocking
- [ ] No leftover TODO placeholders from scaffolding
- [ ] No hardcoded paths specific to the author's machine
- [ ] License/attribution fields set if the skill will be distributed
      outside its original project
- [ ] If shipping as its own repo: `README.md` and `install.sh` are present
      and the install instructions have actually been tried once
