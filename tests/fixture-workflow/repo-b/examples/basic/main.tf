provider "vault" {}

resource "vault_aws_secret_backend_role" "reader" {
  backend = "aws"
  name    = "s3-reader"
}
