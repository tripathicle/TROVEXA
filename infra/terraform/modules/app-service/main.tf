resource "azurerm_container_registry" "this" {
  name                = var.acr_name
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = var.acr_sku
  admin_enabled       = false
  tags                = var.tags
}

# JWT signing key lives only in Key Vault; the app reads it through a reference.
resource "random_password" "jwt" {
  length  = 48
  special = false
}

resource "azurerm_key_vault_secret" "jwt" {
  name         = var.jwt_secret_name
  value        = random_password.jwt.result
  key_vault_id = var.key_vault_id
}

resource "azurerm_service_plan" "this" {
  name                = var.plan_name
  location            = var.location
  resource_group_name = var.resource_group_name
  os_type             = "Linux"
  sku_name            = var.plan_sku
  tags                = var.tags
}

resource "azurerm_linux_web_app" "this" {
  name                      = var.app_name
  location                  = var.location
  resource_group_name       = var.resource_group_name
  service_plan_id           = azurerm_service_plan.this.id
  https_only                = true
  virtual_network_subnet_id = var.app_subnet_id
  tags                      = var.tags

  identity {
    type = "SystemAssigned"
  }

  site_config {
    always_on                               = true
    ftps_state                              = "Disabled"
    http2_enabled                           = true
    minimum_tls_version                     = "1.2"
    health_check_path                       = "/health"
    container_registry_use_managed_identity = true
    vnet_route_all_enabled                  = true

    application_stack {
      docker_image_name = "${azurerm_container_registry.this.login_server}/${var.image_name}:${var.image_tag}"
    }

    ip_restriction {
      name       = "app-gateway"
      priority   = 100
      action     = "Allow"
      ip_address = var.app_gateway_public_ip
    }

    dynamic "ip_restriction" {
      for_each = var.admin_cidr == null ? [] : [var.admin_cidr]
      content {
        name       = "admin"
        priority   = 110
        action     = "Allow"
        ip_address = ip_restriction.value
      }
    }

    scm_ip_restriction {
      name       = "app-gateway"
      priority   = 200
      action     = "Allow"
      ip_address = var.app_gateway_public_ip
    }

    dynamic "scm_ip_restriction" {
      for_each = var.admin_cidr == null ? [] : [var.admin_cidr]
      content {
        name       = "admin"
        priority   = 210
        action     = "Allow"
        ip_address = scm_ip_restriction.value
      }
    }
  }

  app_settings = {
    WEBSITES_PORT                         = "8000"
    ENVIRONMENT                           = var.environment
    DATABASE_URL                          = "@Microsoft.KeyVault(SecretUri=${var.database_url_secret_id})"
    JWT_SECRET                            = "@Microsoft.KeyVault(SecretUri=${azurerm_key_vault_secret.jwt.id})"
    ENABLE_SECURITY_LAB                   = "false"
    ENABLE_WAF_LAB                        = "false"
    TRUST_PROXY_HEADERS                   = "true"
    COOKIE_SECURE                         = "true"
    APPLICATIONINSIGHTS_CONNECTION_STRING = var.applicationinsights_connection_string
  }
}

resource "azurerm_role_assignment" "acr_pull" {
  scope                = azurerm_container_registry.this.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_linux_web_app.this.identity[0].principal_id
}

resource "azurerm_role_assignment" "key_vault_secrets" {
  scope                = var.key_vault_id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_linux_web_app.this.identity[0].principal_id
}
