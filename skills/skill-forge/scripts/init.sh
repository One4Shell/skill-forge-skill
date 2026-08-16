#!/usr/bin/env bash
# init.sh -- scaffold a new Agent Skill.
#
# By default this generates a full, independently-installable REPO for the
# skill -- LICENSE, README.md, install.sh, and skills/<name>/{SKILL.md,
# scripts/,references/,assets/} -- mirroring the layout used by
# https://github.com/One4Shell/llm-wiki-skill, so the result is installable
# via `npx skills add <repo-url> --skill <name>` or its own install.sh the
# moment it's pushed to GitHub, with no restructuring needed.
#
# Use --bare if you only want the skill folder itself, e.g. to drop directly
# into an existing project's .agents/skills/ or .claude/skills/ without a
# standalone repo around it.
#
# Usage:
#   init.sh --name <skill-name> [--dir <parent-dir>] [--description "..."]
#           [--owner-repo <owner>/<repo>] [--bare]
set -euo pipefail

NAME=""
PARENT_DIR="."
DESCRIPTION="TODO: describe what this skill does and exactly when an agent should use it."
OWNER_REPO=""
BARE=0

usage() {
  cat <<'EOF'
Usage: init.sh --name <skill-name> [options]

Options:
  --name <name>            Skill identifier, lowercase-hyphenated (required)
  --dir <path>              Parent directory to create the repo/skill in (default: current directory)
  --description "<text>"    Initial description for the frontmatter (default: TODO placeholder)
  --owner-repo <owner/repo> GitHub "owner/repo" to bake into README.md / install.sh
                            (default: <your-org>/<name>-skill, fix it before publishing)
  --bare                    Only create the skill/ folder itself -- no LICENSE,
                            README.md, or install.sh. Use this when embedding
                            straight into an existing project's
                            .agents/skills/ or .claude/skills/ rather than
                            shipping the skill as its own repo.
  -h, --help                Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --dir) PARENT_DIR="$2"; shift 2 ;;
    --description) DESCRIPTION="$2"; shift 2 ;;
    --owner-repo) OWNER_REPO="$2"; shift 2 ;;
    --bare) BARE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ -z "$NAME" ]]; then
  echo "Error: --name is required" >&2
  usage
  exit 1
fi

if [[ ! "$NAME" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "Warning: '$NAME' isn't lowercase-hyphenated; agents expect that convention." >&2
fi

[[ -n "$OWNER_REPO" ]] || OWNER_REPO="<your-org>/${NAME}-skill"
ENV_PREFIX="$(echo "$NAME" | tr '[:lower:]-' '[:upper:]_')"
YEAR="$(date +%Y)"

# Where this script itself lives, so it can find the bundled templates
# regardless of the caller's current directory.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]:-$0}")" >/dev/null 2>&1 && pwd)"
TEMPLATE_DIR="${SCRIPT_DIR}/../assets/repo-template"

render_template() {
  # render_template <template-file> <out-file>
  sed \
    -e "s|{{SKILL_NAME}}|${NAME}|g" \
    -e "s|{{OWNER_REPO}}|${OWNER_REPO}|g" \
    -e "s|{{ENV_PREFIX}}|${ENV_PREFIX}|g" \
    -e "s|{{YEAR}}|${YEAR}|g" \
    -e "s|{{DESCRIPTION}}|${DESCRIPTION}|g" \
    "$1" > "$2"
}

yaml_single_quote() {
  # yaml_single_quote <string> — print <string> wrapped in single quotes,
  # YAML-safe. A value like "Use this when: X" breaks unquoted YAML
  # ("mapping values are not allowed in this context"), so always quote.
  printf "'%s'" "${1//\'/\'\'}"
}

write_skill_md() {
  # write_skill_md <path>
  QUOTED_DESCRIPTION="$(yaml_single_quote "$DESCRIPTION")"
  cat > "$1" <<EOF
---
name: ${NAME}
description: ${QUOTED_DESCRIPTION}
---

# ${NAME}

TODO: one or two sentences on what this skill is for.

## When to use this skill

TODO: bullet the specific phrasings/contexts that should trigger this skill.

## Workflow

TODO: numbered, imperative steps.

## Reference files

TODO: list files in references/ and when to read each one, or delete this
section if the skill has none.
EOF
}

if [[ $BARE -eq 1 ]]; then
  SKILL_DIR="${PARENT_DIR%/}/${NAME}"
  if [[ -e "$SKILL_DIR" ]]; then
    echo "Error: $SKILL_DIR already exists" >&2
    exit 1
  fi
  mkdir -p "$SKILL_DIR/scripts" "$SKILL_DIR/references" "$SKILL_DIR/assets"
  touch "$SKILL_DIR/scripts/.gitkeep" "$SKILL_DIR/references/.gitkeep" "$SKILL_DIR/assets/.gitkeep"
  write_skill_md "$SKILL_DIR/SKILL.md"

  echo "Created bare skill scaffold at: $SKILL_DIR"
  find "$SKILL_DIR" -type f | sort
  exit 0
fi

# --- Default: full installable repo, mirroring llm-wiki-skill's layout ---
REPO_DIR="${PARENT_DIR%/}/${NAME}-skill"
if [[ -e "$REPO_DIR" ]]; then
  echo "Error: $REPO_DIR already exists" >&2
  exit 1
fi

SKILL_DIR="${REPO_DIR}/skills/${NAME}"
mkdir -p "$SKILL_DIR/scripts" "$SKILL_DIR/references" "$SKILL_DIR/assets"
touch "$SKILL_DIR/scripts/.gitkeep" "$SKILL_DIR/references/.gitkeep" "$SKILL_DIR/assets/.gitkeep"
write_skill_md "$SKILL_DIR/SKILL.md"

render_template "${TEMPLATE_DIR}/README.md.tmpl" "${REPO_DIR}/README.md"
render_template "${TEMPLATE_DIR}/install.sh.tmpl" "${REPO_DIR}/install.sh"
render_template "${TEMPLATE_DIR}/LICENSE.tmpl" "${REPO_DIR}/LICENSE"
chmod +x "${REPO_DIR}/install.sh"

echo "Created installable skill repo at: $REPO_DIR"
echo
find "$REPO_DIR" -type f | sort
echo
echo "This repo is installable as-is once pushed to GitHub:"
echo "  npx skills add https://github.com/${OWNER_REPO} --skill ${NAME}"
echo "  curl -fsSL https://raw.githubusercontent.com/${OWNER_REPO}/main/install.sh | bash"
echo
echo "Next steps:"
echo "  1. Fill in ${SKILL_DIR}/SKILL.md"
echo "  2. Fix --owner-repo in README.md/install.sh if you used the default placeholder"
echo "  3. Validate: python3 $(dirname "$0")/validate.py ${SKILL_DIR}"
