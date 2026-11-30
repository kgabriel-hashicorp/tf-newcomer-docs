provider "vault" {
  namespace = "admin"
}

resource "vault_aws_secret_backend" "aws" {
  namespace = "team"
}

resource "vault_aws_secret_backend_role" "reader" {
  namespace       = "team"
  backend         = "aws"
  name            = "s3-reader"
  credential_type = "assumed_role"
  role_arns       = ["arn:aws:iam::123456789012:role/demo-s3-reader"]
}
