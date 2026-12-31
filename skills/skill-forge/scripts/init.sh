#!/usr/bin/env bash
# init.sh -- scaffold a new Agent Skill.
#
# By default this creates a local skill directly in the project at
# <dir>/.agents/skills/<name>/ -- only SKILL.md and bundled resources, with no
# LICENSE, README.md, or install.sh. Use --repo to generate a full,
# independently-installable repository at <dir>/<name>-skill/.
#
# Select another agent directory with --agent, or an explicit destination with
# --skills-dir. --bare is kept as a deprecated Pi-specific alias for
# --local --agent pi.
#
# Usage:
#   init.sh --name <skill-name> [--dir <parent-dir>] [--description "..."]
#           [--repo | --local]
#           [--agent pi|claude|agents | --skills-dir <path>]
set -euo pipefail

NAME=""
PARENT_DIR="."
TODO_TEXT="TODO"
DESCRIPTION="${TODO_TEXT}: describe what this skill does and exactly when an agent should use it."
OWNER_REPO=""
MODE=""
BARE=0
AGENT=""
SKILLS_DIR=""

usage() {
  cat <<'EOF'
Usage: init.sh --name <skill-name> [options]

Options:
  --name <name>            Skill identifier, lowercase-hyphenated (required)
  --dir <path>             Parent directory / project root (default: current directory)
  --description "<text>"   Initial description for the frontmatter (default: TODO placeholder)
  --owner-repo <owner/repo> GitHub "owner/repo" to bake into README.md / install.sh
                           in repo mode (default: <your-org>/<name>-skill; fix before publishing)
  --repo                   Create a full installable repository with LICENSE,
                           README.md, and install.sh at <dir>/<name>-skill/.
  --local                  Create the skill locally with only SKILL.md, scripts/,
                           references/, assets/ -- no LICENSE, README.md, or
                           install.sh. Default location: <dir>/.agents/skills/<name>/.
  --agent <name>           Local mode for pi, claude, or agents (default: agents);
                           implies --local. Maps to .pi/skills, .claude/skills,
                           or .agents/skills.
  --skills-dir <path>      Local mode with an explicit skills directory, relative
                           to --dir (or absolute); the skill is created inside it.
                           Implies --local and excludes --agent.
  --bare                   Deprecated Pi-specific alias for --local --agent pi
  -h, --help               Show this help

Default: local skill at <dir>/.agents/skills/<name>/. Use --repo for a full repository.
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

set_mode() {
  local wanted="$1"
  if [[ -n "$MODE" && "$MODE" != "$wanted" ]]; then
    echo "Error: --repo cannot be combined with local-only options" >&2
    exit 1
  fi
  MODE="$wanted"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) require_value "$@"; NAME="$2"; shift 2 ;;
    --dir) require_value "$@"; PARENT_DIR="$2"; shift 2 ;;
    --description) require_value "$@"; DESCRIPTION="$2"; shift 2 ;;
    --owner-repo) require_value "$@"; OWNER_REPO="$2"; shift 2 ;;
    --repo) set_mode repo; shift ;;
    --local) set_mode local; shift ;;
    --bare) set_mode local; BARE=1; shift ;;
    --agent) require_value "$@"; AGENT="$2"; set_mode local; shift 2 ;;
    --skills-dir) require_value "$@"; SKILLS_DIR="$2"; set_mode local; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

[[ -n "$MODE" ]] || MODE="local"
if [[ "$MODE" == "repo" && ( -n "$AGENT" || -n "$SKILLS_DIR" || $BARE -eq 1 ) ]]; then
  echo "Error: --repo cannot be combined with --local, --agent, --skills-dir, or --bare" >&2
  exit 1
fi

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

char_count() {
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import sys; print(len(sys.argv[1]))' "$1"
  else
    printf '%s' "${#1}"
  fi
}

if [[ $(char_count "$DESCRIPTION") -gt 1024 ]]; then
  echo "Error: --description must be 1024 characters or fewer." >&2
  exit 1
fi

if [[ -n "$AGENT" && -n "$SKILLS_DIR" ]]; then
  echo "Error: --agent and --skills-dir are mutually exclusive" >&2
  exit 1
fi
case "$AGENT" in
  ""|pi|claude|agents) ;;
  *) echo "Error: --agent must be pi, claude, or agents" >&2; exit 1 ;;
esac
if [[ $BARE -eq 1 ]]; then
  if [[ -n "$AGENT" && "$AGENT" != "pi" ]] || [[ -n "$SKILLS_DIR" ]]; then
    echo "Error: --bare cannot be combined with --agent or --skills-dir" >&2
    exit 1
  fi
  AGENT="pi"
  echo "Warning: --bare is deprecated; use --local --agent pi." >&2
fi
if [[ -n "$SKILLS_DIR" && "$SKILLS_DIR" =~ [[:cntrl:]] ]]; then
  echo "Error: --skills-dir must not contain control characters or newlines" >&2
  exit 1
fi

[[ -n "$OWNER_REPO" ]] || OWNER_REPO="<your-org>/${NAME}-skill"
REPO_NAME="${OWNER_REPO##*/}"
[[ -n "$REPO_NAME" ]] || REPO_NAME="${NAME}-skill"
ENV_PREFIX="$(echo "$NAME" | tr '[:lower:]-' '[:upper:]_')"
[[ "$ENV_PREFIX" =~ ^[0-9] ]] && ENV_PREFIX="SKILL_${ENV_PREFIX}"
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
  local escaped_name escaped_owner escaped_repo escaped_env escaped_year escaped_description
  escaped_name="$(sed_escape "$NAME")"
  escaped_owner="$(sed_escape "$OWNER_REPO")"
  escaped_repo="$(sed_escape "$REPO_NAME")"
  escaped_env="$(sed_escape "$ENV_PREFIX")"
  escaped_year="$(sed_escape "$YEAR")"
  escaped_description="$(sed_escape "$DESCRIPTION")"
  sed \
    -e "s|{{SKILL_NAME}}|${escaped_name}|g" \
    -e "s|{{OWNER_REPO}}|${escaped_owner}|g" \
    -e "s|{{REPO_NAME}}|${escaped_repo}|g" \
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

${TODO_TEXT}: one or two sentences on what this skill is for.

## When to use this skill

${TODO_TEXT}: bullet the specific phrasings/contexts that should trigger this skill.

## Workflow

${TODO_TEXT}: numbered, imperative steps.

## Reference files

${TODO_TEXT}: list files in references/ and when to read each one, or delete this
section if the skill has none.
EOF
}

if [[ "$MODE" == "local" ]]; then
  if [[ -n "$SKILLS_DIR" ]]; then
    if [[ "$SKILLS_DIR" = /* ]]; then
      SKILL_DIR="${SKILLS_DIR%/}/${NAME}"
    else
      SKILL_DIR="${PARENT_DIR%/}/${SKILLS_DIR%/}/${NAME}"
    fi
  else
    case "${AGENT:-agents}" in
      pi) AGENT_REL=".pi/skills" ;;
      claude) AGENT_REL=".claude/skills" ;;
      agents) AGENT_REL=".agents/skills" ;;
    esac
    SKILL_DIR="${PARENT_DIR%/}/${AGENT_REL}/${NAME}"
  fi
  if [[ -e "$SKILL_DIR" ]]; then
    echo "Error: $SKILL_DIR already exists" >&2
    exit 1
  fi
  mkdir -p "$SKILL_DIR/scripts" "$SKILL_DIR/references" "$SKILL_DIR/assets"
  touch "$SKILL_DIR/scripts/.gitkeep" "$SKILL_DIR/references/.gitkeep" "$SKILL_DIR/assets/.gitkeep"
  write_skill_md "$SKILL_DIR/SKILL.md"
  python3 "${SCRIPT_DIR}/upgrade.py" --record "$SKILL_DIR" \
    --mode local --name "$NAME" --description "$DESCRIPTION" --owner-repo "$OWNER_REPO"

  echo "Created local skill scaffold at: $SKILL_DIR"
  find "$SKILL_DIR" -type f | sort
  echo
  echo "Next steps:"
  echo "  1. Fill in ${SKILL_DIR}/SKILL.md"
  echo "  2. Validate: python3 ${SCRIPT_DIR}/validate.py ${SKILL_DIR}"
  exit 0
fi

# --- Full installable repo (--repo) ---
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
python3 "${SCRIPT_DIR}/upgrade.py" --record "$REPO_DIR" \
  --mode repo --name "$NAME" --description "$DESCRIPTION" --owner-repo "$OWNER_REPO"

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
