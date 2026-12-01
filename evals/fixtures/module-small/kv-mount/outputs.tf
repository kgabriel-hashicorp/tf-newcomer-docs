output "path" {
  description = "Path the secrets engine is mounted at."
  value       = vault_mount.this.path
}

output "accessor" {
  description = "Accessor of the mount, for use in policies and audit queries."
  value       = vault_mount.this.accessor
}
