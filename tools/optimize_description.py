#!/usr/bin/env python3
"""Evaluate candidate trigger descriptions on a dev split and validate the winner on holdout.

Candidates are supplied as a JSON array of strings. Nothing is written to the
skill unless --write is passed, and a candidate that scores worse than the
current description on holdout is never written.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_trigger_evals as runner  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "skill-forge"
sys.path.insert(0, str(SKILL / "scripts"))
import validate  # noqa: E402


def with_description(skill_dir: Path, description: str, temp_root: Path) -> Path:
    dest = temp_root / "skill-forge"
    shutil.copytree(skill_dir, dest)
    path = dest / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        raise SystemExit("Error: SKILL.md has no frontmatter")
    block = m.group(1)
    lines = block.splitlines()
    out: list[str] = []
    i = 0
    replaced = False
    while i < len(lines):
        if lines[i].startswith("description:"):
            wrapped = "\n".join("  " + part for part in description.splitlines() or [""])
            out.append("description: >-\n" + wrapped)
            i += 1
            while i < len(lines) and (not lines[i] or lines[i][:1].isspace()):
                i += 1
            replaced = True
            continue
        out.append(lines[i])
        i += 1
    if not replaced:
        out.insert(0, "description: >-\n  " + description)
    path.write_text("---\n" + "\n".join(out) + "\n---\n" + text[m.end():], encoding="utf-8")
    return dest


def total(rows: list[dict]) -> tuple[int, int, int]:
    m = runner.metrics(rows)
    return m["correct"], m["incorrect"], m["inconclusive"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--candidates", type=Path, required=True,
                        help="JSON array of candidate description strings")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    candidates = json.loads(args.candidates.read_text(encoding="utf-8"))
    if not isinstance(candidates, list) or not candidates or not all(isinstance(x, str) for x in candidates):
        raise SystemExit("Error: --candidates must be a non-empty JSON array of strings")
    for candidate in candidates:
        if not candidate.strip() or len(candidate) > 1024:
            raise SystemExit("Error: candidate descriptions must be non-empty and <= 1024 chars")

    dev, holdout = runner.split_cases(runner.load_cases())
    original = SKILL / "SKILL.md"
    original_text = original.read_text(encoding="utf-8")
    original_description = ""
    fields, _ = validate.parse_frontmatter(original_text)
    original_description = fields.get("description", "")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        base_dir = with_description(SKILL, original_description, tmp_root / "base") if original_description else SKILL
        base_dev = runner.run_cases(args.adapter, dev, str(base_dir))
        scored = []
        for index, candidate in enumerate(candidates):
            cdir = with_description(SKILL, candidate.strip(), tmp_root / f"candidate-{index}")
            rows = runner.run_cases(args.adapter, dev, str(cdir))
            correct, incorrect, inconclusive = total(rows)
            scored.append((correct - incorrect, -inconclusive, index, candidate.strip(), rows, cdir))
        scored.sort(reverse=True, key=lambda x: (x[0], x[1], -x[2]))
        best = scored[0]
        winner_holdout = runner.run_cases(args.adapter, holdout, str(best[5]))
        base_holdout = runner.run_cases(args.adapter, holdout, str(base_dir))
        winner_score, base_score = total(winner_holdout), total(base_holdout)
        report = {
            "dev": {
                "current": {"metrics": runner.metrics(base_dev)},
                "candidates": [
                    {"description": item[3], "metrics": runner.metrics(item[4])}
                    for item in scored
                ],
            },
            "holdout": {
                "current": {"description": original_description, "metrics": runner.metrics(base_holdout)},
                "winner": {"description": best[3], "metrics": runner.metrics(winner_holdout)},
            },
            "uncertainty": "small sample; these counts are not a statistical guarantee",
            "recommendation": best[3],
        }
        print(json.dumps(report, indent=2))
        if args.write:
            if winner_score[0] - winner_score[1] < base_score[0] - base_score[1]:
                print("Not writing: winner does not improve holdout score.", file=sys.stderr)
                return 1
            updated = with_description(SKILL, best[3], tmp_root / "write")
            original.write_text((updated / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
            print("Wrote recommended description to SKILL.md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
