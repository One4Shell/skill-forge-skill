#!/usr/bin/env python3
"""Run trigger cases through an adapter that reports structured selections.

Adapter contract: an executable invoked with no arguments and these environment
variables: EVAL_PROMPT, EVAL_WORKDIR, EVAL_SKILL_DIR (empty for the baseline),
EVAL_SKILL_NAME. It must exit 0 and print one JSON object:
{"selected_skills": ["..."], "inconclusive": false}.
Anything else is recorded as inconclusive, never guessed from prose.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "skill-forge-trigger.md"


def load_cases(path: Path = CASES) -> list[dict]:
    sections: list[tuple[str, bool]] = []
    cases: list[dict] = []
    current: str | None = None
    expected: bool | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        low = line.lower()
        if low.startswith("## positive"):
            current, expected = "positive", True
        elif low.startswith("## negative"):
            current, expected = "negative", False
        elif low.startswith("## near-miss"):
            current, expected = "near-miss", False
        elif low.startswith("## "):
            current, expected = None, None
        elif current and expected is not None:
            match = re.match(r'^\s*(?:\d+\.|-)\s+"(.+)"', line)
            if match:
                cases.append({
                    "id": f"{current}-{len([c for c in cases if c['kind'] == current]) + 1}",
                    "kind": current,
                    "prompt": match.group(1),
                    "expected": expected,
                })
    return cases


def split_cases(cases: list[dict]) -> tuple[list[dict], list[dict]]:
    """Deterministic small-sample split: alternating cases per kind."""
    dev, holdout = [], []
    seen: dict[str, int] = {}
    for case in cases:
        index = seen.get(case["kind"], 0)
        seen[case["kind"]] = index + 1
        (holdout if index % 2 else dev).append(case)
    return dev, holdout


def invoke(adapter: str, prompt: str, skill_dir: str, name: str) -> dict:
    command = shlex.split(adapter)
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        env = os.environ.copy()
        env.update({
            "EVAL_PROMPT": prompt,
            "EVAL_WORKDIR": str(workdir),
            "EVAL_SKILL_DIR": skill_dir,
            "EVAL_SKILL_NAME": name,
        })
        try:
            result = subprocess.run(
                command, cwd=workdir, env=env, text=True,
                capture_output=True, timeout=180, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"inconclusive": True, "reason": str(exc)}
        if result.returncode != 0:
            return {"inconclusive": True, "reason": f"adapter exit {result.returncode}"}
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            return {"inconclusive": True, "reason": "adapter output was not JSON"}
        if not isinstance(data, dict) or not isinstance(data.get("selected_skills"), list):
            return {"inconclusive": True, "reason": "adapter JSON lacks selected_skills"}
        if not all(isinstance(x, str) for x in data["selected_skills"]):
            return {"inconclusive": True, "reason": "selected_skills is not a list of strings"}
        data.setdefault("inconclusive", False)
        return data


def score(case: dict, result: dict) -> dict:
    if result.get("inconclusive"):
        return {"id": case["id"], "outcome": "inconclusive", "reason": result.get("reason", "")}
    selected = "skill-forge" in result["selected_skills"]
    correct = selected == case["expected"]
    return {"id": case["id"], "kind": case["kind"], "prompt": case["prompt"],
            "expected": case["expected"], "selected": selected,
            "outcome": "correct" if correct else "incorrect"}


def run_cases(adapter: str, cases: list[dict], skill_dir: str) -> list[dict]:
    return [score(c, invoke(adapter, c["prompt"], skill_dir, "skill-forge")) for c in cases]


def metrics(rows: list[dict]) -> dict:
    decided = [r for r in rows if r["outcome"] != "inconclusive"]
    positives = [r for r in decided if r["expected"]]
    negatives = [r for r in decided if not r["expected"]]
    return {
        "correct": sum(r["outcome"] == "correct" for r in decided),
        "incorrect": sum(r["outcome"] == "incorrect" for r in decided),
        "inconclusive": len(rows) - len(decided),
        "false_negatives": sum(not r["selected"] for r in positives),
        "false_positives": sum(r["selected"] for r in negatives),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", required=True, help="adapter executable command")
    parser.add_argument("--skill-dir", type=Path, default=ROOT / "skills" / "skill-forge")
    parser.add_argument("--out", type=Path, help="write JSON results here")
    args = parser.parse_args(argv)
    cases = load_cases()
    if not cases:
        print("No trigger cases found", file=sys.stderr)
        return 1
    rows = run_cases(args.adapter, cases, str(args.skill_dir.resolve()))
    report = {"schema_version": 1, "cases": rows, "metrics": metrics(rows)}
    text = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0 if report["metrics"]["incorrect"] == 0 and report["metrics"]["inconclusive"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
