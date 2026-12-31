from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
INIT = REPO_ROOT / "skills" / "skill-forge" / "scripts" / "init.sh"
VALIDATE = REPO_ROOT / "skills" / "skill-forge" / "scripts" / "validate.py"

_spec = importlib.util.spec_from_file_location("validate_for_init_test", VALIDATE)
validate = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(validate)


class TestInitScript(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def run_init(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(INIT), *args],
            cwd=self.tmp,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_repo_mode_scaffold_description_and_installer(self):
        description = "Does X: use when Y & 'quoted' | pipe"
        result = self.run_init(
            "--repo",
            "--name",
            "my-skill",
            "--dir",
            str(self.tmp / "out"),
            "--description",
            description,
            "--owner-repo",
            "acme/my-skill-skill",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        repo_dir = self.tmp / "out" / "my-skill-skill"
        skill_dir = repo_dir / "skills" / "my-skill"
        for rel in (
            "README.md",
            "install.sh",
            "LICENSE",
            "skills/my-skill/SKILL.md",
            "skills/my-skill/scripts/.gitkeep",
            "skills/my-skill/references/.gitkeep",
            "skills/my-skill/assets/.gitkeep",
        ):
            self.assertTrue((repo_dir / rel).exists(), rel)

        readme = (repo_dir / "README.md").read_text(encoding="utf-8")
        self.assertIn(description, readme)
        self.assertIn("acme/my-skill-skill", readme)
        self.assertIn("cd my-skill-skill", readme)
        self.assertNotIn("cd my-skill\n", readme)

        fields, _ = validate.parse_frontmatter(
            (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        )
        self.assertEqual(fields["name"], "my-skill")
        self.assertEqual(fields["description"], description)

        validation = subprocess.run(
            [sys.executable, str(VALIDATE), str(skill_dir)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)

        install_root = self.tmp / "installed"
        install_root.mkdir()
        installed = subprocess.run(
            ["bash", str(repo_dir / "install.sh"), "--dir", str(install_root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertTrue(
            (install_root / ".agents" / "skills" / "my-skill" / "SKILL.md").is_file()
        )

        missing_value = subprocess.run(
            ["bash", str(repo_dir / "install.sh"), "--dir"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(missing_value.returncode, 0)
        self.assertIn("requires a value", missing_value.stderr)

    def test_local_mode_creates_only_skill_tree(self):
        result = self.run_init(
            "--name",
            "local-skill",
            "--dir",
            str(self.tmp / "project"),
            "--local",
            "--description",
            "Formats notes. Usa quando l'utente chiede un riassunto.",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        project = self.tmp / "project"
        skill_dir = project / ".agents" / "skills" / "local-skill"
        self.assertTrue((skill_dir / "SKILL.md").is_file())
        self.assertFalse((project / "local-skill-skill").exists())
        self.assertFalse((project / "README.md").exists())
        self.assertFalse((project / "install.sh").exists())

        validation = subprocess.run(
            [sys.executable, str(VALIDATE), str(skill_dir)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)

    def test_bare_is_deprecated_pi_alias(self):
        result = self.run_init(
            "--name", "bare-skill", "--dir", str(self.tmp), "--bare"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--bare is deprecated", result.stderr)
        self.assertTrue(
            (self.tmp / ".pi" / "skills" / "bare-skill" / "SKILL.md").is_file()
        )
        self.assertFalse((self.tmp / ".agents").exists())

    def test_agent_and_skills_dir_select_local_destination(self):
        claude = self.run_init(
            "--name", "claude-skill", "--dir", str(self.tmp), "--agent", "claude"
        )
        self.assertEqual(claude.returncode, 0, claude.stderr)
        self.assertTrue(
            (self.tmp / ".claude" / "skills" / "claude-skill" / "SKILL.md").is_file()
        )

        custom = self.run_init(
            "--name", "custom-skill", "--dir", str(self.tmp),
            "--skills-dir", "tools/skills"
        )
        self.assertEqual(custom.returncode, 0, custom.stderr)
        self.assertTrue(
            (self.tmp / "tools" / "skills" / "custom-skill" / "SKILL.md").is_file()
        )
        self.assertFalse((self.tmp / ".agents" / "skills" / "custom-skill").exists())

    def test_agent_and_skills_dir_are_mutually_exclusive(self):
        result = self.run_init(
            "--name", "bad-local", "--dir", str(self.tmp),
            "--agent", "pi", "--skills-dir", "custom"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mutually exclusive", result.stderr)
        self.assertFalse((self.tmp / ".pi").exists())

    def test_description_over_limit_is_rejected_before_writing(self):
        result = self.run_init(
            "--name", "long-desc", "--dir", str(self.tmp / "out"),
            "--description", "x" * 1025
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("1024", result.stderr)
        self.assertFalse((self.tmp / "out").exists())

    def test_numeric_name_generates_runnable_installer(self):
        result = self.run_init(
            "--repo", "--name", "3d-print", "--dir", str(self.tmp / "out"),
            "--owner-repo", "acme/3d-print-skill"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        repo_dir = self.tmp / "out" / "3d-print-skill"
        installer = repo_dir / "install.sh"
        syntax = subprocess.run(
            ["bash", "-n", str(installer)], text=True,
            capture_output=True, check=False
        )
        self.assertEqual(syntax.returncode, 0, syntax.stderr)
        self.assertIn("SKILL_3D_PRINT_REPO", installer.read_text(encoding="utf-8"))

        install_root = self.tmp / "installed"
        install_root.mkdir()
        installed = subprocess.run(
            ["bash", str(installer), "--dir", str(install_root)],
            text=True, capture_output=True, check=False
        )
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertTrue(
            (install_root / ".agents" / "skills" / "3d-print" / "SKILL.md").is_file()
        )

    def test_invalid_name_is_rejected_before_creating_files(self):
        result = self.run_init(
            "--name", "My_Skill", "--dir", str(self.tmp / "out")
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a valid skill name", result.stderr)
        self.assertFalse((self.tmp / "out").exists())

    def test_missing_option_value_is_rejected(self):
        result = self.run_init("--name")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires a value", result.stderr)

    def test_control_characters_in_description_are_rejected(self):
        result = self.run_init(
            "--name", "my-skill", "--description", "line one\nline two"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("control characters", result.stderr)
        self.assertFalse((self.tmp / "my-skill-skill").exists())

    def test_default_mode_is_local(self):
        result = self.run_init("--name", "plain-skill", "--dir", str(self.tmp / "project"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.tmp / "project" / ".agents" / "skills" / "plain-skill" / "SKILL.md").is_file())
        self.assertFalse((self.tmp / "project" / "plain-skill-skill").exists())

    def test_repo_and_local_are_mutually_exclusive(self):
        result = self.run_init("--name", "bad-mode", "--repo", "--local", "--dir", str(self.tmp / "out"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cannot be combined", result.stderr)
        self.assertFalse((self.tmp / "out").exists())

    def test_existing_destination_is_refused(self):
        args = ("--name", "my-skill", "--dir", str(self.tmp / "out"))
        first = self.run_init(*args)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_init(*args)
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("already exists", second.stderr)


if __name__ == "__main__":
    unittest.main()
