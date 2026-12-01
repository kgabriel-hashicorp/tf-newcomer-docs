output "credentials_path" {
  description = "Path applications read to get database credentials."
  value       = "${var.mount}/creds/${vault_database_secret_backend_role.this.name}"
}

output "root_password" {
  description = "The root password the connection was configured with."
  value       = var.root_password
  sensitive   = true
}
