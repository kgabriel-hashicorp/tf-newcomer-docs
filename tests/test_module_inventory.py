"""Regression test for scripts/module_inventory.py. Run: python3 tests/test_module_inventory.py

Compares every section of the report, not just the checks, so a change that breaks
the resource listing (F22) or the counts fails here. Needs terraform-docs.
"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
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

    def run_on(self, files, *args):
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in files.items():
                f = Path(tmp) / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(text)
            p = subprocess.run([sys.executable, str(SCRIPT), tmp, *args], capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

    HEREDOC_MODULE = (
        'variable "n" {\n  type    = number\n  default = 0\n}\n\n'
        'variable "policy" {\n  type    = string\n  default = <<EOT\n{\n  "a": "b|c"\n}\nEOT\n}\n\n'
        'variable "db_password" {\n  type      = string\n  sensitive = true\n}\n\n'
        'resource "terraform_data" "p" {\n  input = <<EOT\n{\n}\nEOT\n  count = var.n\n}\n\n'
        'output "p" {\n  value = [var.policy, var.db_password]\n  sensitive = true\n}\n')

    def test_heredoc_does_not_end_a_block(self):
        """A '}' at column 0 inside a heredoc isn't the end of the resource, so count is still seen."""
        code, out = self.run_on({"main.tf": self.HEREDOC_MODULE})
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"resource terraform_data\.p\s+count: var\.n")

    def test_tables_keep_one_row_per_input(self):
        """A multi-line default doesn't split its table row, and sensitive inputs are marked."""
        code, out = self.run_on({"main.tf": self.HEREDOC_MODULE}, "--tables")
        rows = [l for l in out.split("## Outputs")[0].splitlines() if l.startswith("| ") and not l.startswith(("| Name", "| ---"))]
        self.assertEqual([r.split("|")[1].strip() for r in rows], ["n", "policy", "db_password"])
        self.assertIn("(long string: see the variable)", out)
        self.assertIn("| db_password |  Sensitive. |", out)

    def test_secrets_found_outside_caller_folders(self):
        """An example that doesn't call the module, and its tfvars, are still scanned."""
        code, out = self.run_on({"main.tf": 'variable "x" {\n  type    = string\n  default = ""\n}\n\noutput "x" {\n  value = var.x\n}\n',
                                 "examples/other/main.tf": 'provider "aws" {\n  secret_key = "abcd1234abcd1234"\n}\n',
                                 "examples/other/x.auto.tfvars": 'x = "y"\n'})
        secrets = out.split("== Exposed secrets", 1)[1]
        self.assertIn("examples/other/main.tf:2 credential-like literal", secrets)
        self.assertIn("x.auto.tfvars", secrets)
        self.assertNotIn("abcd1234abcd1234", out)

    def test_credential_named_variable_defaults(self):
        """db_password with a literal default is flagged; tls_secret_name and http_tokens are settings."""
        var = 'variable "%s" {\n  type    = string\n  default = "%s"\n}\n\n'
        code, out = self.run_on({"main.tf": var % ("db_password", "P@ssw0rd!") + var % ("tls_secret_name", "wildcard-tls")
                                 + var % ("http_tokens", "required")
                                 + 'output "x" {\n  value = [var.db_password, var.tls_secret_name, var.http_tokens]\n}\n'})
        secrets = out.split("== Exposed secrets", 1)[1]
        self.assertEqual(secrets.count("CHECK"), 1, secrets)
        self.assertIn("main.tf:1 literal default on a credential-named variable", secrets)

    def test_secret_defaults_are_never_printed(self):
        """A credential in a default must not reach the report or the tables that go into a README."""
        token = "hvs." + "Ab1" * 10
        files = {"main.tf": (
            'variable "vault_token" {\n  type    = string\n  default = "%s"\n}\n\n' % token
            + 'variable "db_password" {\n  type      = string\n  sensitive = true\n  default   = "Sup3r-S3cret!"\n}\n\n'
            + 'variable "region" {\n  type    = string\n  default = "us-east-1"\n}\n\n'
            + 'resource "terraform_data" "x" {\n  for_each = { a = "%s" }\n  input    = [var.vault_token, var.db_password, var.region]\n}\n' % token)}
        for args in ((), ("--tables",)):
            code, out = self.run_on(files, *args)
            self.assertEqual(code, 0, out)
            self.assertNotIn(token, out)
            self.assertNotIn("Sup3r-S3cret!", out)
            self.assertIn("(hidden: sensitive)", out)
            self.assertIn('"us-east-1"', out)  # ordinary defaults are still shown

    def test_outputs(self):
        self.assertEqual(self.section("Outputs").strip(), "mount_path")


if __name__ == "__main__":
    unittest.main()
