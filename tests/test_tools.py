from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import run_trigger_evals as runner  # noqa: E402


class TestTriggerRunner(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def make_adapter(self, body: str) -> Path:
        path = self.tmp / "adapter"
        path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        return path

    def test_cases_and_split_are_stable(self):
        cases = runner.load_cases()
        self.assertGreaterEqual(len(cases), 16)
        self.assertTrue(any(c["kind"] == "near-miss" for c in cases))
        dev, holdout = runner.split_cases(cases)
        self.assertEqual(len(dev) + len(holdout), len(cases))
        self.assertTrue(dev and holdout)

    def test_structured_selection_and_inconclusive_output(self):
        adapter = self.make_adapter(
            'python3 - <<\'PY\'\n'
            'import json, os\n'
            'print(json.dumps({"selected_skills": ["skill-forge"]}))\n'
            'PY\n'
        )
        result = runner.invoke(str(adapter), "prompt", "", "skill-forge")
        self.assertFalse(result["inconclusive"])
        self.assertEqual(result["selected_skills"], ["skill-forge"])

        broken = self.make_adapter("echo not-json\n")
        result = runner.invoke(str(broken), "prompt", "", "skill-forge")
        self.assertTrue(result["inconclusive"])
        self.assertIn("not JSON", result["reason"])


if __name__ == "__main__":
    unittest.main()
