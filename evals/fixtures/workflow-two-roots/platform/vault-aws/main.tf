terraform {
  cloud {
    organization = "example-org"

    workspaces {
      project = "platform"
      name    = "vault-aws"
    }
  }

  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = ">= 4.0"
    }
  }
}

provider "vault" {
  namespace = "admin/apps"
}

variable "vault_iam_access_key" {
  description = "Access key of the IAM user Vault uses to call AWS."
  type        = string
  sensitive   = true
}

variable "vault_iam_secret_key" {
  description = "Secret key of the IAM user Vault uses to call AWS."
  type        = string
  sensitive   = true
}

# The AWS secrets engine. Vault calls AWS as the IAM user below.
resource "vault_aws_secret_backend" "aws" {
  path       = "aws"
  region     = "eu-west-1"
  access_key = var.vault_iam_access_key
  secret_key = var.vault_iam_secret_key
}

# Runs that read aws/creds/deploy get temporary credentials for the deploy IAM role.
resource "vault_aws_secret_backend_role" "deploy" {
  backend         = vault_aws_secret_backend.aws.path
  name            = "deploy"
  credential_type = "assumed_role"
  role_arns       = ["arn:aws:iam::__CANARY_ACCOUNT__:role/payments-deploy"]
  default_sts_ttl = 900
  max_sts_ttl     = 3600
}
