"""Black-box tests. All writes go into disposable Git working trees."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "runarc.py"
SOURCE = """import unittest
from pathlib import Path
class Demo(unittest.TestCase):
    def test_a(self): self.assertTrue(True)
    def test_b(self): self.assertEqual(2 + 2, 4)
    def test_bad(self): self.fail('intentionally broken')
    @unittest.skip('not available')
    def test_skip(self): pass
    def test_write(self): Path('extra.txt').write_text('side effect')
    def test_print(self):
        print('3 passed')
        self.fail()
    def test_expected(self): pass
"""
BASE = {"First": "test_demo.Demo.test_a", "Second": "test_demo.Demo.test_b"}


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copyfile(CLI, self.root / "runarc.py")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "test_demo.py").write_text(SOURCE)
        self.plan(BASE)

    def plan(self, data):
        (self.root / "runarc.json").write_text(json.dumps(data))

    def cli(self, code, message, *args):
        p = subprocess.run([sys.executable, "runarc.py", *args], cwd=self.root,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(code, p.returncode, p.stdout)
        self.assertIn(message, p.stdout)
        return p.stdout

    def approve(self):
        self.cli(0, "APPROVED", "approve")

    def test_happy_path_and_new_file(self):
        self.cli(1, "REVIEW", "run")
        self.approve()
        self.cli(1, "MISSING", "verify")
        self.cli(0, "VERIFIED  2/2", "run")
        self.cli(0, "VERIFIED  2/2", "verify")
        (self.root / "new.py").write_text("# untracked")
        self.cli(1, "STALE", "verify")

    def test_ignored_output(self):
        (self.root / ".gitignore").write_text("extra.txt\n")
        self.plan({"Writes": "test_demo.Demo.test_write"})
        self.approve()
        self.cli(0, "VERIFIED", "run")

    def test_failed_run_replaces_prior_success(self):
        self.approve()
        self.cli(0, "VERIFIED", "run")
        for key in BASE.values():
            self.cli(1, "BLOCKED  1/2", "run", "--only", key)
        self.cli(1, "BLOCKED  1/2", "verify")

    def test_review_on_shrinking_plan(self):
        self.approve()
        self.cli(0, "VERIFIED", "run")
        self.plan({"First": BASE["First"]})
        self.cli(1, "Second:", "verify")
        self.cli(1, "REVIEW", "run")
        self.approve()
        self.cli(1, "MISSING", "verify")

    def test_edit_tracked_source(self):
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.approve()
        self.cli(0, "VERIFIED", "run")
        (self.root / "test_demo.py").write_text(SOURCE + "\n# edit\n")
        self.cli(1, "STALE", "verify")

    def test_change_during_run(self):
        self.plan({"Writes": "test_demo.Demo.test_write"})
        self.approve()
        self.cli(1, "STALE", "run")
        self.cli(1, "MISSING", "verify")

    def test_missing_skipped_failed_printed(self):
        for suffix in ("nonexistent", "skip", "bad", "print"):
            with self.subTest(suffix):
                self.plan({"Case": "test_demo.Demo.test_" + suffix})
                self.approve()
                self.cli(1, "BLOCKED", "run")

    def test_empty_duplicate_invalid(self):
        for doc in ("{}", '{"a":"t","a":"u"}', '{"a":"t","b":"t"}', '{"a":"x","b":"y::z"}'):
            (self.root / "runarc.json").write_text(doc)
            self.cli(2, "ERROR", "approve")

    def test_duplicate_selector(self):
        self.approve()
        self.cli(2, "at most once", "run", "--only", BASE["First"], BASE["First"])

    def test_success_message_with_no_tests(self):
        (self.root / "test_demo.py").write_text("print('3 passed')\n")
        self.approve()
        self.cli(1, "BLOCKED  0/2", "run")

    @unittest.skipUnless(importlib.util.find_spec("pytest"), "install pytest to run this adapter test")
    def test_pytest(self):
        (self.root / "test_sample.py").write_text("""import pytest
def test_a(): pass
def test_b(): assert False
def test_skip(): pytest.skip("later")
@pytest.mark.xfail
def test_xpass(): pass
@pytest.mark.parametrize("x", [2, 3])
def test_param(x): assert x > 1
""")
        def pytest_plan(*ids):
            self.plan({k: "test_sample.py::test_" + k for k in ids})
            self.approve()
        pytest_plan("a", "param[2]")
        self.cli(0, "VERIFIED  2/2", "run")
        self.cli(0, "VERIFIED  2/2", "verify")
        for suffix in ("b", "skip", "xpass", "missing"):
            with self.subTest(suffix):
                pytest_plan(suffix)
                self.cli(1, "BLOCKED", "run")


if __name__ == "__main__":
    unittest.main()
