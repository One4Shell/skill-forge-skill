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
  --prune          With --force, delete installed files absent from the source
  -h, --help       Show this help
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
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ $PRUNE -eq 1 && $FORCE -eq 0 ]]; then
  echo "Error: --prune requires --force" >&2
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

ensure_no_symlink_components() {
  local root="$1" target="$2"
  local rel="${target#"$root"/}"
  local -a parts
  IFS='/' read -r -a parts <<< "$rel"
  local cur="$root" part
  for part in "${parts[@]}"; do
    [[ -n "$part" && "$part" != "." ]] || continue
    cur="$cur/$part"
    if [[ -L "$cur" ]]; then
      echo "Error: destination path contains a symlink: $cur" >&2
      exit 1
    fi
  done
}

copy_tree() {
  local src="$1" dst="$2"
  if [[ ! -f "$src/SKILL.md" ]]; then
    echo "Error: source does not contain SKILL.md: $src" >&2
    exit 1
  fi
  mkdir -p "$dst"
  while IFS= read -r -d '' file; do
    local rel="${file#"$src"/}"
    local out="$dst/$rel"
    local parent
    parent="$(dirname "$out")"
    ensure_no_symlink_components "$dst" "$parent"
    mkdir -p "$parent"
    if [[ -e "$out" || -L "$out" ]]; then
      if [[ $FORCE -eq 0 ]]; then
        echo "skip (exists): $rel"
        continue
      fi
      if [[ -d "$out" && ! -L "$out" ]]; then
        echo "Error: cannot overwrite directory with file: $out" >&2
        exit 1
      fi
      rm -f -- "$out"
    fi
    cp -- "$file" "$out"
    echo "install: $rel"
  done < <(find "$src" -type f -print0)
}

prune_tree() {
  local src="$1" dst="$2"
  while IFS= read -r -d '' file; do
    local rel="${file#"$dst"/}"
    if [[ ! -e "$src/$rel" && ! -L "$src/$rel" ]]; then
      rm -f -- "$file"
      echo "prune: $rel"
    fi
  done < <(find "$dst" \( -type f -o -type l \) -print0)
  find "$dst" -depth -mindepth 1 -type d -empty -delete
}

LOCAL_SRC=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
  LOCAL_SRC="${SCRIPT_DIR}/skills/skill-forge"
fi

if [[ -n "$LOCAL_SRC" && -d "$LOCAL_SRC" ]]; then
  # Running from a local checkout -- no network needed.
  copy_tree "$LOCAL_SRC" "$DEST"
else
  # Running via curl | bash -- fetch a tarball of just this subtree.
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "Fetching ${REPO_SLUG}@${REPO_REF}..."
  curl -fsSL "https://codeload.github.com/${REPO_SLUG}/tar.gz/${REPO_REF}" \
    -o "$TMP/skill-forge.tar.gz"
  mkdir -p "$TMP/repo"
  tar -xzf "$TMP/skill-forge.tar.gz" -C "$TMP/repo" --strip-components=1
  copy_tree "$TMP/repo/skills/skill-forge" "$DEST"
fi

if [[ $PRUNE -eq 1 ]]; then
  if [[ -n "$LOCAL_SRC" && -d "$LOCAL_SRC" ]]; then
    prune_tree "$LOCAL_SRC" "$DEST"
  else
    prune_tree "$TMP/repo/skills/skill-forge" "$DEST"
  fi
fi

echo
echo "skill-forge installed to: $DEST"
