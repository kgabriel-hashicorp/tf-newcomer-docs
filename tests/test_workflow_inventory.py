"""Regression test for scripts/workflow_inventory.py. Run: python3 tests/test_workflow_inventory.py

The fixture is two repos: repo-a sets up a Vault namespace, JWT auth and the AWS secrets engine
with an s3-reader role; repo-b defines s3-reader again, plus a role on a mount nobody defines.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "workflow_inventory.py"
FIX = HERE / "fixture-workflow"


class WorkflowInventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = subprocess.run([sys.executable, str(SCRIPT), str(FIX / "repo-a"), str(FIX / "repo-b")],
                                 capture_output=True, text=True, check=True).stdout

    def section(self, name):
        return self.out.split(f"== {name}", 1)[1].split("\n== ", 1)[0]

    def test_roots_and_workspace(self):
        self.assertIn("== Roots (3)", self.out)
        self.assertIn("workspace: example-org / config / admin", self.out)

    def test_namespaces_join_provider_and_resource(self):
        self.assertRegex(self.out, r"mount\s+jwt-tfc  ns=admin/team")
        self.assertRegex(self.out, r"mount\s+aws  ns=admin/team  vault_aws_secret_backend.aws \(provider default\)")
        self.assertRegex(self.out, r"namespace\s+admin/team")

    def test_var_defaults_resolve_and_comments_drop(self):
        self.assertIn("role         aws/s3-reader  ns=<unset>  vault_aws_secret_backend_role.reader (default), assumed_role, default_sts_ttl 900  [", self.out)

    def test_required_variable_is_unresolved(self):
        self.assertIn("iam_user     ?var.user_name", self.out)

    def test_duplicate_across_repos(self):
        dup = self.section("DUPLICATE")
        self.assertIn("POSSIBLE DUPLICATE: role aws/s3-reader", dup)
        self.assertEqual(dup.count("repo-"), 2)  # repo-a and repo-b, not the skipped example

    def test_missing_mount(self):
        self.assertIn("mount gcp-missing (ns=<unset>) used by vault_aws_secret_backend_role.orphan", self.section("NO DEFINITION"))

    def test_module_folders_and_examples_skipped(self):
        self.assertIn("Module folders, not inventoried (1)", self.out)
        self.assertNotIn("examples/basic", self.out)

    def test_root_credentials_set_by_terraform(self):
        creds = self.section("ROOT CREDENTIALS")
        self.assertIn("mount aws (ns=admin/team) by vault_aws_secret_backend.aws in ", creds)
        self.assertIn("repo-a/secrets: sets access_key, secret_key  [main.tf:", creds)
        self.assertEqual(len(creds.strip().splitlines()), 2)  # heading tail + one mount

    def test_not_in_git_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(FIX / "repo-a", Path(tmp) / "repo-a")
            out = subprocess.run([sys.executable, str(SCRIPT), str(Path(tmp) / "repo-a")],
                                 capture_output=True, text=True, check=True).stdout
        self.assertIn("repo: not in a git repo", out)

    def test_repo_remote_and_browse_url(self):
        """A root in a monorepo folder gets its remote, path in the repo and a GitHub browse URL."""
        with tempfile.TemporaryDirectory() as tmp:
            mono = Path(tmp) / "modules-repo"
            shutil.copytree(FIX / "repo-b", mono / "aws-creds")
            git = ["git", "-C", str(mono)]
            subprocess.run(git + ["init", "-q", "-b", "main"], check=True)
            subprocess.run(git + ["remote", "add", "origin", "git@github.com:example-org/modules-repo.git"], check=True)
            out = subprocess.run([sys.executable, str(SCRIPT), str(mono / "aws-creds")],
                                 capture_output=True, text=True, check=True).stdout
        self.assertIn("repo: git@github.com:example-org/modules-repo.git  branch: main  path: aws-creds/iam", out)
        self.assertIn("url: https://github.com/example-org/modules-repo/tree/main/aws-creds/iam", out)

    def test_no_secrets(self):
        self.assertEqual(self.section("Exposed secrets").strip().splitlines()[-1], "none found")


if __name__ == "__main__":
    unittest.main()
