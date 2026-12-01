resource "vault_mount" "this" {
  path        = var.path
  type        = "kv"
  description = var.description

  options = {
    version = "2"
  }
}

resource "vault_kv_secret_backend_v2" "this" {
  mount                = vault_mount.this.path
  max_versions         = var.max_versions
  delete_version_after = var.delete_version_after == "" ? null : var.delete_version_after
}
