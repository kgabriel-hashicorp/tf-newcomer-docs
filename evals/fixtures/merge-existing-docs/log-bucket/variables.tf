variable "name" {
  description = "Name of the bucket."
  type        = string
}

variable "versioning" {
  description = "Keep every version of each object."
  type        = bool
  default     = true
}

variable "expire_after_days" {
  description = "Delete objects this many days after they are written. 0 keeps them for ever."
  type        = number
  default     = 365
}

variable "kms_key_arn" {
  description = "KMS key that encrypts objects. Null uses the S3-managed key."
  type        = string
  default     = null
}

variable "tags" {
  description = "Tags added to the bucket."
  type        = map(string)
  default     = {}
}
