from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPO_ROOT / "skills" / "skill-forge"
INIT = SKILL / "scripts" / "init.sh"


class TestUpgrade(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def generate(self, *extra: str) -> Path:
        result = subprocess.run(
            ["bash", str(INIT), "--repo", "--name", "my-skill", "--dir", str(self.tmp)] + list(extra),
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.tmp / "my-skill-skill"

    def test_fresh_repo_has_marker_and_no_updates(self):
        repo = self.generate("--description", "Use when testing.")
        marker = json.loads((repo / ".skill-forge-generated.json").read_text(encoding="utf-8"))
        self.assertEqual(marker["mode"], "repo")
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "upgrade.py"), str(repo), "--check"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No safe updates", result.stdout)

    def test_only_unmodified_generated_files_are_updated(self):
        repo = self.generate("--description", "Use when testing.")
        include = repo / "skills" / "my-skill" / "include"
        # A copy of the installed skill scripts is not needed: point at the
        # templates shipped by a copied skill-forge whose README changed.
        copied = self.tmp / "tool" / "skills" / "skill-forge"
        shutil.copytree(SKILL, copied, ignore=shutil.ignore_patterns("__pycache__"))
        tmpl = copied / "assets" / "repo-template" / "README.md.tmpl"
        tmpl.write_text(tmpl.read_text(encoding="utf-8") + "\nUpdated marker line.\n", encoding="utf-8")
        (repo / "install.sh").write_text("# locally customized\\n", encoding="utf-8")

        check = subprocess.run(
            [sys.executable, str(copied / "scripts" / "upgrade.py"), str(repo), "--check"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn("would update: README.md", check.stdout)
        self.assertIn("conflict (modified): install.sh", check.stdout)

        apply_result = subprocess.run(
            [sys.executable, str(copied / "scripts" / "upgrade.py"), str(repo), "--apply"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
        self.assertIn("Updated marker line.", (repo / "README.md").read_text(encoding="utf-8"))
        self.assertEqual((repo / "install.sh").read_text(encoding="utf-8"), "# locally customized\\n")
        backups = list((repo / ".skill-forge-backup").glob("*/README.md"))
        self.assertEqual(len(backups), 1)

    def test_legacy_apply_requires_explicit_file_selection(self):
        repo = self.generate("--description", "Use when testing.")
        (repo / ".skill-forge-generated.json").unlink()
        refused = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "upgrade.py"), str(repo), "--apply"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("--file", refused.stderr)
        selected = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "upgrade.py"), str(repo), "--apply", "--file", "README.md"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(selected.returncode, 0, selected.stderr)
        self.assertIn("replace: README.md", selected.stdout)
        self.assertTrue((repo / ".skill-forge-generated.json").is_file())


if __name__ == "__main__":
    unittest.main()
