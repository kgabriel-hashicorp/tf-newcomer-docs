"""Regression test for scripts/module_inventory.py. Run: python3 tests/test_module_inventory.py

Compares every section of the report, not just the checks, so a change that breaks
the resource listing (F22) or the counts fails here. Needs terraform-docs.
"""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "module_inventory.py"
FIXTURE = HERE / "fixture-module"


@unittest.skipUnless(shutil.which("terraform-docs"), "terraform-docs not installed")
class ModuleInventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE)],
                                 capture_output=True, text=True, check=True).stdout

    def section(self, name):
        part = self.out.split(f"== {name}", 1)[1]
        return part.split("\n== ", 1)[0]

    def test_counts(self):
        self.assertIn("variables 3 | outputs 1 | resources 2 | data sources 1 | unused variables 1", self.out)

    def test_resources_have_provider_prefix_and_count(self):
        lines = [l.split() for l in self.section("Resources and data sources").strip().splitlines()]
        self.assertEqual(sorted(lines), sorted([
            ["resource", "vault_mount.this", "always"],
            ["resource", "vault_jwt_auth_backend_role.this", "count:", "var.enable_role", "?", "1", ":", "0"],
            ["data", "vault_namespace.current", "always"],
        ]))

    def test_unused_input(self):
        rows = [l for l in self.section("Variables").splitlines() if "UNUSED" in l]
        self.assertEqual([r.split()[0] for r in rows], ["unused_input"])

    def test_outputs(self):
        self.assertEqual(self.section("Outputs").strip(), "mount_path")


if __name__ == "__main__":
    unittest.main()
