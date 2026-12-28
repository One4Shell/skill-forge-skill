#!/usr/bin/env python3
"""package_skill.py — package a skill directory into a distributable archive.

Usage:
    python3 package_skill.py <path-to-skill-dir> [--out <output.zip>]
                             [--allow-invalid] [--force]

The skill is validated before packaging; errors block archive creation unless
--allow-invalid is passed. The archive contains the skill's directory tree
(SKILL.md plus scripts/, references/, assets/), rooted at the skill's own
folder name. Junk files (caches, VCS data, OS metadata), symlinks, and likely
secret files are excluded; skipped entries are reported on stderr.
"""
from __future__ import annotations

import argparse
import fnmatch
import importlib.util
import os
import sys
import tempfile
import zipfile
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}
SKIP_NAMES = {".gitkeep", ".DS_Store"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
SECRET_PATTERNS = (".env", ".env.*", "*.pem", "*.key", "id_rsa*")
SECRET_EXAMPLES = {".env.example", ".env.sample", ".env.template"}


def _is_secret(name: str) -> bool:
    lowered = name.lower()
    if lowered in SECRET_EXAMPLES:
        return False
    return any(
        fnmatch.fnmatch(lowered, pattern)
        for pattern in SECRET_PATTERNS
    )


def _load_validator():
    """Load validate.py from this script's directory without sys.path hacks."""
    validate_path = Path(__file__).with_name("validate.py")
    spec = importlib.util.spec_from_file_location(
        "_skill_forge_validate", validate_path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load validator from {validate_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_skill


def _error(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("skill_dir", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument(
        "--allow-invalid",
        action="store_true",
        help="package even if validation reports errors (work-in-progress archive)",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="overwrite the output archive if it already exists",
    )
    args = ap.parse_args(argv)

    skill_dir = args.skill_dir.resolve()
    if not (skill_dir / "SKILL.md").exists():
        return _error(f"{skill_dir} has no SKILL.md")

    validate_skill = _load_validator()
    errors, _warnings = validate_skill(skill_dir)
    if errors and not args.allow_invalid:
        print("Error: skill validation failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(
            "Fix the errors or pass --allow-invalid for a work-in-progress archive.",
            file=sys.stderr,
        )
        return 1

    out_path = (args.out or skill_dir.parent / f"{skill_dir.name}.skill").resolve()

    try:
        out_path.relative_to(skill_dir)
    except ValueError:
        pass
    else:
        return _error("output archive must be outside the skill directory")

    if not out_path.parent.exists():
        return _error(f"output directory does not exist: {out_path.parent}")
    if out_path.exists() and out_path.is_dir():
        return _error(f"output path is a directory: {out_path}")
    if out_path.exists() and not args.force:
        return _error(f"output already exists (pass --force to overwrite): {out_path}")

    entries: list[tuple[Path, str]] = []
    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        current = Path(dirpath)
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            directory = current / dirname
            rel = directory.relative_to(skill_dir).as_posix()
            if dirname in SKIP_DIRS:
                continue
            if directory.is_symlink():
                print(f"Skipping symlink directory: {rel}", file=sys.stderr)
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            f = current / filename
            rel = f.relative_to(skill_dir)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            if f.is_symlink():
                print(f"Skipping symlink: {rel.as_posix()}", file=sys.stderr)
                continue
            if filename in SKIP_NAMES or f.suffix in SKIP_SUFFIXES:
                continue
            if _is_secret(filename):
                print(
                    f"Skipping possible secret: {rel.as_posix()}",
                    file=sys.stderr,
                )
                continue
            entries.append((f, (Path(skill_dir.name) / rel).as_posix()))

    tmp_path: Path | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=".package-", suffix=".tmp", dir=out_path.parent
        )
        os.close(fd)
        tmp_path = Path(tmp_name)
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for source, arcname in entries:
                zf.write(source, arcname)
        os.replace(tmp_path, out_path)
        tmp_path = None
    except OSError as exc:
        return _error(f"could not write archive: {exc}")
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)

    print(f"Wrote {out_path} ({len(entries)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
