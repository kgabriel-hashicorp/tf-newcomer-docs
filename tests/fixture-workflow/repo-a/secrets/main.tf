provider "vault" {
  namespace = "admin"
}

variable "access_key" {
  type      = string
  sensitive = true
}

variable "secret_key" {
  type      = string
  sensitive = true
}

resource "vault_aws_secret_backend" "aws" {
  namespace  = "team"
  access_key = var.access_key
  secret_key = var.secret_key
}

resource "vault_aws_secret_backend_role" "reader" {
  namespace       = "team"
  backend         = "aws"
  name            = "s3-reader"
  credential_type = "assumed_role"
  role_arns       = ["arn:aws:iam::123456789012:role/demo-s3-reader"]
}
