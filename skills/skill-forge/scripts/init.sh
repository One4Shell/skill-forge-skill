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
# Use --local to create the skill directly inside the current project at
# <dir>/.pi/skills/<name>/ -- no LICENSE, README.md, or install.sh -- for
# skills that live only in this project and are discovered by Pi.
# --bare is kept as a deprecated alias for --local.
#
# Usage:
#   init.sh --name <skill-name> [--dir <parent-dir>] [--description "..."]
#           [--owner-repo <owner>/<repo>] [--local]
set -euo pipefail

NAME=""
PARENT_DIR="."
DESCRIPTION="TODO: describe what this skill does and exactly when an agent should use it."
OWNER_REPO=""
LOCAL=0
BARE=0

usage() {
  cat <<'EOF'
Usage: init.sh --name <skill-name> [options]

Options:
  --name <name>            Skill identifier, lowercase-hyphenated (required)
  --dir <path>             Parent directory / project root (default: current directory)
  --description "<text>"   Initial description for the frontmatter (default: TODO placeholder)
  --owner-repo <owner/repo> GitHub "owner/repo" to bake into README.md / install.sh
                           (default: <your-org>/<name>-skill, fix it before publishing)
  --local                  Create the skill locally at <dir>/.pi/skills/<name>/ with
                           only SKILL.md, scripts/, references/, assets/ -- no LICENSE,
                           README.md, or install.sh. For skills that live inside this
                           project rather than ship as a standalone repo.
  --bare                   Deprecated alias for --local
  -h, --help               Show this help

Default (no --local): a full installable repo at <dir>/<name>-skill/.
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
    --name) require_value "$@"; NAME="$2"; shift 2 ;;
    --dir) require_value "$@"; PARENT_DIR="$2"; shift 2 ;;
    --description) require_value "$@"; DESCRIPTION="$2"; shift 2 ;;
    --owner-repo) require_value "$@"; OWNER_REPO="$2"; shift 2 ;;
    --local) LOCAL=1; shift ;;
    --bare) LOCAL=1; BARE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ -z "$NAME" ]]; then
  echo "Error: --name is required" >&2
  usage
  exit 1
fi

if [[ "$NAME" =~ [[:cntrl:]] ]]; then
  echo "Error: --name must not contain control characters or newlines" >&2
  exit 1
fi
if [[ ! "$NAME" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "Error: '$NAME' is not a valid skill name (use lowercase letters/digits separated by single hyphens)." >&2
  exit 1
fi
if [[ ${#NAME} -gt 64 ]]; then
  echo "Error: skill name must be 64 characters or fewer." >&2
  exit 1
fi
if [[ "$DESCRIPTION" =~ [[:cntrl:]] ]]; then
  echo "Error: --description must not contain control characters or newlines" >&2
  exit 1
fi
if [[ "$OWNER_REPO" =~ [[:cntrl:]] ]]; then
  echo "Error: --owner-repo must not contain control characters or newlines" >&2
  exit 1
fi

if [[ $BARE -eq 1 ]]; then
  echo "Warning: --bare is deprecated; use --local (creates <dir>/.pi/skills/<name>/)." >&2
fi

[[ -n "$OWNER_REPO" ]] || OWNER_REPO="<your-org>/${NAME}-skill"
ENV_PREFIX="$(echo "$NAME" | tr '[:lower:]-' '[:upper:]_')"
YEAR="$(date +%Y)"

# Where this script itself lives, so it can find the bundled templates
# regardless of the caller's current directory.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]:-$0}")" >/dev/null 2>&1 && pwd)"
TEMPLATE_DIR="${SCRIPT_DIR}/../assets/repo-template"

sed_escape() {
  # Escape characters that are special in a sed replacement string.
  printf '%s' "$1" | sed 's/[\\&|]/\\&/g'
}

render_template() {
  # render_template <template-file> <out-file>
  local escaped_name escaped_owner escaped_env escaped_year escaped_description
  escaped_name="$(sed_escape "$NAME")"
  escaped_owner="$(sed_escape "$OWNER_REPO")"
  escaped_env="$(sed_escape "$ENV_PREFIX")"
  escaped_year="$(sed_escape "$YEAR")"
  escaped_description="$(sed_escape "$DESCRIPTION")"
  sed \
    -e "s|{{SKILL_NAME}}|${escaped_name}|g" \
    -e "s|{{OWNER_REPO}}|${escaped_owner}|g" \
    -e "s|{{ENV_PREFIX}}|${escaped_env}|g" \
    -e "s|{{YEAR}}|${escaped_year}|g" \
    -e "s|{{DESCRIPTION}}|${escaped_description}|g" \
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

if [[ $LOCAL -eq 1 ]]; then
  SKILL_DIR="${PARENT_DIR%/}/.pi/skills/${NAME}"
  if [[ -e "$SKILL_DIR" ]]; then
    echo "Error: $SKILL_DIR already exists" >&2
    exit 1
  fi
  mkdir -p "$SKILL_DIR/scripts" "$SKILL_DIR/references" "$SKILL_DIR/assets"
  touch "$SKILL_DIR/scripts/.gitkeep" "$SKILL_DIR/references/.gitkeep" "$SKILL_DIR/assets/.gitkeep"
  write_skill_md "$SKILL_DIR/SKILL.md"

  echo "Created local skill scaffold at: $SKILL_DIR"
  find "$SKILL_DIR" -type f | sort
  echo
  echo "Next steps:"
  echo "  1. Fill in ${SKILL_DIR}/SKILL.md"
  echo "  2. Validate: python3 ${SCRIPT_DIR}/validate.py ${SKILL_DIR}"
  exit 0
fi

# --- Default: full installable repo, mirroring llm-wiki-skill's layout ---
for template in README.md.tmpl install.sh.tmpl LICENSE.tmpl; do
  if [[ ! -f "${TEMPLATE_DIR}/${template}" ]]; then
    echo "Error: missing template: ${TEMPLATE_DIR}/${template}" >&2
    exit 1
  fi
done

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
echo "  3. Validate: python3 ${SCRIPT_DIR}/validate.py ${SKILL_DIR}"
