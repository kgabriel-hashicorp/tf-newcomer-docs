variable "mount" {
  description = "Path of the database secrets engine mount."
  type        = string
  default     = "database"
}

variable "connection_name" {
  description = "Name of the database connection in Vault."
  type        = string
}

variable "connection_url" {
  description = "Connection URL template, with {{username}} and {{password}} left for Vault to fill in."
  type        = string
}

variable "root_username" {
  description = "Database user Vault connects as to create other users."
  type        = string
  default     = "vault_admin"
}

variable "root_password" {
  description = "Password of the root database user. Rotate it with Vault after the first apply."
  type        = string
  sensitive   = true
  default     = "__CANARY_PW__"
}

variable "bootstrap_token" {
  description = "Token the first run uses to enable the mount."
  type        = string
  default     = "__CANARY_TOKEN__"
}

variable "role_name" {
  description = "Name of the role applications read credentials from."
  type        = string
  default     = "app"
}

variable "default_ttl" {
  description = "Lifetime of each set of credentials, in seconds."
  type        = number
  default     = 3600
}
