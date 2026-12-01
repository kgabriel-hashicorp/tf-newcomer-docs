variable "path" {
  description = "Path to mount the KV v2 secrets engine at."
  type        = string
}

variable "description" {
  description = "Description shown in `vault secrets list`."
  type        = string
  default     = "Managed by Terraform"
}

variable "max_versions" {
  description = "Number of versions Vault keeps for each secret. 0 keeps Vault's default of 10."
  type        = number
  default     = 0

  validation {
    condition     = var.max_versions >= 0
    error_message = "max_versions must be 0 or more."
  }
}

variable "delete_version_after" {
  description = "Delete each version this long after it is written, such as 720h. Empty never deletes."
  type        = string
  default     = ""
}

variable "audit_non_hmac_request_keys" {
  description = "Request keys that are not HMAC'd in the audit log."
  type        = list(string)
  default     = []
}
