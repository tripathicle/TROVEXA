variable "acr_name" {
  type        = string
  description = "Container registry name (globally unique, alphanumeric)."
}

variable "acr_sku" {
  type        = string
  description = "Container registry SKU."
  default     = "Basic"
}

variable "app_name" {
  type        = string
  description = "App Service name (globally unique)."
}

variable "plan_name" {
  type        = string
  description = "App Service plan name."
}

variable "plan_sku" {
  type        = string
  description = "App Service plan SKU."
  default     = "B1"
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the app tier."
}

variable "environment" {
  type        = string
  description = "Deployment environment passed to the app."
  default     = "staging"
}

variable "app_subnet_id" {
  type        = string
  description = "Delegated app subnet used for regional VNet integration."
}

variable "app_gateway_public_ip" {
  type        = string
  description = "App Gateway public IP allowed inbound to the app and SCM sites."
}

variable "admin_cidr" {
  type        = string
  description = "Optional operator CIDR allowed inbound to the app and SCM sites."
  default     = null
}

variable "key_vault_id" {
  type        = string
  description = "Key Vault that holds the DB URL and JWT secret."
}

variable "database_url_secret_id" {
  type        = string
  description = "Key Vault secret ID holding the full DATABASE_URL."
}

variable "jwt_secret_name" {
  type        = string
  description = "Key Vault secret name for the generated JWT signing key."
  default     = "jwt-secret"
}

variable "applicationinsights_connection_string" {
  type        = string
  description = "Application Insights connection string."
  default     = ""
  sensitive   = true
}

variable "image_name" {
  type        = string
  description = "Backend image repository in the registry."
  default     = "trovexa-api"
}

variable "image_tag" {
  type        = string
  description = "Backend image tag."
  default     = "latest"
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to every resource."
  default     = {}
}
