from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

try:
    import yaml as real_yaml
except ImportError:  # PyYAML is optional
    real_yaml = None

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATE_PATH = REPO_ROOT / "skills" / "skill-forge" / "scripts" / "validate.py"

_spec = importlib.util.spec_from_file_location("validate_under_test", VALIDATE_PATH)
validate = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(validate)


class ValidateTestBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.addCleanup(setattr, validate, "yaml", validate.yaml)
        # Deterministic fallback unless a test opts into real PyYAML.
        validate.yaml = None

    def write_skill(self, skill_dir: Path, frontmatter: str, body: str) -> None:
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(
            f"---\n{frontmatter}\n---\n\n{body}", encoding="utf-8"
        )

    def make_skill(
        self,
        name: str = "my-skill",
        description: str = "Does useful work. Use this when the user asks for it.",
        body: str = "## Workflow\n\n1. Do the thing.\n",
    ) -> Path:
        skill_dir = self.tmp / name
        quoted = description.replace("'", "''")
        self.write_skill(
            skill_dir,
            f"name: {name}\ndescription: '{quoted}'",
            body,
        )
        return skill_dir

    def run_cli(self, args: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = validate.main(args)
        return code, out.getvalue(), err.getvalue()


class TestStructureAndFrontmatter(ValidateTestBase):
    def test_valid_minimal_skill_has_no_errors_and_default_exit_zero(self):
        skill_dir = self.make_skill()
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("PyYAML not installed" in w for w in warnings))

        code, out, _ = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 0)
        self.assertIn("No blocking errors", out)

    def test_missing_skill_md_is_error(self):
        skill_dir = self.tmp / "empty-skill"
        skill_dir.mkdir()
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("Missing SKILL.md" in e for e in errors))
        self.assertEqual(warnings, [])
        code, _, _ = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 1)

    @unittest.skipUnless(real_yaml is not None, "PyYAML not installed")
    def test_malformed_yaml_is_error_with_pyyaml(self):
        validate.yaml = real_yaml
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "name: my-skill\ndescription: Does X: use when Y",
            "body\n",
        )
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("not valid YAML" in e for e in errors))
        self.assertTrue(any("quote the description" in e for e in errors))
        code, _, _ = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 1)

    def test_fallback_parses_block_scalar_and_quoted_scalars(self):
        validate.yaml = None
        text = (
            "---\n"
            "name: my-skill\n"
            "description: >-\n"
            "  Does X.\n"
            "  Use this when Y.\n"
            "---\n\n"
            "body\n"
        )
        fields, _ = validate.parse_frontmatter(text)
        self.assertEqual(fields["description"], "Does X. Use this when Y.")

        quoted, _ = validate.parse_frontmatter(
            "---\nname: my-skill\ndescription: 'It''s fine'\n---\nbody\n"
        )
        self.assertEqual(quoted["description"], "It's fine")

    def test_missing_pyyaml_warning_and_strict_failure(self):
        skill_dir = self.make_skill()
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("PyYAML not installed" in w for w in warnings))

        code, out, _ = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 0)
        self.assertIn("No blocking errors", out)

        code, out, _ = self.run_cli(["--strict", str(skill_dir)])
        self.assertEqual(code, 1)
        self.assertIn("Strict mode: warnings treated as errors.", out)

    @unittest.skipUnless(real_yaml is not None, "PyYAML not installed")
    def test_strict_clean_skill_exits_zero(self):
        validate.yaml = real_yaml
        skill_dir = self.make_skill()
        code, out, _ = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 0)
        self.assertIn("OK — no issues found.", out)

        code, out, _ = self.run_cli(["--strict", str(skill_dir)])
        self.assertEqual(code, 0)
        self.assertIn("OK — no issues found.", out)

    def test_help_lists_strict_flag(self):
        code, out, _ = self.run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("--strict", out)

    def test_unknown_option_exits_one(self):
        code, _, err = self.run_cli(["--bogus"])
        self.assertEqual(code, 1)
        self.assertIn("Unknown option", err)


class TestFieldChecks(ValidateTestBase):
    def test_name_missing_is_error(self):
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "description: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("missing 'name'" in e for e in errors))

    def test_name_mismatch_is_error(self):
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "name: other-name\ndescription: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("does not match directory name" in e for e in errors))

    def test_name_pattern_and_length_are_warnings(self):
        invalid_dir = self.tmp / "My_Skill"
        self.write_skill(
            invalid_dir,
            "name: My_Skill\ndescription: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, warnings = validate.validate_skill(invalid_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("not lowercase-hyphenated" in w for w in warnings))

        long_name = "a" * 65
        long_dir = self.tmp / long_name
        self.write_skill(
            long_dir,
            f"name: {long_name}\ndescription: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, warnings = validate.validate_skill(long_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("over the 64-char soft limit" in w for w in warnings))

    def test_description_missing_is_error(self):
        skill_dir = self.tmp / "my-skill"
        self.write_skill(skill_dir, "name: my-skill", "body\n")
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("missing 'description'" in e for e in errors))

    def test_description_too_long_warns(self):
        description = "Use this when " + ("a" * 1025)
        skill_dir = self.make_skill(description=description)
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("over the 1024-char soft limit" in w for w in warnings))

    def test_description_trigger_cue_heuristic(self):
        no_cue = self.make_skill(name="no-cue", description="Formats reports.")
        _, warnings = validate.validate_skill(no_cue)
        self.assertTrue(any("doesn't obviously state *when*" in w for w in warnings))

        italian = self.make_skill(
            name="italian-cue",
            description="Formatta report. Usa quando serve.",
        )
        _, warnings = validate.validate_skill(italian)
        self.assertFalse(any("doesn't obviously state *when*" in w for w in warnings))

    def test_body_over_500_non_blank_lines_warns(self):
        skill_dir = self.make_skill(body="\n".join("line" for _ in range(501)))
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("500-line guideline" in w for w in warnings))


class TestReferencesAndOrphans(ValidateTestBase):
    def test_existing_local_path_is_clean(self):
        skill_dir = self.make_skill(body="Read references/guide.md first.\n")
        guide = skill_dir / "references" / "guide.md"
        guide.parent.mkdir(parents=True)
        guide.write_text("# Guide\n", encoding="utf-8")

        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertFalse(any("references/guide.md" in w for w in warnings))

    def test_missing_local_path_warns(self):
        skill_dir = self.make_skill(body="Read references/missing.md first.\n")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("references/missing.md" in w for w in warnings))

    def test_urls_placeholders_templates_and_basenames_are_ignored(self):
        body = (
            "See https://example.com/foo.md and path/to/thing.md and "
            "README.md.tmpl and <skill>/scripts/x.py and install.sh.\n"
        )
        skill_dir = self.make_skill(body=body)
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertFalse(any("body references" in w for w in warnings))

    def test_orphan_bundled_file_warns(self):
        skill_dir = self.make_skill()
        unused = skill_dir / "scripts" / "unused.sh"
        unused.parent.mkdir(parents=True)
        unused.write_text("#!/usr/bin/env bash\n", encoding="utf-8")

        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("scripts/unused.sh exists but is never referenced" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
