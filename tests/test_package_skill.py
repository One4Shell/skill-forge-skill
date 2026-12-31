from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_PATH = REPO_ROOT / "skills" / "skill-forge" / "scripts" / "package_skill.py"

_spec = importlib.util.spec_from_file_location("package_under_test", PACKAGE_PATH)
package = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(package)


class TestPackageSkill(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def make_skill(
        self,
        name: str = "my-skill",
        frontmatter_name: str | None = None,
        description: str = "Does useful work. Use this when the user asks for it.",
    ) -> Path:
        skill_dir = self.tmp / name
        skill_dir.mkdir(parents=True)
        fm_name = frontmatter_name or name
        quoted = description.replace("'", "''")
        (skill_dir / "SKILL.md").write_text(
            f"---\nname: {fm_name}\ndescription: '{quoted}'\n---\n\n"
            "Read `references/guide.md` and use `scripts/tool.sh`.\n",
            encoding="utf-8",
        )
        (skill_dir / "references").mkdir()
        (skill_dir / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
        (skill_dir / "scripts").mkdir()
        (skill_dir / "scripts" / "tool.sh").write_text(
            "#!/usr/bin/env bash\n", encoding="utf-8"
        )
        return skill_dir

    def run_cli(self, args: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = package.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_valid_archive_is_rooted_and_excludes_junk(self):
        skill_dir = self.make_skill()
        (skill_dir / "__pycache__").mkdir()
        (skill_dir / "__pycache__" / "leftover.pyc").write_bytes(b"\x00")
        (skill_dir / "scripts" / "stale.pyc").write_bytes(b"\x00")
        (skill_dir / "scripts" / "cache.pyo").write_bytes(b"\x00")
        (skill_dir / ".DS_Store").write_bytes(b"\x00")
        (skill_dir / "references" / ".gitkeep").write_text("", encoding="utf-8")
        (skill_dir / ".git").mkdir()
        (skill_dir / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        out_dir = self.tmp / "dist"
        out_dir.mkdir()
        out_path = out_dir / "my-skill.skill"

        code, stdout, stderr = self.run_cli(
            [str(skill_dir), "--out", str(out_path)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("Wrote", stdout)
        with zipfile.ZipFile(out_path) as zf:
            names = sorted(zf.namelist())
        self.assertEqual(
            names,
            [
                "my-skill/SKILL.md",
                "my-skill/references/guide.md",
                "my-skill/scripts/tool.sh",
            ],
        )

    def test_symlinks_and_secret_files_are_excluded(self):
        skill_dir = self.make_skill()
        outside = self.tmp / "outside.txt"
        outside.write_text("private content", encoding="utf-8")
        (skill_dir / "notes.txt").symlink_to(outside)
        (skill_dir / "assets").mkdir()
        (skill_dir / "assets" / "logo.bin").write_bytes(b"\x00")
        (skill_dir / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
        (skill_dir / ".env.example").write_text("TOKEN=\n", encoding="utf-8")
        (skill_dir / "key.pem").write_text("secret\n", encoding="utf-8")
        out_path = self.tmp / "out.skill"

        code, stdout, stderr = self.run_cli(
            [str(skill_dir), "--out", str(out_path), "--allow-invalid"]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("Skipping symlink", stderr)
        self.assertIn("Skipping possible secret", stderr)
        with zipfile.ZipFile(out_path) as zf:
            names = sorted(zf.namelist())
            archived = "".join(
                zf.read(name).decode("utf-8", "ignore")
                for name in names
            )
        self.assertNotIn("my-skill/notes.txt", names)
        self.assertNotIn("my-skill/.env", names)
        self.assertNotIn("my-skill/key.pem", names)
        self.assertIn("my-skill/.env.example", names)
        self.assertIn("my-skill/assets/logo.bin", names)
        self.assertNotIn("private content", archived)
        self.assertIn("Wrote", stdout)

    def test_default_output_path_is_sibling_archive(self):
        skill_dir = self.make_skill()
        code, _, stderr = self.run_cli([str(skill_dir)])
        self.assertEqual(code, 0, stderr)
        self.assertTrue((self.tmp / "my-skill.skill").is_file())

    def test_invalid_skill_is_refused_unless_allowed(self):
        skill_dir = self.make_skill(frontmatter_name="wrong-name")
        out_path = self.tmp / "out.skill"
        code, _, stderr = self.run_cli([str(skill_dir), "--out", str(out_path)])
        self.assertEqual(code, 1)
        self.assertIn("skill validation failed", stderr)
        self.assertFalse(out_path.exists())

        code, _, stderr = self.run_cli(
            [str(skill_dir), "--out", str(out_path), "--allow-invalid"]
        )
        self.assertEqual(code, 0, stderr)
        self.assertTrue(out_path.is_file())

    def test_output_inside_skill_directory_is_refused(self):
        skill_dir = self.make_skill()
        out_path = skill_dir / "dist" / "my-skill.skill"
        code, _, stderr = self.run_cli([str(skill_dir), "--out", str(out_path)])
        self.assertEqual(code, 1)
        self.assertIn("outside the skill directory", stderr)
        self.assertFalse(out_path.exists())

    def test_existing_archive_requires_force(self):
        skill_dir = self.make_skill()
        out_path = self.tmp / "out.skill"
        code, _, stderr = self.run_cli([str(skill_dir), "--out", str(out_path)])
        self.assertEqual(code, 0, stderr)

        code, _, stderr = self.run_cli([str(skill_dir), "--out", str(out_path)])
        self.assertEqual(code, 1)
        self.assertIn("--force", stderr)

        code, _, stderr = self.run_cli(
            [str(skill_dir), "--out", str(out_path), "--force"]
        )
        self.assertEqual(code, 0, stderr)
        self.assertTrue(out_path.is_file())

    def test_missing_skill_md_is_refused(self):
        empty_dir = self.tmp / "empty"
        empty_dir.mkdir()
        code, _, stderr = self.run_cli([str(empty_dir)])
        self.assertEqual(code, 1)
        self.assertIn("has no SKILL.md", stderr)


if __name__ == "__main__":
    unittest.main()
