variable "name" {
  type        = string
  description = "Key Vault name (3-24 alphanumeric or hyphen characters)."
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the vault."
}

variable "tenant_id" {
  type        = string
  description = "Entra tenant ID."
}

variable "public_network_access_enabled" {
  type        = bool
  description = "Expose the data plane publicly. Access still requires RBAC."
  default     = true
}

variable "soft_delete_retention_days" {
  type        = number
  description = "Soft-delete retention window."
  default     = 90
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to every resource."
  default     = {}
}
