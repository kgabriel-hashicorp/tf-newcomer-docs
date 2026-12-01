"""Regression test for scripts/module_inventory.py. Run: python3 tests/test_module_inventory.py

Compares every section of the report, not just the checks, so a change that breaks
the resource listing (F22) or the counts fails here. Needs terraform-docs.
"""
import hashlib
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
        readme = FIXTURE / "README.md"
        cls.readme_before = hashlib.sha256(readme.read_bytes()).hexdigest()
        cls.out = subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE)],
                                 capture_output=True, text=True, check=True).stdout
        cls.readme_after = hashlib.sha256(readme.read_bytes()).hexdigest()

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

    def test_injecting_terraform_docs_config_leaves_readme_alone(self):
        """F38: the fixture's .terraform-docs.yml injects into README.md; the script must not."""
        self.assertEqual(self.readme_before, self.readme_after)

    def test_caller_states(self):
        """F39: the module itself is ok, an existing sibling is other, a missing folder is BROKEN."""
        states = {l.split()[0]: l for l in self.section("Example callers").strip().splitlines() if "source =" in l}
        self.assertIn('source = "../.."', states["ok"])
        self.assertIn("fixture-module-sibling", states["other"])
        self.assertIn("does-not-exist", states["BROKEN"])

    def test_local_module_calls_are_listed(self):
        """F48: resources inside a called local module aren't counted, so the report names the module."""
        self.assertIn('module.sibling  source = "../fixture-module-sibling"', self.section("Local modules it calls"))

    def test_copied_module_signs(self):
        """F48: a copyright header or a LICENSE file marks a vendored module; the plain fixture has neither."""
        self.assertIn("no signs found", self.section("Copied from a public module?"))
        out = subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE.parent / "fixture-module-sibling")],
                             capture_output=True, text=True, check=True).stdout
        copied = out.split("== Copied from a public module?", 1)[1].split("\n== ", 1)[0]
        self.assertIn("copyright header in a .tf file: Example Upstream Inc.", copied)
        self.assertIn("ships its own LICENSE file", copied)

    def test_outputs(self):
        self.assertEqual(self.section("Outputs").strip(), "mount_path")


if __name__ == "__main__":
    unittest.main()
