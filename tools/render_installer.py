#!/usr/bin/env python3
"""Render the repository-root install.sh from the bundled template."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "skills" / "skill-forge" / "assets" / "repo-template" / "install.sh.tmpl"
OUTPUT = ROOT / "install.sh"

VALUES = {
    "SKILL_NAME": "skill-forge",
    "OWNER_REPO": "One4Shell/skill-forge-skill",
    "ENV_PREFIX": "SKILL_FORGE",
}


def render() -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    for key, value in VALUES.items():
        text = text.replace("{{" + key + "}}", value)
    if "{{" in text or "}}" in text:
        raise SystemExit("unresolved placeholder in installer template")
    return text


def main() -> int:
    OUTPUT.write_text(render(), encoding="utf-8")
    OUTPUT.chmod(0o755)
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
