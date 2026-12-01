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

    def run_on(self, files, *extra_paths, git_remote=None):
        """Run the script on a temporary tree: files maps relative paths to contents."""
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in files.items():
                f = Path(tmp) / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(text)
            if git_remote:
                subprocess.run(["git", "-C", tmp, "init", "-q", "-b", "main"], check=True)
                subprocess.run(["git", "-C", tmp, "remote", "add", "origin", git_remote], check=True)
            p = subprocess.run([sys.executable, str(SCRIPT), tmp, *[str(Path(tmp) / e) for e in extra_paths]],
                               capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

    def test_one_line_blocks_and_heredocs(self):
        """A one-line provider block makes a root; a '}' at column 0 in a heredoc doesn't end the block."""
        code, out = self.run_on({"root/main.tf": (
            'provider "vault" {}\n\n'
            'resource "vault_policy" "p" {\n  policy = <<EOT\npath "kv/*" {\n  capabilities = ["read"]\n}\nEOT\n  name   = "reader"\n}\n\n'
            'resource "vault_mount" "kv" {\n  path = "kv" // the team mount\n  type = "kv"\n}\n')})
        self.assertEqual(code, 0)
        self.assertIn("== Roots (1)", out)
        self.assertRegex(out, r"policy\s+reader  ")
        self.assertRegex(out, r"mount\s+kv  ")  # the // comment is dropped, so it isn't a guess (~kv)

    def test_role_without_backend_uses_the_default_mount(self):
        code, out = self.run_on({"root/main.tf": (
            'provider "vault" {}\n\nresource "vault_jwt_auth_backend" "j" {}\n\n'
            'resource "vault_jwt_auth_backend_role" "r" {\n  role_name  = "ci"\n  user_claim = "sub"\n}\n')})
        self.assertRegex(out, r"role\s+jwt/ci  .*provider default mount")
        self.assertEqual(out.split("== NO DEFINITION", 1)[1].split("\n== ", 1)[0].strip().splitlines()[-1], "none found")

    def test_remote_credentials_are_not_printed(self):
        code, out = self.run_on({"root/main.tf": 'provider "vault" {}\n'},
                                git_remote="https://deploy:not-a-real-token@github.com/example-org/infra.git")
        self.assertNotIn("not-a-real-token", out)
        self.assertIn("repo: https://github.com/example-org/infra.git", out)

    def test_browse_url_only_for_known_hosts(self):
        code, out = self.run_on({"root/main.tf": 'provider "vault" {}\n'},
                                git_remote="git@bitbucket.org:example-org/infra.git")
        self.assertNotIn("url:", out)

    def test_overlapping_paths_and_unnamed_objects_are_not_duplicates(self):
        files = {"a/main.tf": 'provider "aws" {}\n\nresource "aws_iam_role" "one" {\n  name_prefix = "a-"\n}\n\n'
                              'resource "aws_iam_role" "two" {\n  name_prefix = "b-"\n}\n\nresource "aws_iam_role" "named" {\n  name = "ci"\n}\n'}
        code, out = self.run_on(files, "a")  # the folder is passed twice: as the tree and by itself
        self.assertEqual(out.split("== DUPLICATE", 1)[1].split("\n== ", 1)[0].strip().splitlines()[-1], "none found")

    def test_no_roots_is_an_error(self):
        code, out = self.run_on({"mod/main.tf": 'variable "x" {}\n'})
        self.assertEqual(code, 1)
        self.assertIn("No Terraform roots found", out)

    def test_remote_backend_workspace(self):
        code, out = self.run_on({"root/main.tf": (
            'terraform {\n  backend "remote" {\n    organization = "example-org"\n    workspaces {\n      name = "vault-admin"\n    }\n  }\n}\n')})
        self.assertIn("workspace: example-org / vault-admin (remote backend)", out)

    def test_sensitive_variable_values_are_hidden(self):
        token = "hvs." + "Ab1" * 10
        code, out = self.run_on({"root/main.tf": (
            'provider "tfe" {}\n\n'
            'resource "tfe_variable" "addr" {\n  key   = "TFC_VAULT_ADDR"\n  value = "https://vault.example.com"\n}\n\n'
            'resource "tfe_variable" "tok" {\n  key       = "TFC_VAULT_CUSTOM"\n  value     = "%s"\n  sensitive = true\n}\n\n' % token
            + 'resource "tfe_variable" "named" {\n  key   = "TFC_WORKLOAD_TOKEN"\n  value = "plain-looking-value"\n}\n')})
        self.assertNotIn(token, out)
        self.assertNotIn("plain-looking-value", out)
        self.assertIn("TFC_VAULT_ADDR  = https://vault.example.com", out)
        self.assertEqual(out.count("= <hidden>"), 2)

    def test_long_lines_do_not_hang(self):
        """A line of 200,000 spaces used to take minutes in the attribute regex."""
        files = {"root/main.tf": 'provider "vault" {}\n\nresource "vault_mount" "m" {\n  path ' + " " * 200000 + '= "x"' + " " * 200000 + "#\n}\n"}
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "root" / "main.tf"
            f.parent.mkdir()
            f.write_text(files["root/main.tf"])
            p = subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True, timeout=20)
        self.assertEqual(p.returncode, 0)

    def test_reference_to_a_mount_resolves_so_duplicates_are_found(self):
        """One root names the mount by reference (vault_x.y.path), the other by a literal: same role."""
        mount = 'provider "vault" {\n  namespace = "apps"\n}\n\nresource "vault_aws_secret_backend" "aws" {\n  path = "aws"\n}\n\n'
        role = 'resource "vault_aws_secret_backend_role" "deploy" {\n  backend         = %s\n  name            = "deploy"\n  credential_type = "assumed_role"\n}\n'
        code, out = self.run_on({"a/main.tf": mount + role % "vault_aws_secret_backend.aws.path",
                                 "b/main.tf": 'provider "vault" {\n  namespace = "apps"\n}\n\n' + role % '"aws"'})
        self.assertRegex(out, r"role\s+aws/deploy  ns=apps  vault_aws_secret_backend_role\.deploy \(from vault_aws_secret_backend\.aws\)")
        self.assertIn("DUPLICATE: role aws/deploy", out)
        self.assertEqual(out.split("== NO DEFINITION", 1)[1].split("\n== ", 1)[0].strip().splitlines()[-1], "none found")

    def test_no_secrets(self):
        self.assertEqual(self.section("Exposed secrets").strip().splitlines()[-1], "none found")


if __name__ == "__main__":
    unittest.main()
