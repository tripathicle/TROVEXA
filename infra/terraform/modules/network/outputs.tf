output "vnet_id" {
  value = azurerm_virtual_network.this.id
}

output "vnet_name" {
  value = azurerm_virtual_network.this.name
}

output "appgw_subnet_id" {
  value = azurerm_subnet.appgw.id
}

output "app_subnet_id" {
  value = azurerm_subnet.app.id
}

output "db_subnet_id" {
  value = azurerm_subnet.db.id
}

output "appgw_subnet_prefix" {
  value = local.appgw_prefix
}

output "app_subnet_prefix" {
  value = local.app_prefix
}

output "db_subnet_prefix" {
  value = local.db_prefix
}

output "appgw_nsg_id" {
  value = azurerm_network_security_group.appgw.id
}
