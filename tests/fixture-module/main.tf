terraform {
  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = ">= 4.0"
    }
  }
}

variable "path" {
  description = "Mount path."
  type        = string
}

variable "enable_role" {
  description = "Create the role."
  type        = bool
  default     = false
}

variable "unused_input" {
  description = "Declared but never referenced."
  type        = string
  default     = ""
}

data "vault_namespace" "current" {}

resource "vault_mount" "this" {
  path = var.path
  type = "kv-v2"
}

resource "vault_jwt_auth_backend_role" "this" {
  count      = var.enable_role ? 1 : 0
  role_name  = "example"
  user_claim = "sub"
}

output "mount_path" {
  description = "Path of the mount."
  value       = vault_mount.this.path
}

# A local module call: the inventory lists it so its resources get inventoried too.
module "sibling" {
  source = "../fixture-module-sibling"
}
