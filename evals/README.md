# Skill quality evals

These are manual, versioned comparisons for behavior quality. Trigger-only
cases for skill-forge itself live in `skill-forge-trigger.md`.

For each case under `cases/`, run the prompt in a fresh isolated copy of its
fixture twice: once with the skill installed and once without it. Use the same
agent, model, and settings for both runs, and do not carry conversation
history between them.

Record a result in `results/` using `results/schema.json`. Put the complete
responses in `with_skill.md` and `without_skill.md` beside the result JSON.
Score every criterion and list critical failures; do not average away failed
or inconclusive runs. Never commit credentials or private data.

Run `python3 tools/check_evals.py` to validate case definitions and any
recorded results. No result is better than an invented result: leave a case
unreported until both arms have actually been run.
