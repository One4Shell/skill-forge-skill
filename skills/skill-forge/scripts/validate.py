#!/usr/bin/env python3
"""validate.py — lint a skill directory's SKILL.md frontmatter and structure.

Usage:
    python3 validate.py <path-to-skill-dir>

Exits non-zero if any error-level check fails. Warnings do not affect the
exit code but are printed for the author to consider.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_DESCRIPTION_CHARS = 1024   # generous upper bound before agents may truncate
MAX_BODY_LINES = 500
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.DOTALL)


def parse_frontmatter(text: str):
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, text
    raw_fm, body = m.group(1), m.group(2)
    fields = {}
    for line in raw_fm.splitlines():
        line = line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields, body


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1

    skill_dir = Path(sys.argv[1]).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        errors.append(f"Missing SKILL.md at {skill_md}")
        _report(errors, warnings)
        return 1

    text = skill_md.read_text(encoding="utf-8")
    fields, body = parse_frontmatter(text)

    if fields is None:
        errors.append("SKILL.md has no valid '---' YAML frontmatter block")
        fields = {}
        body = text

    name = fields.get("name", "")
    description = fields.get("description", "")

    if not name:
        errors.append("frontmatter is missing 'name'")
    elif name != skill_dir.name:
        errors.append(
            f"frontmatter name '{name}' does not match directory name '{skill_dir.name}'"
        )
    elif not NAME_RE.match(name):
        warnings.append(
            f"name '{name}' is not lowercase-hyphenated (expected pattern like 'my-skill')"
        )

    if not description:
        errors.append("frontmatter is missing 'description'")
    else:
        if len(description) > MAX_DESCRIPTION_CHARS:
            warnings.append(
                f"description is {len(description)} chars, over the "
                f"{MAX_DESCRIPTION_CHARS}-char soft limit — some agents may truncate it"
            )
        if "use when" not in description.lower() and "use this" not in description.lower():
            warnings.append(
                "description doesn't obviously state *when* to trigger the skill — "
                "consider adding explicit trigger phrasing"
            )

    body_lines = [l for l in body.splitlines() if l.strip()]
    if len(body_lines) > MAX_BODY_LINES:
        warnings.append(
            f"SKILL.md body is ~{len(body_lines)} non-blank lines, over the "
            f"{MAX_BODY_LINES}-line guideline — consider moving detail into references/"
        )

    # Check that every relative path mentioned in the body actually exists.
    referenced = set(re.findall(r"[\w./-]+\.(?:md|py|sh|json|txt)", body))
    for ref in sorted(referenced):
        if ref.startswith(("http://", "https://")):
            continue
        candidate = skill_dir / ref
        if not candidate.exists():
            warnings.append(f"body references '{ref}' but no such file exists under {skill_dir}")

    # Check bundled scripts/references are each mentioned somewhere in the body.
    for subdir in ("scripts", "references", "assets"):
        d = skill_dir / subdir
        if not d.exists():
            continue
        for f in sorted(d.rglob("*")):
            if f.is_file() and f.name != ".gitkeep":
                rel = f.relative_to(skill_dir).as_posix()
                if rel not in body and f.name not in body:
                    warnings.append(f"{rel} exists but is never referenced from SKILL.md body")

    _report(errors, warnings)
    return 1 if errors else 0


def _report(errors: list[str], warnings: list[str]) -> None:
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    if not errors and not warnings:
        print("OK — no issues found.")
    elif not errors:
        print("\nNo blocking errors, but review the warnings above.")


if __name__ == "__main__":
    raise SystemExit(main())
