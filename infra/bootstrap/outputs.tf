output "state_backend" {
  description = "Backend settings for infra/app (the pipeline gets these from GitHub variables)."
  value = {
    resource_group_name  = azurerm_resource_group.state.name
    storage_account_name = azurerm_storage_account.state.name
    container_name       = azurerm_storage_container.state.name
    key                  = "ticketdle.tfstate"
  }
}

output "deploy_client_id" {
  value = azuread_application.deploy.client_id
}

output "app_resource_group" {
  value = azurerm_resource_group.app.name
}
