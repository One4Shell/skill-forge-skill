#!/usr/bin/env python3
"""validate.py — lint a skill directory's SKILL.md frontmatter and structure.

Usage:
    python3 validate.py [--strict] <path-to-skill-dir>

Exits non-zero if any error-level check fails. Warnings do not affect the
exit code unless --strict is passed, in which case warnings are treated as
errors.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # PyYAML optional; naive fallback below
    yaml = None

MAX_DESCRIPTION_CHARS = 1024   # generous upper bound before agents may truncate
MAX_NAME_CHARS = 64
MAX_COMPATIBILITY_CHARS = 500
MAX_BODY_LINES = 500
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KNOWN_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
BUNDLED_ROOTS = ("scripts/", "references/", "assets/")
TODO_RE = re.compile(
    r"^\s*(?:(?:[-*+]|\d+\.)\s+|#{1,6}\s+|\[[ xX]\]\s+)?(?:\*\*)?TODO(?:\*\*)?\s*:"
)
DESCRIPTION_TODO_RE = re.compile(r"^\s*(?:\*\*)?TODO\b")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^)]*)?\)")
TRIGGER_CUES = (
    "use when",
    "use this",
    "use whenever",
    "when the user",
    "whenever",
    "trigger",
    "usa quando",
    "usare quando",
    "utilizza",
    "quando l'utente",
    "usa cuando",
    "cuando el usuario",
    "utilisez quand",
    "utiliser quand",
    "quand l'utilisateur",
    "verwende",
    "benutze",
    "wenn der benutzer",
)
BUNDLED_PATH_RE = re.compile(
    r"(?<![\w./-])(?:\./)?(?:scripts|references|assets)/[^\s`\"'<>()\[\]{}]+"
)

IGNORE_TODO_MARKER = "validate:ignore-todo"
SKIP_DIRS = {"__pycache__", ".git", ".venv", "node_modules"}
TODO_SCAN_ROOTS = ("SKILL.md", "references", "scripts", "assets")
SECRET_VALUE_PLACEHOLDERS = (
    "example", "placeholder", "changeme", "change-me", "your_", "your-",
    "dummy", "redacted", "sample", "test", "none", "null", "false", "${", "$",
    "{{", "}}", "{", "}", "<", "xxx", "****",
)
HIGH_CONFIDENCE_SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("provider API key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
)
GENERIC_SECRET_RE = re.compile(
    r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b"
    r"\s*[:=]\s*[\"']?([^\s\"']{8,})"
)
ENV_NAME_RE = re.compile(r"^\.env(?:\.(?!example$|sample$|template$)[A-Za-z0-9_-]+)?$")


FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---(?:\n(.*))?$", re.DOTALL)


class FrontmatterError(ValueError):
    """Raised when the frontmatter block is not parseable YAML."""


def _parse_frontmatter_fallback(raw_fm: str) -> dict[str, str]:
    """Naive line parser used when PyYAML is unavailable.

    Handles simple ``key: value`` lines, quoted scalars, and block scalars
    (``|``, ``|-``, ``>``, ``>-``). It cannot detect YAML syntax errors such
    as an unquoted scalar containing ``: ``.
    """
    fields: dict[str, str] = {}
    lines = raw_fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in line:
            i += 1
            continue
        if line[:1].isspace():
            i += 1
            continue

        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()

        if value in ("|", "|-", ">", ">-"):
            base_indent = len(line) - len(line.lstrip())
            block: list[str] = []
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if not nxt.strip():
                    block.append("")
                    i += 1
                    continue
                indent = len(nxt) - len(nxt.lstrip())
                if indent <= base_indent:
                    break
                block.append(nxt)
                i += 1

            non_empty = [l for l in block if l.strip()]
            if non_empty:
                min_indent = min(len(l) - len(l.lstrip()) for l in non_empty)
                block = [l[min_indent:] if l.strip() else "" for l in block]
            while block and not block[-1].strip():
                block.pop()

            if value.startswith(">"):
                parts: list[str] = []
                para: list[str] = []
                for l in block:
                    if not l.strip():
                        if para:
                            parts.append(" ".join(x.strip() for x in para))
                            para = []
                        parts.append("")
                    else:
                        para.append(l.strip())
                if para:
                    parts.append(" ".join(x.strip() for x in para))
                fields[key] = "\n".join(parts).strip()
            else:
                fields[key] = "\n".join(block).strip("\n")
            continue

        if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
            value = value[1:-1].replace("''", "'")
        elif len(value) >= 2 and value[0] == '"' and value[-1] == '"':
            value = value[1:-1].replace('\\"', '"').replace("\\\\", "\\")

        fields[key] = value
        i += 1
    return fields


def parse_frontmatter(text: str):
    """Return (fields, body). Raises FrontmatterError on malformed YAML.

    Uses PyYAML when available so that the exact errors real agents hit
    (e.g. an unquoted description containing ': ') are caught here too.
    Falls back to a naive line parser otherwise — that parser cannot
    detect YAML syntax errors, which is why installing PyYAML is advised.
    """
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, text
    raw_fm, body = m.group(1), m.group(2) or ""

    if yaml is not None:
        try:
            loaded = yaml.safe_load(raw_fm)
        except yaml.YAMLError as exc:
            pos = getattr(getattr(exc, "problem_mark", None), "line", None)
            col = getattr(getattr(exc, "problem_mark", None), "column", None)
            location = f" at line {pos + 1}, column {col + 1}" if pos is not None else ""
            raise FrontmatterError(
                f"frontmatter is not valid YAML{location}: {exc}"
            ) from exc
        if loaded is None:
            return {}, body
        if not isinstance(loaded, dict):
            raise FrontmatterError(
                "frontmatter must be a YAML mapping of field: value pairs "
                f"(got {type(loaded).__name__})"
            )
        return {str(k): v for k, v in loaded.items()}, body

    return _parse_frontmatter_fallback(raw_fm), body


def _normalize_ref(ref: str) -> str:
    ref = ref.split("#", 1)[0].split("?", 1)[0].rstrip(".,;:!?")
    while ref.startswith("./"):
        ref = ref[2:]
    return ref


def _local_link_targets(body: str) -> set[str]:
    targets: set[str] = set()
    for match in MARKDOWN_LINK_RE.finditer(body):
        target = match.group(1).strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        target = _normalize_ref(target)
        if not target or target.startswith(("#", "/", "//")):
            continue
        if "://" in target or target.startswith("mailto:"):
            continue
        if any(ch in target for ch in "<>{}$"):
            continue
        targets.add(target)
    return targets


def _body_mentions_path(body: str, rel: str) -> bool:
    pattern = rf"(?<![\w./-])(?:\./)?{re.escape(rel)}(?![\w./-])"
    return re.search(pattern, body) is not None


def _walk_files(skill_dir: Path):
    """Yield existing paths without following symlinked directories."""
    for root, dirs, files in os.walk(skill_dir, followlinks=False):
        root_path = Path(root)
        dirs[:] = sorted(
            d for d in dirs
            if not (root_path / d).is_symlink() and d not in SKIP_DIRS
        )
        for name in sorted(files):
            yield root_path / name


def _read_text(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\0" in raw:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _scan_todos(skill_dir: Path, warnings: list[str]) -> None:
    for path in _walk_files(skill_dir):
        if path.is_symlink():
            continue
        text = _read_text(path)
        if text is None:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        hits = [
            str(number)
            for number, line in enumerate(text.splitlines(), start=1)
            if TODO_RE.match(line) and IGNORE_TODO_MARKER not in line
        ]
        if hits:
            warnings.append(
                f"{rel} still contains TODO placeholders on line(s) " + ", ".join(hits)
            )


def _scan_symlinks(skill_dir: Path, errors: list[str], warnings: list[str]) -> None:
    links = sorted(p for p in _walk_files(skill_dir) if p.is_symlink())
    links.extend(
        sorted(
            Path(root) / d
            for root, dirs, _ in os.walk(skill_dir, followlinks=False)
            for d in dirs
            if (Path(root) / d).is_symlink()
        )
    )
    seen: set[Path] = set()
    for path in links:
        if path in seen:
            continue
        seen.add(path)
        rel = path.relative_to(skill_dir).as_posix()
        try:
            path.resolve(strict=False).relative_to(skill_dir)
        except (OSError, ValueError):
            errors.append(f"symlink escapes the skill directory: {rel}")
        else:
            warnings.append(f"symlink inside the skill directory: {rel}")


def _scan_secrets(skill_dir: Path, errors: list[str], warnings: list[str]) -> None:
    for path in _walk_files(skill_dir):
        if path.is_symlink():
            continue
        rel = path.relative_to(skill_dir).as_posix()
        if ENV_NAME_RE.match(path.name):
            errors.append(f"secret file present: {rel}")
            continue
        text = _read_text(path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in HIGH_CONFIDENCE_SECRET_PATTERNS:
                match = pattern.search(line)
                if not match:
                    continue
                value = match.group(0).lower()
                if any(token in value for token in ("example", "placeholder", "dummy", "sample")):
                    continue
                errors.append(f"possible {label} in {rel}:{number}")
            for match in GENERIC_SECRET_RE.finditer(line):
                value = match.group(1).lower()
                if any(token in value for token in SECRET_VALUE_PLACEHOLDERS):
                    continue
                warnings.append(f"possible hard-coded credential in {rel}:{number}")


def validate_skill(skill_dir: Path) -> tuple[list[str], list[str]]:
    """Validate a skill directory; return (errors, warnings)."""
    skill_dir = Path(skill_dir).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        errors.append(f"Missing SKILL.md at {skill_md}")
        return errors, warnings

    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        errors.append(
            f"SKILL.md is not valid UTF-8 (invalid byte at position {exc.start})"
        )
        return errors, warnings
    except OSError as exc:
        errors.append(f"could not read SKILL.md: {exc}")
        return errors, warnings

    try:
        fields, body = parse_frontmatter(text)
    except FrontmatterError as exc:
        errors.append(str(exc))
        errors.append(
            "hint: quote the description in single quotes (escaping any inner ' as '') "
            "or use a '>-' block scalar if it contains ': ', '#', or a leading/trailing quote"
        )
        return errors, warnings

    if fields is None:
        errors.append("SKILL.md has no valid '---' YAML frontmatter block")
        fields = {}
        body = text

    if yaml is None:
        warnings.append(
            "PyYAML not installed: YAML syntax and structured fields were not "
            "verified; install PyYAML for full validation"
        )

    for field in sorted(set(fields) - KNOWN_FIELDS):
        warnings.append(f"unknown frontmatter field '{field}'")

    for field in ("license", "compatibility", "allowed-tools"):
        if field not in fields:
            continue
        value = fields[field]
        if not isinstance(value, str):
            errors.append(f"frontmatter '{field}' must be a string")
        elif field == "compatibility" and len(value) > MAX_COMPATIBILITY_CHARS:
            errors.append(
                f"compatibility is {len(value)} chars, over the "
                f"{MAX_COMPATIBILITY_CHARS}-char Agent Skills limit"
            )

    if "metadata" in fields and yaml is not None:
        metadata = fields["metadata"]
        if not isinstance(metadata, dict):
            errors.append("frontmatter 'metadata' must be a mapping of string pairs")
        else:
            for key, value in metadata.items():
                if not isinstance(key, str) or not isinstance(value, str):
                    errors.append(
                        "frontmatter 'metadata' must contain only string keys and "
                        f"string values (bad entry: {key!r}: {value!r})"
                    )

    raw_name = fields.get("name")
    name = ""
    if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
        errors.append("frontmatter is missing 'name'")
    elif not isinstance(raw_name, str):
        errors.append("frontmatter 'name' must be a string")
    else:
        name = raw_name
        if name != skill_dir.name:
            errors.append(
                f"frontmatter name '{name}' does not match directory name '{skill_dir.name}'"
            )
        if not NAME_RE.match(name):
            errors.append(
                f"name '{name}' violates the Agent Skills spec: use lowercase "
                "letters/digits separated by single hyphens (pattern like 'my-skill')"
            )
        if len(name) > MAX_NAME_CHARS:
            errors.append(
                f"name is {len(name)} chars, over the {MAX_NAME_CHARS}-char "
                "Agent Skills limit"
            )

    raw_description = fields.get("description")
    description = ""
    if raw_description is None or (
        isinstance(raw_description, str) and not raw_description.strip()
    ):
        errors.append("frontmatter is missing 'description'")
    elif not isinstance(raw_description, str):
        errors.append("frontmatter 'description' must be a string")
    else:
        description = raw_description
        if len(description) > MAX_DESCRIPTION_CHARS:
            errors.append(
                f"description is {len(description)} chars, over the "
                f"{MAX_DESCRIPTION_CHARS}-char Agent Skills limit"
            )
        lowered = description.lower()
        if not any(cue in lowered for cue in TRIGGER_CUES):
            warnings.append(
                "description doesn't obviously state *when* to trigger the skill — "
                "consider adding explicit trigger phrasing"
            )
        if DESCRIPTION_TODO_RE.match(description):
            warnings.append("description still contains a TODO placeholder")

    body_lines = [l for l in body.splitlines() if l.strip()]
    if len(body_lines) > MAX_BODY_LINES:
        warnings.append(
            f"SKILL.md body is ~{len(body_lines)} non-blank lines, over the "
            f"{MAX_BODY_LINES}-line guideline — consider moving detail into references/"
        )

    checked: set[str] = set()

    def check_reference(ref: str) -> None:
        normalized = _normalize_ref(ref)
        if not normalized or normalized in checked:
            return
        if normalized.startswith(("/", "//", "path/to/")):
            return
        if any(ch in normalized for ch in "<>{}$"):
            return
        checked.add(normalized)
        raw_candidate = skill_dir / normalized
        if raw_candidate.is_symlink():
            return
        candidate = raw_candidate.resolve()
        try:
            candidate.relative_to(skill_dir)
        except ValueError:
            warnings.append(
                f"body references '{ref}' outside the skill directory"
            )
            return
        if not candidate.exists():
            warnings.append(
                f"body references '{ref}' but no such file exists under {skill_dir}"
            )

    # Only skill-local bundled paths and local Markdown link targets are
    # checked. Arbitrary paths such as src/index.js may belong to the user's
    # project and must not produce warnings.
    for match in BUNDLED_PATH_RE.finditer(body):
        check_reference(match.group(0))
    for target in sorted(_local_link_targets(body)):
        check_reference(target)

    # Check bundled scripts/references/assets are each mentioned somewhere in
    # the body by their skill-relative path. This works for binary assets and
    # files without a conventional extension.
    for subdir in ("scripts", "references", "assets"):
        d = skill_dir / subdir
        if not d.exists():
            continue
        for f in sorted(d.rglob("*")):
            if any(part in SKIP_DIRS for part in f.relative_to(skill_dir).parts):
                continue
            if f.is_file() and f.name != ".gitkeep":
                rel = f.relative_to(skill_dir).as_posix()
                if not _body_mentions_path(body, rel):
                    warnings.append(
                        f"{rel} exists but is never referenced from SKILL.md body"
                    )

    _scan_todos(skill_dir, warnings)
    _scan_secrets(skill_dir, errors, warnings)
    _scan_symlinks(skill_dir, errors, warnings)

    return errors, warnings


def _report(errors: list[str], warnings: list[str], strict: bool = False) -> None:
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
    elif not errors and not strict:
        print("\nNo blocking errors, but review the warnings above.")
    elif warnings and strict:
        print("\nStrict mode: warnings treated as errors.")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    strict = False
    skill_arg: str | None = None

    for arg in args:
        if arg == "--strict":
            strict = True
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        elif arg.startswith("-"):
            print(f"Unknown option: {arg}", file=sys.stderr)
            print(__doc__)
            return 1
        elif skill_arg is None:
            skill_arg = arg
        else:
            print("Error: expected exactly one skill directory", file=sys.stderr)
            print(__doc__)
            return 1

    if skill_arg is None:
        print(__doc__)
        return 1

    errors, warnings = validate_skill(Path(skill_arg))
    _report(errors, warnings, strict=strict)
    return 1 if errors or (strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
