terraform {
  cloud {
    organization = "example-org"

    workspaces {
      project = "platform"
      name    = "vault-auth"
    }
  }

  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = ">= 4.0"
    }
    tfe = {
      source  = "hashicorp/tfe"
      version = ">= 0.60"
    }
  }
}

provider "vault" {
  namespace = "admin"
}

provider "tfe" {
  organization = "example-org"
}

# Trusts identity tokens that HCP Terraform signs for runs.
resource "vault_jwt_auth_backend" "tfc" {
  namespace          = "apps"
  path               = "jwt-tfc"
  oidc_discovery_url = "https://app.terraform.io"
  bound_issuer       = "https://app.terraform.io"
}

# Only workspaces in the "payments" project may log in, for plan and apply.
resource "vault_jwt_auth_backend_role" "payments" {
  namespace         = "apps"
  backend           = vault_jwt_auth_backend.tfc.path
  role_name         = "payments-deploy"
  role_type         = "jwt"
  user_claim        = "terraform_full_workspace"
  bound_audiences   = ["vault.workload.identity"]
  bound_claims_type = "glob"
  token_policies    = [vault_policy.aws_deploy.name]
  token_ttl         = 1200

  bound_claims = {
    sub = "organization:example-org:project:payments:workspace:*:run_phase:*"
  }
}

resource "vault_policy" "aws_deploy" {
  namespace = "apps"
  name      = "aws-deploy"
  policy    = <<-EOT
    path "aws/creds/deploy" {
      capabilities = ["read"]
    }
  EOT
}

data "tfe_project" "payments" {
  name = "payments"
}

resource "tfe_variable_set" "vault_auth" {
  name = "vault-auth-payments"
}

resource "tfe_project_variable_set" "payments" {
  project_id      = data.tfe_project.payments.id
  variable_set_id = tfe_variable_set.vault_auth.id
}

resource "tfe_variable" "vault_auth" {
  for_each = {
    TFC_VAULT_PROVIDER_AUTH             = "true"
    TFC_VAULT_ADDR                      = "https://vault.example.internal:8200"
    TFC_VAULT_NAMESPACE                 = "admin/apps"
    TFC_VAULT_AUTH_PATH                 = "jwt-tfc"
    TFC_VAULT_RUN_ROLE                  = "payments-deploy"
    TFC_VAULT_BACKED_AWS_AUTH           = "true"
    TFC_VAULT_BACKED_AWS_AUTH_TYPE      = "assumed_role"
    TFC_VAULT_BACKED_AWS_MOUNT_PATH     = "aws"
    TFC_VAULT_BACKED_AWS_RUN_VAULT_ROLE = "deploy"
  }

  key             = each.key
  value           = each.value
  category        = "env"
  variable_set_id = tfe_variable_set.vault_auth.id
}
