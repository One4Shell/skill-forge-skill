#!/usr/bin/env bash
# install.sh -- installs the skill-forge skill into a project without requiring npm.
#
# Usage:
#   ./install.sh [--dir <path>] [--path <path>] [--claude] [--force] [--prune]
#   curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash -s -- --claude
set -euo pipefail

REPO_SLUG="${SKILL_FORGE_REPO:-One4Shell/skill-forge-skill}"
REPO_REF="${SKILL_FORGE_REF:-}"
if [[ -z "$REPO_REF" ]]; then
  REPO_REF="${SKILL_FORGE_BRANCH:-main}"
fi

TARGET_DIR="$(pwd)"
INSTALL_PATH=".agents/skills/skill-forge"
FORCE=0
PRUNE=0
ADOPT=0

usage() {
  cat <<'EOF'
Usage: install.sh [options]

Options:
  --dir <path>     Project root to install into (default: current directory)
  --path <path>    Custom install path, relative to --dir
                    (default: .agents/skills/skill-forge)
  --claude         Shorthand for --path .claude/skills/skill-forge
  --ref <ref>      Branch, tag, or full ref to fetch (default: main)
  --force          Overwrite existing files (default: skip files that already exist)
  --prune          With --force, delete unmodified owned files absent from the source
  --adopt          Record matching installed files as owned; does not write or delete files
  -h, --help       Show this help

Prune only deletes files listed in the install manifest whose content is
unchanged. Unlisted, modified, and symlinked files are never deleted.
EOF
}

require_value() {
  local option="$1"
  if [[ $# -lt 2 ]]; then
    echo "Error: ${option} requires a value" >&2
    usage >&2
    exit 1
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) require_value "$@"; TARGET_DIR="$2"; shift 2 ;;
    --path) require_value "$@"; INSTALL_PATH="$2"; shift 2 ;;
    --claude) INSTALL_PATH=".claude/skills/skill-forge"; shift ;;
    --ref) require_value "$@"; REPO_REF="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    --prune) PRUNE=1; shift ;;
    --adopt) ADOPT=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ $PRUNE -eq 1 && $FORCE -eq 0 ]]; then
  echo "Error: --prune requires --force" >&2
  exit 1
fi
if [[ $ADOPT -eq 1 && ( $FORCE -eq 1 || $PRUNE -eq 1 ) ]]; then
  echo "Error: --adopt cannot be combined with --force or --prune" >&2
  exit 1
fi

if [[ -z "$REPO_REF" || "$REPO_REF" = /* || "$REPO_REF" = */ || "$REPO_REF" == *".."* || "$REPO_REF" == *"//"* ]] \
  || [[ ! "$REPO_REF" =~ ^[A-Za-z0-9._/-]+$ ]]; then
  echo "Error: invalid ref: $REPO_REF" >&2
  exit 1
fi

if [[ ! "$REPO_SLUG" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]]; then
  echo "Error: invalid repository slug: $REPO_SLUG" >&2
  exit 1
fi

if [[ -z "$INSTALL_PATH" || "$INSTALL_PATH" = /* || "/$INSTALL_PATH/" == *"/../"* ]]; then
  echo "Error: --path must be a non-empty path relative to --dir" >&2
  exit 1
fi

DEST="${TARGET_DIR%/}/${INSTALL_PATH}"
if [[ -L "$DEST" ]]; then
  echo "Error: destination must not be a symlink: $DEST" >&2
  exit 1
fi
if [[ "$DEST" == "/" || "$DEST" == "${HOME:-}" ]]; then
  echo "Error: refusing to install into $DEST" >&2
  exit 1
fi

run_installer() {
  local mode="$1" src="$2" dst="$3"
  python3 - "$mode" "$src" "$dst" "$FORCE" "$PRUNE" "skill-forge" <<'PY'
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

mode, src_arg, dst_arg, force_arg, prune_arg, skill_name = sys.argv[1:7]
src = Path(src_arg)
dst = Path(dst_arg)
force = force_arg == "1"
prune = prune_arg == "1"
MANIFEST = ".skill-install-manifest.json"


class InstallError(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(rel: object) -> str:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        raise InstallError("invalid path in manifest")
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise InstallError("invalid path in manifest")
    return rel


def reject_symlink_components(root: Path, target: Path) -> None:
    try:
        rel = target.relative_to(root)
    except ValueError:
        raise InstallError(f"path escapes destination: {target}")
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise InstallError(f"destination path contains a symlink: {cur}")


def load_manifest() -> dict[str, str] | None:
    path = dst / MANIFEST
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink() or not path.is_file():
        raise InstallError(f"invalid install manifest: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InstallError(f"invalid install manifest: {path}: {exc}")
    if not isinstance(data, dict) or data.get("format") != 1:
        raise InstallError(f"unsupported install manifest: {path}")
    if data.get("skill") != skill_name:
        raise InstallError(
            f"install manifest belongs to {data.get('skill')!r}, not {skill_name!r}"
        )
    raw_files = data.get("files")
    if not isinstance(raw_files, dict):
        raise InstallError(f"invalid files map in install manifest: {path}")
    files: dict[str, str] = {}
    for rel, digest in raw_files.items():
        rel = safe_rel(rel)
        if rel == MANIFEST:
            raise InstallError("install manifest cannot list itself")
        if not isinstance(digest, str) or len(digest) != 64:
            raise InstallError(f"invalid hash in install manifest for {rel}")
        files[rel] = digest
    return files


def write_manifest(files: dict[str, str]) -> None:
    data = {"format": 1, "skill": skill_name, "files": dict(sorted(files.items()))}
    fd, tmp_name = tempfile.mkstemp(prefix=".skill-install-", dir=dst)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
    os.replace(tmp_name, dst / MANIFEST)


def source_files() -> list[Path]:
    if not (src / "SKILL.md").is_file():
        raise InstallError(f"source does not contain SKILL.md: {src}")
    found: list[Path] = []
    for file in sorted(src.rglob("*")):
        if file.is_symlink() or not file.is_file():
            continue
        rel = file.relative_to(src)
        if rel.as_posix() == MANIFEST:
            continue
        found.append(file)
    return found


def install() -> None:
    old = load_manifest()
    if prune and old is None:
        raise InstallError(
            "--prune requires an install manifest; run --adopt for an existing install"
        )
    files = source_files()
    dst.mkdir(parents=True, exist_ok=True)
    reject_symlink_components(dst, dst)
    new_owned: dict[str, str] = dict(old or {})

    for file in files:
        rel = file.relative_to(src).as_posix()
        out = dst / rel
        reject_symlink_components(dst, out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() or out.is_symlink():
            if not force:
                print(f"skip (exists): {rel}")
                continue
            if out.is_dir() and not out.is_symlink():
                raise InstallError(f"cannot overwrite directory with file: {out}")
            out.unlink()
        out.write_bytes(file.read_bytes())
        new_owned[rel] = sha256(out)
        print(f"install: {rel}")

    if prune and old is not None:
        source_rels = {file.relative_to(src).as_posix() for file in files}
        for rel in sorted(set(old) - source_rels):
            out = dst / rel
            try:
                safe_rel(rel)
                reject_symlink_components(dst, out)
            except InstallError as exc:
                print(f"keep ({exc}): {rel}", file=sys.stderr)
                new_owned.pop(rel, None)
                continue
            if out.is_symlink() or not out.is_file():
                print(f"keep (not a regular file): {rel}", file=sys.stderr)
                new_owned.pop(rel, None)
                continue
            if sha256(out) != old[rel]:
                print(f"keep (modified): {rel}", file=sys.stderr)
                new_owned.pop(rel, None)
                continue
            out.unlink()
            new_owned.pop(rel, None)
            print(f"prune: {rel}")
            parent = out.parent
            while parent != dst:
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent

    # Ownership only covers files that are still present and match the recorded hash.
    final: dict[str, str] = {}
    for rel, digest in new_owned.items():
        out = dst / rel
        if out.is_symlink() or not out.is_file():
            continue
        if sha256(out) == digest:
            final[rel] = digest
    write_manifest(final)


def adopt() -> None:
    if (dst / MANIFEST).exists() or (dst / MANIFEST).is_symlink():
        raise InstallError(f"install manifest already exists: {dst / MANIFEST}")
    if not dst.is_dir() or dst.is_symlink():
        raise InstallError(f"destination is not a directory: {dst}")
    files = source_files()
    matched: dict[str, str] = {}
    for file in files:
        rel = file.relative_to(src).as_posix()
        out = dst / rel
        reject_symlink_components(dst, out)
        if out.is_symlink() or not out.is_file():
            continue
        digest = sha256(out)
        if digest == sha256(file):
            matched[rel] = digest
    if "SKILL.md" not in matched:
        raise InstallError("destination SKILL.md is missing or differs from the source")
    write_manifest(matched)
    print(f"adopted {len(matched)} matching file(s) in {dst}")


try:
    if mode == "adopt":
        adopt()
    else:
        install()
except InstallError as exc:
    print(f"Error: {exc}", file=sys.stderr)
    sys.exit(1)
PY
}

LOCAL_SRC=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
  LOCAL_SRC="${SCRIPT_DIR}/skills/skill-forge"
fi

if [[ -n "$LOCAL_SRC" && -d "$LOCAL_SRC" ]]; then
  SRC="$LOCAL_SRC"
else
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "Fetching ${REPO_SLUG}@${REPO_REF}..."
  curl -fsSL "https://codeload.github.com/${REPO_SLUG}/tar.gz/${REPO_REF}" \
    -o "$TMP/skill-forge.tar.gz"
  mkdir -p "$TMP/repo"
  tar -xzf "$TMP/skill-forge.tar.gz" -C "$TMP/repo" --strip-components=1
  SRC="$TMP/repo/skills/skill-forge"
fi

if [[ $ADOPT -eq 1 ]]; then
  run_installer adopt "$SRC" "$DEST"
else
  run_installer install "$SRC" "$DEST"
fi

echo
if [[ $ADOPT -eq 1 ]]; then
  echo "skill-forge adopted at: $DEST"
else
  echo "skill-forge installed to: $DEST"
fi
