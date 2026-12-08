output "fqdn" {
  value = azurerm_postgresql_flexible_server.this.fqdn
}

output "database_name" {
  value = azurerm_postgresql_flexible_server_database.this.name
}

output "administrator_login" {
  value = azurerm_postgresql_flexible_server.this.administrator_login
}

output "server_id" {
  value = azurerm_postgresql_flexible_server.this.id
}

output "private_dns_zone_id" {
  value = azurerm_private_dns_zone.this.id
}

output "password_secret_id" {
  value = azurerm_key_vault_secret.admin_password.id
}

output "database_url_secret_id" {
  value = azurerm_key_vault_secret.database_url.id
}
