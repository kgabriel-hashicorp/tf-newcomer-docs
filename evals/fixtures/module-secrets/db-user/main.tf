resource "vault_database_secret_backend_connection" "this" {
  backend       = var.mount
  name          = var.connection_name
  allowed_roles = [var.role_name]

  postgresql {
    connection_url = var.connection_url
    username       = var.root_username
    password       = var.root_password
  }
}

resource "vault_database_secret_backend_role" "this" {
  backend     = var.mount
  name        = var.role_name
  db_name     = vault_database_secret_backend_connection.this.name
  default_ttl = var.default_ttl

  creation_statements = [
    "CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';",
  ]
}

locals {
  bootstrap = var.bootstrap_token
}
