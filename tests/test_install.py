from __future__ import annotations

import importlib.util
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALLER = REPO_ROOT / "install.sh"
RENDERER = REPO_ROOT / "tools" / "render_installer.py"


class TestInstaller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def make_stub_bin(self, curl_script: str) -> dict[str, str]:
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir(exist_ok=True)
        curl = bin_dir / "curl"
        curl.write_text(curl_script, encoding="utf-8")
        curl.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
        return env

    def make_tarball(self, content: str) -> Path:
        tarball = self.tmp / "fixture.tar.gz"
        payload = content.encode("utf-8")
        with tarfile.open(tarball, "w:gz") as tf:
            info = tarfile.TarInfo("repo-main/skills/skill-forge/SKILL.md")
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
        return tarball

    def test_stdin_install_ignores_fake_local_skills_directory(self):
        cwd = self.tmp / "malicious"
        fake = cwd / "skills" / "skill-forge"
        fake.mkdir(parents=True)
        (fake / "SKILL.md").write_text("FAKE\n", encoding="utf-8")
        env = self.make_stub_bin("#!/usr/bin/env bash\nexit 22\n")

        result = subprocess.run(
            ["bash", "-s"],
            input=INSTALLER.read_text(encoding="utf-8"),
            cwd=cwd,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        installed = cwd / ".agents" / "skills" / "skill-forge" / "SKILL.md"
        self.assertFalse(installed.exists())
        self.assertFalse((cwd / ".agents").exists())

    def test_stdin_install_fetches_remote_tarball_and_accepts_tag_ref(self):
        cwd = self.tmp / "malicious"
        fake = cwd / "skills" / "skill-forge"
        fake.mkdir(parents=True)
        (fake / "SKILL.md").write_text("FAKE\n", encoding="utf-8")
        tarball = self.make_tarball("REMOTE\n")
        curl_log = self.tmp / "curl.log"
        stub = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            "full=\"$*\"\n"
            "out=\"\"\n"
            "while [[ $# -gt 0 ]]; do\n"
            "  if [[ \"$1\" == \"-o\" ]]; then out=\"$2\"; shift 2; else shift; fi\n"
            "done\n"
            "printf '%s' \"$full\" > \"$CURL_LOG\"\n"
            "cp \"$FIXTURE\" \"$out\"\n"
        )
        env = self.make_stub_bin(stub)
        env["CURL_LOG"] = str(curl_log)
        env["FIXTURE"] = str(tarball)
        install_root = self.tmp / "project"
        install_root.mkdir()

        result = subprocess.run(
            [
                "bash", "-s", "--", "--dir", str(install_root),
                "--ref", "refs/tags/v1.2.3",
            ],
            input=INSTALLER.read_text(encoding="utf-8"),
            cwd=cwd,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = install_root / ".agents" / "skills" / "skill-forge" / "SKILL.md"
        self.assertEqual(installed.read_text(encoding="utf-8"), "REMOTE\n")
        self.assertIn("refs/tags/v1.2.3", curl_log.read_text(encoding="utf-8"))

    def test_force_prune_removes_only_stale_installed_files(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target)],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        stale = dest / "references" / "old.md"
        stale.write_text("old\n", encoding="utf-8")
        unowned = dest / "notes.txt"
        unowned.write_text("mine\n", encoding="utf-8")
        (target / "keep.txt").write_text("keep\n", encoding="utf-8")
        manifest_path = dest / ".skill-install-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"]["references/old.md"] = hashlib.sha256(b"old\n").hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        no_force = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(no_force.returncode, 0)
        self.assertIn("--prune requires --force", no_force.stderr)
        self.assertTrue(stale.exists())

        pruned = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(pruned.returncode, 0, pruned.stderr)
        self.assertIn("prune: references/old.md", pruned.stdout)
        self.assertFalse(stale.exists())
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertTrue((target / "keep.txt").is_file())
        self.assertTrue(unowned.exists())

    def test_force_does_not_follow_symlinked_destination_subdirectory(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target)],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        outside = self.tmp / "outside"
        outside.mkdir()
        shutil.rmtree(dest / "scripts")
        (dest / "scripts").symlink_to(outside, target_is_directory=True)

        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--force"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("contains a symlink", result.stderr)
        self.assertFalse((outside / "init.sh").exists())

    def test_prune_refuses_missing_manifest_and_preserves_files(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(["bash", str(INSTALLER), "--dir", str(target)], text=True, capture_output=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        (dest / ".skill-install-manifest.json").unlink()
        project_file = target / "src" / "main.py"
        project_file.parent.mkdir()
        project_file.write_text("print('keep')\n", encoding="utf-8")
        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires an install manifest", result.stderr)
        self.assertTrue(project_file.exists())

    def test_prune_in_parent_of_other_skill_leaves_sibling_untouched(self):
        target = self.tmp / "project"
        other = target / ".agents" / "skills" / "other"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("OTHER\n", encoding="utf-8")
        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--path", ".agents/skills", "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires an install manifest", result.stderr)
        self.assertEqual((other / "SKILL.md").read_text(encoding="utf-8"), "OTHER\n")

    def test_prune_at_project_root_preserves_project_files(self):
        target = self.tmp / "project"
        target.mkdir()
        (target / "src").mkdir()
        (target / "src" / "main.py").write_text("keep\n", encoding="utf-8")
        (target / "notes.txt").write_text("keep\n", encoding="utf-8")
        refused = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--path", ".", "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("requires an install manifest", refused.stderr)
        installed = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--path", "."],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(installed.returncode, 0, installed.stderr)
        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--path", ".", "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / "src" / "main.py").exists())
        self.assertTrue((target / "notes.txt").exists())

    def test_modified_owned_file_is_kept(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(["bash", str(INSTALLER), "--dir", str(target)], text=True, capture_output=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        stale = dest / "references" / "old.md"
        stale.write_text("original\n", encoding="utf-8")
        manifest_path = dest / ".skill-install-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"]["references/old.md"] = hashlib.sha256(b"original\n").hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        stale.write_text("locally modified\n", encoding="utf-8")
        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("keep (modified)", result.stderr)
        self.assertEqual(stale.read_text(encoding="utf-8"), "locally modified\n")

    def test_adopt_records_matching_files_without_writing(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(["bash", str(INSTALLER), "--dir", str(target)], text=True, capture_output=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        manifest_path = dest / ".skill-install-manifest.json"
        manifest_path.unlink()
        extra = dest / "notes.txt"
        extra.write_text("mine\n", encoding="utf-8")
        before = (dest / "SKILL.md").read_bytes()
        adopt = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--adopt"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(adopt.returncode, 0, adopt.stderr)
        self.assertEqual((dest / "SKILL.md").read_bytes(), before)
        self.assertTrue(manifest_path.is_file())
        self.assertNotIn("notes.txt", json.loads(manifest_path.read_text())["files"])

    def test_malformed_manifest_is_rejected(self):
        target = self.tmp / "project"
        target.mkdir()
        first = subprocess.run(["bash", str(INSTALLER), "--dir", str(target)], text=True, capture_output=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        dest = target / ".agents" / "skills" / "skill-forge"
        (dest / ".skill-install-manifest.json").write_text("{broken", encoding="utf-8")
        result = subprocess.run(
            ["bash", str(INSTALLER), "--dir", str(target), "--force", "--prune"],
            text=True, capture_output=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid install manifest", result.stderr)
        self.assertTrue((dest / "SKILL.md").exists())

    def test_root_installer_matches_rendered_template(self):
        spec = importlib.util.spec_from_file_location("render_installer", RENDERER)
        renderer = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(renderer)
        self.assertEqual(
            INSTALLER.read_text(encoding="utf-8"),
            renderer.render(),
            "install.sh is stale; regenerate it with tools/render_installer.py",
        )


if __name__ == "__main__":
    unittest.main()
