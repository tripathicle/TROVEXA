variable "address_space" {
  type        = string
  description = "VNet CIDR. Must be /16 so the three subnet prefixes derive as /24."
  default     = "10.20.0.0/16"

  validation {
    condition     = can(cidrhost(var.address_space, 0)) && try(tonumber(split("/", var.address_space)[1]) == 16, false)
    error_message = "address_space must be a valid /16 CIDR."
  }
}

variable "name" {
  type        = string
  description = "Virtual network name."
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the network."
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to every resource."
  default     = {}
}
