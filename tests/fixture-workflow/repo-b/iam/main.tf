variable "vault_namespace" {
  type    = string
  default = null
}

variable "mount" {
  type    = string
  default = "aws"
}

variable "user_name" {
  type = string
}

provider "vault" {
  namespace = var.vault_namespace
}

resource "aws_iam_user" "vault" {
  name = var.user_name
}

resource "aws_iam_role" "reader" {
  name = "demo-s3-reader"
}

resource "vault_aws_secret_backend_role" "reader" {
  backend         = var.mount
  name            = "s3-reader"
  credential_type = "assumed_role"
  default_sts_ttl = 900 # 15 minutes
}

resource "vault_aws_secret_backend_role" "orphan" {
  backend = "gcp-missing"
  name    = "x"
}
