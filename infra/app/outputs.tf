output "url" {
  value = "https://${azurerm_static_web_app.site.default_host_name}/"
}

output "default_host_name" {
  description = "Point a custom domain's CNAME here."
  value       = azurerm_static_web_app.site.default_host_name
}

output "plan" {
  value = azurerm_static_web_app.site.sku_tier
}

output "deployment_token" {
  description = "Used by the pipeline to upload ./site. Never printed: terraform output -raw deployment_token"
  value       = azurerm_static_web_app.site.api_key
  sensitive   = true
}
