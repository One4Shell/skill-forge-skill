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

    def test_crlf_frontmatter_and_missing_trailing_newline_parse(self):
        validate.yaml = None
        fields, body = validate.parse_frontmatter(
            "---\r\nname: my-skill\r\ndescription: 'Use this when X.'\r\n---\r\nbody\r\n"
        )
        self.assertEqual(fields["name"], "my-skill")
        self.assertEqual(fields["description"], "Use this when X.")
        self.assertEqual(body, "body\n")

        fields, body = validate.parse_frontmatter(
            "---\nname: my-skill\ndescription: 'Use this when X.'\n---"
        )
        self.assertEqual(fields["name"], "my-skill")
        self.assertEqual(body, "")

    @unittest.skipUnless(real_yaml is not None, "PyYAML not installed")
    def test_non_string_required_fields_are_errors(self):
        validate.yaml = real_yaml
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "name: [my-skill]\ndescription: [Use this when X.]",
            "body\n",
        )
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("'name' must be a string" in e for e in errors))
        self.assertTrue(any("'description' must be a string" in e for e in errors))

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

    def test_name_pattern_and_length_are_errors(self):
        invalid_dir = self.tmp / "My_Skill"
        self.write_skill(
            invalid_dir,
            "name: My_Skill\ndescription: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, _ = validate.validate_skill(invalid_dir)
        self.assertTrue(any("violates the Agent Skills spec" in e for e in errors))

        long_name = "a" * 65
        long_dir = self.tmp / long_name
        self.write_skill(
            long_dir,
            f"name: {long_name}\ndescription: 'Does X. Use this when Y.'",
            "body\n",
        )
        errors, _ = validate.validate_skill(long_dir)
        self.assertTrue(any("64-char Agent Skills limit" in e for e in errors))

    def test_double_or_leading_hyphen_name_is_error(self):
        for bad_name in ("-bad", "bad-", "bad--name"):
            with self.subTest(bad_name=bad_name):
                skill_dir = self.tmp / bad_name
                self.write_skill(
                    skill_dir,
                    f"name: '{bad_name}'\ndescription: 'Use this when X.'",
                    "body\n",
                )
                errors, _ = validate.validate_skill(skill_dir)
                self.assertTrue(
                    any("violates the Agent Skills spec" in e for e in errors)
                )

    def test_description_missing_is_error(self):
        skill_dir = self.tmp / "my-skill"
        self.write_skill(skill_dir, "name: my-skill", "body\n")
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("missing 'description'" in e for e in errors))

    def test_description_too_long_is_error(self):
        description = "Use this when " + ("a" * 1025)
        skill_dir = self.make_skill(description=description)
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("1024-char Agent Skills limit" in e for e in errors))

    def test_empty_description_is_error(self):
        skill_dir = self.make_skill(description="   ")
        errors, _ = validate.validate_skill(skill_dir)
        self.assertTrue(any("missing 'description'" in e for e in errors))

    def test_description_trigger_cue_heuristic(self):
        no_cue = self.make_skill(name="no-cue", description="Formats reports.")
        _, warnings = validate.validate_skill(no_cue)
        self.assertTrue(any("doesn't obviously state *when*" in w for w in warnings))

        for name, description in (
            ("italian-cue", "Formatta report. Usa quando serve."),
            ("spanish-cue", "Formatea informes. Usa cuando sea necesario."),
            ("french-cue", "Formate des rapports. Utilisez quand c'est utile."),
            ("german-cue", "Formatiert Berichte. Verwende dies bei Bedarf."),
        ):
            with self.subTest(name=name):
                skill = self.make_skill(name=name, description=description)
                _, warnings = validate.validate_skill(skill)
                self.assertFalse(
                    any("doesn't obviously state *when*" in w for w in warnings)
                )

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

    def test_orphan_match_requires_whole_basename_token(self):
        skill_dir = self.make_skill(body="Read scripts/reuse.sh first.\n")
        orphan = skill_dir / "scripts" / "use.sh"
        orphan.parent.mkdir(parents=True)
        orphan.write_text("#!/usr/bin/env bash\n", encoding="utf-8")

        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("scripts/use.sh exists but is never referenced" in w for w in warnings))

    def test_binary_assets_cited_by_relative_path_are_not_orphans(self):
        body = (
            "Use `assets/logo.png` in the header and `assets/report.docx` "
            "as the output template.\n"
        )
        skill_dir = self.make_skill(body=body)
        assets = skill_dir / "assets"
        assets.mkdir(parents=True)
        (assets / "logo.png").write_bytes(b"\x89PNG\r\n")
        (assets / "report.docx").write_bytes(b"PK\x03\x04")

        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertFalse(any("never referenced" in w for w in warnings))

        body_only_basename = self.make_skill(
            name="basename-only", body="Use `logo.png`.\n"
        )
        (body_only_basename / "assets").mkdir()
        (body_only_basename / "assets" / "logo.png").write_bytes(b"PNG")
        _, warnings = validate.validate_skill(body_only_basename)
        self.assertTrue(any("assets/logo.png" in w for w in warnings))

    def test_project_paths_are_ignored_but_skill_paths_and_links_are_checked(self):
        body = (
            "Edit `src/index.js` and write `out/report.md`. "
            "See [the guide](references/missing.md) and "
            "[external](https://example.com/x.md).\n"
        )
        skill_dir = self.make_skill(body=body)
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertFalse(any("src/index.js" in w for w in warnings))
        self.assertFalse(any("out/report.md" in w for w in warnings))
        self.assertTrue(any("references/missing.md" in w for w in warnings))
        self.assertFalse(any("example.com" in w for w in warnings))

    def test_todo_scaffold_warns_and_strict_fails(self):
        skill_dir = self.make_skill(
            description="TODO: describe when to use this.",
            body="# my-skill\n\nTODO: one sentence.\n\n## Workflow\n\nTODO: steps.\n",
        )
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("description still contains a TODO" in w for w in warnings))
        self.assertTrue(any("still contains TODO" in w for w in warnings))
        code, _, _ = self.run_cli(["--strict", str(skill_dir)])
        self.assertEqual(code, 1)

    def test_env_file_is_error_and_example_is_allowed(self):
        skill_dir = self.make_skill(body="Read `references/guide.md`.\n")
        refs = skill_dir / "references"
        refs.mkdir()
        (refs / "guide.md").write_text("guide\n", encoding="utf-8")
        (refs / ".env").write_text("TOKEN=actual-value\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any(".env" in e for e in errors))
        (refs / ".env").unlink()
        (refs / ".env.example").write_text("TOKEN=your-token-here\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertFalse(any(".env" in e for e in errors))

    def test_high_confidence_secret_is_error_without_leaking_value(self):
        skill_dir = self.make_skill(body="Read `references/guide.md`.\n")
        refs = skill_dir / "references"
        refs.mkdir()
        secret = "AKIA" + "A" * 16
        (refs / "guide.md").write_text(f"key = {secret}\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("AWS access key" in e for e in errors))
        self.assertFalse(any(secret in e for e in errors))

    def test_generic_credential_is_warning_and_redacted(self):
        skill_dir = self.make_skill(body="Read `references/guide.md`.\n")
        refs = skill_dir / "references"
        refs.mkdir()
        value = "supersecretvalue"
        (refs / "guide.md").write_text(f"password: {value}\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("hard-coded credential" in w for w in warnings))
        self.assertFalse(any(value in w for w in warnings))
        code, _, _ = self.run_cli(["--strict", str(skill_dir)])
        self.assertEqual(code, 1)

    def test_todos_are_checked_in_all_bundled_text_files(self):
        skill_dir = self.make_skill(body="Read `references/guide.md` and run `scripts/tool.sh`.\n")
        refs = skill_dir / "references"
        scripts = skill_dir / "scripts"
        refs.mkdir(); scripts.mkdir()
        (refs / "guide.md").write_text("TODO: finish the guide\n", encoding="utf-8")
        (scripts / "tool.sh").write_text("# TODO: implement\necho ok\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("references/guide.md" in w and "TODO" in w for w in warnings))
        self.assertTrue(any("scripts/tool.sh" in w and "TODO" in w for w in warnings))
        (refs / "guide.md").write_text("TODO: finish the guide # validate:ignore-todo\n", encoding="utf-8")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertFalse(any("references/guide.md" in w and "TODO" in w for w in warnings))

    def test_every_symlink_is_reported_and_external_is_error(self):
        skill_dir = self.make_skill(body="Read `references/guide.md`.\n")
        refs = skill_dir / "references"
        refs.mkdir()
        (refs / "guide.md").write_text("guide\n", encoding="utf-8")
        (refs / "inside").symlink_to("guide.md")
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("symlink inside" in w and "references/inside" in w for w in warnings))
        outside = self.tmp / "outside.txt"
        outside.write_text("outside\n", encoding="utf-8")
        (refs / "outside").symlink_to(outside)
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("symlink escapes" in e and "references/outside" in e for e in errors))

    def test_invalid_utf8_is_reported_without_traceback(self):
        skill_dir = self.tmp / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_bytes(b"---\nname: my-skill\n---\n\xff\xfe")
        code, out, err = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 1)
        self.assertIn("not valid UTF-8", out)
        self.assertNotIn("Traceback", out + err)

    @unittest.skipUnless(real_yaml is not None, "PyYAML not installed")
    def test_optional_fields_types_and_metadata_are_checked(self):
        validate.yaml = real_yaml
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "name: my-skill\n"
            "description: 'Does X. Use this when Y.'\n"
            "license: 42\n"
            "compatibility: 'x'\n"
            "allowed-tools: [bash]\n"
            "metadata:\n  tags: [git, release]\n  version: 1.2\n"
            "unknown-field: value\n",
            "body\n",
        )
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertTrue(any("'license' must be a string" in e for e in errors))
        self.assertTrue(any("'allowed-tools' must be a string" in e for e in errors))
        self.assertTrue(any("'metadata' must contain only string" in e for e in errors))
        self.assertTrue(any("unknown frontmatter field 'unknown-field'" in w for w in warnings))

        limits = self.tmp / "limits-skill"
        self.write_skill(
            limits,
            "name: limits-skill\n"
            "description: 'Does X. Use this when Y.'\n"
            f"compatibility: '{'x' * 501}'\n",
            "body\n",
        )
        errors, _ = validate.validate_skill(limits)
        self.assertTrue(any("500-char Agent Skills limit" in e for e in errors))

        valid = self.tmp / "valid-skill"
        self.write_skill(
            valid,
            "name: valid-skill\n"
            "description: 'Does X. Use this when Y.'\n"
            "license: MIT\n"
            "compatibility: python3\n"
            "metadata:\n  version: '1.2.0'\n  tags: 'git, release'\n",
            "body\n",
        )
        errors, _ = validate.validate_skill(valid)
        self.assertEqual(errors, [])

    def test_fallback_does_not_promote_metadata_keys_to_top_level(self):
        skill_dir = self.tmp / "my-skill"
        self.write_skill(
            skill_dir,
            "name: my-skill\n"
            "description: 'Does X. Use this when Y.'\n"
            "metadata:\n  version: '1.2.0'\n  author: acme\n",
            "body\n",
        )
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        self.assertFalse(any("unknown frontmatter field" in w for w in warnings))
        self.assertTrue(any("PyYAML not installed" in w for w in warnings))


class TestSelfCheck(unittest.TestCase):
    def test_skill_forge_validates_without_blocking_errors(self):
        skill_dir = REPO_ROOT / "skills" / "skill-forge"
        errors, warnings = validate.validate_skill(skill_dir)
        self.assertEqual(errors, [])
        unexpected = [w for w in warnings if "PyYAML not installed" not in w]
        self.assertEqual(unexpected, [])


if __name__ == "__main__":
    unittest.main()
