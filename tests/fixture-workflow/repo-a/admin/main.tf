terraform {
  cloud {
    organization = "example-org"
    workspaces {
      project = "config"
      name    = "admin"
    }
  }
}

provider "vault" {
  namespace = "admin"
}

resource "vault_namespace" "team" {
  path = "team"
}

resource "vault_jwt_auth_backend" "tfc" {
  namespace = "team"
  path      = "jwt-tfc"
}
