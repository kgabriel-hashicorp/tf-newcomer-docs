"""Each script must survive a non-UTF-8 stdout, as on Windows when an agent reads it through a pipe.
Run: python3 tests/test_windows_output.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
TEXT = "Région → where it lives — café"


def run(script, *args):
    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, env=env, timeout=120)


class WindowsOutputTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "main.tf").write_text(
            f'variable "region" {{\n  type        = string\n  description = "{TEXT}"\n}}\n'
            'resource "vault_mount" "this" {\n  path = var.region\n  type = "kv"\n}\n', encoding="utf-8")
        (self.tmp / "README.md").write_text(f"# {TEXT}\n\n```mermaid\nflowchart LR\n  a[\"{TEXT}\"] --> b\n```\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    @unittest.skipUnless(shutil.which("terraform-docs"), "terraform-docs not installed")
    def test_module_inventory_tables(self):
        p = run("module_inventory.py", str(self.tmp), "--tables")
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertIn(TEXT, p.stdout.decode("utf-8"))

    def test_workflow_inventory(self):
        (self.tmp / "providers.tf").write_text('provider "vault" {}\n', encoding="utf-8")
        p = run("workflow_inventory.py", str(self.tmp))
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))

    def test_check_diagrams(self):
        p = run("check_diagrams.py", str(self.tmp))
        self.assertNotIn(b"UnicodeEncodeError", p.stderr)
        self.assertNotIn(b"Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
