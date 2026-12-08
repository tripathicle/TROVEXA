variable "name" {
  type        = string
  description = "Log Analytics workspace name."
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the workspace."
}

variable "retention_days" {
  type        = number
  description = "Log retention in days."
  default     = 30
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to every resource."
  default     = {}
}
