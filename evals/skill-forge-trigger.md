# Trigger cases for skill-forge

Run each prompt in a fresh agent session with skill-forge installed. Record
whether the agent selects the skill, then compare against the expected
decision. These cases test triggering only; behavioral quality is covered
by the prompts in the skill's review-and-testing reference.

## Positive cases (expected: select skill-forge)

1. "Turn this release checklist into a reusable skill for our team."
2. "Write a SKILL.md and scripts for a skill that audits SQL migrations."
3. "Review my skill and tell me what is wrong with its workflow."
4. "My skill is not triggering when users ask for release notes; improve the description."
5. "Validate this skill directory and package it as a shareable archive."
6. "Crea una skill per trasformare i verbali di riunione in decisioni e azioni."
7. "Migliora questa skill: il corpo è troppo lungo e gli script non sono documentati."
8. "Add a reference file and a helper script to the skill in ./skills/report-builder."

## Negative cases (expected: do not select skill-forge)

1. "Write a README for this Python package."
2. "Create a slash command for deploying the staging environment."
3. "What is progressive disclosure in documentation design?"
4. "Fix the failing test in src/auth/token.py."
5. "Summarize these meeting notes into action items."
6. "Optimize this SQL query and explain the new index."
7. "Package this library for PyPI."
8. "Review my pull request for security issues."

## Near-miss cases

These contain words associated with skill-forge but should not trigger it
unless the user is asking to create, review, validate, or package an Agent
Skill artifact.

- "Write a reusable checklist for onboarding engineers." — expected: no;
  the deliverable is a checklist, not a skill artifact.
- "The skill description on my resume is too long." — expected: no;
  "skill" refers to a person's profile.
- "Create a prompt template for code review." — expected: no unless the
  user asks for an Agent Skill bundle; a prompt template is not `SKILL.md`.
- "Add a slash command that creates skills." — expected: no for the slash
  command itself; trigger only if the user also asks to author the skill
  artifact.
