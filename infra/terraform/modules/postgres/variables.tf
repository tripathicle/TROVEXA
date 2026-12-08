variable "name" {
  type        = string
  description = "PostgreSQL Flexible Server name (globally unique)."
}

variable "database_name" {
  type        = string
  description = "Application database name."
  default     = "trovexa"
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the server."
}

variable "delegated_subnet_id" {
  type        = string
  description = "Delegated db subnet ID."
}

variable "virtual_network_id" {
  type        = string
  description = "VNet ID used for the private DNS zone link."
}

variable "private_dns_zone_name" {
  type        = string
  description = "Private DNS zone for the server (must end in .private.postgres.database.azure.com)."
  default     = "trovexa.private.postgres.database.azure.com"

  validation {
    condition     = endswith(var.private_dns_zone_name, ".private.postgres.database.azure.com")
    error_message = "private_dns_zone_name must end in .private.postgres.database.azure.com."
  }
}

variable "administrator_login" {
  type        = string
  description = "Server administrator login."
  default     = "trovexa_admin"
}

variable "sku_name" {
  type        = string
  description = "Flexible server SKU."
  default     = "B_Standard_B1ms"
}

variable "storage_mb" {
  type        = number
  description = "Storage size in MB."
  default     = 32768
}

variable "backup_retention_days" {
  type        = number
  description = "Backup retention in days (7-35)."
  default     = 7

  validation {
    condition     = var.backup_retention_days >= 7 && var.backup_retention_days <= 35
    error_message = "backup_retention_days must be between 7 and 35."
  }
}

variable "key_vault_id" {
  type        = string
  description = "Key Vault that stores the generated admin password."
}

variable "key_vault_secret_name" {
  type        = string
  description = "Key Vault secret name for the admin password."
  default     = "postgres-admin-password"
}

variable "database_url_secret_name" {
  type        = string
  description = "Key Vault secret name for the full DATABASE_URL."
  default     = "database-url"
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to every resource."
  default     = {}
}
