terraform {
  cloud {
    organization = "example-org"

    workspaces {
      project = "platform"
      name    = "app-iam"
    }
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
    vault = {
      source  = "hashicorp/vault"
      version = ">= 4.0"
    }
  }
}

provider "aws" {
  region              = "eu-west-1"
  allowed_account_ids = ["__CANARY_ACCOUNT__"]
}

provider "vault" {
  namespace = "admin/apps"
}

# The IAM user Vault calls AWS as. It may only assume the deploy role.
resource "aws_iam_user" "vault" {
  name = "vault-aws-engine"
}

resource "aws_iam_user_policy" "vault_assume" {
  name = "assume-payments-deploy"
  user = aws_iam_user.vault.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "sts:AssumeRole"
      Resource = aws_iam_role.deploy.arn
    }]
  })
}

# The role every payments run ends up with.
resource "aws_iam_role" "deploy" {
  name = "payments-deploy"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { AWS = aws_iam_user.vault.arn }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "deploy" {
  role       = aws_iam_role.deploy.name
  policy_arn = "arn:aws:iam::aws:policy/PowerUserAccess"
}

# Kept here while the IAM role was being built. Also defined in vault-aws.
resource "vault_aws_secret_backend_role" "deploy" {
  backend         = "aws"
  name            = "deploy"
  credential_type = "assumed_role"
  role_arns       = [aws_iam_role.deploy.arn]
  default_sts_ttl = 1800
}
