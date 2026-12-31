#!/usr/bin/env python3
"""Validate eval case definitions and recorded results without judging prose."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"


def fail(message: str) -> None:
    print(f"eval error: {message}", file=sys.stderr)


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"{path.relative_to(ROOT)}: {exc}")
        return None


def main() -> int:
    cases: dict[str, tuple[Path, dict]] = {}
    for case_file in sorted((EVALS / "cases").glob("*/case.json")):
        data = load_json(case_file)
        if not isinstance(data, dict):
            continue
        cid = data.get("id")
        if not isinstance(cid, str) or cid != case_file.parent.name:
            fail(f"{case_file.relative_to(ROOT)}: id must match directory name")
            continue
        if not isinstance(data.get("prompt"), str) or not data["prompt"].strip():
            fail(f"{case_file.relative_to(ROOT)}: missing prompt")
        if not (case_file.parent / str(data.get("fixture", ""))).is_dir():
            fail(f"{case_file.relative_to(ROOT)}: missing fixture directory")
        criteria = data.get("criteria")
        if not isinstance(criteria, list) or not criteria:
            fail(f"{case_file.relative_to(ROOT)}: criteria must be a non-empty list")
            continue
        ids = [c.get("id") for c in criteria if isinstance(c, dict)]
        if len(ids) != len(criteria) or len(set(ids)) != len(ids):
            fail(f"{case_file.relative_to(ROOT)}: criteria ids must be unique")
        cases[cid] = (case_file.parent, data)

    if len(cases) < 3:
        fail("need at least 3 eval cases")

    for result_file in sorted((EVALS / "results").glob("*/result.json")):
        data = load_json(result_file)
        if not isinstance(data, dict):
            continue
        cid = data.get("case")
        if cid not in cases:
            fail(f"{result_file.relative_to(ROOT)}: unknown case {cid!r}")
            continue
        criteria_ids = {c["id"] for c in cases[cid][1]["criteria"]}
        for arm in ("with_skill", "without_skill"):
            run = data.get("runs", {}).get(arm)
            if not isinstance(run, dict):
                fail(f"{result_file.relative_to(ROOT)}: missing {arm} run")
                continue
            if set(run.get("scores", {})) != criteria_ids:
                fail(f"{result_file.relative_to(ROOT)}: {arm} scores must cover every criterion")
            response = result_file.parent / str(run.get("response_file", ""))
            if not response.is_file() or not response.read_text(encoding="utf-8").strip():
                fail(f"{result_file.relative_to(ROOT)}: missing {arm} response file")

    if not any(True for _ in (EVALS / "results").glob("*/result.json")):
        print("eval cases OK; no recorded results yet")
    else:
        print("eval cases and recorded results OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
