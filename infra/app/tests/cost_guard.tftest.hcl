# terraform -chdir=infra/app init -backend=false && terraform -chdir=infra/app test
# Runs with mocked providers: no Azure account or credentials needed.

mock_provider "azurerm" {
  mock_data "azurerm_resource_group" {
    defaults = {
      id       = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ticketdle"
      location = "eastus2"
    }
  }
  mock_resource "azurerm_static_web_app" {
    defaults = {
      id                = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ticketdle/providers/Microsoft.Web/staticSites/ticketdle"
      default_host_name = "happy-rock-0123.azurestaticapps.net"
      api_key           = "mock-token"
    }
  }
}

run "free_plan_by_default" {
  command = plan
  assert {
    condition     = azurerm_static_web_app.site.sku_tier == "Free" && azurerm_static_web_app.site.sku_size == "Free"
    error_message = "The default plan must be Free (no overage billing)."
  }
  assert {
    condition     = azurerm_static_web_app.site.preview_environments_enabled == false
    error_message = "Preview environments should be off."
  }
  assert {
    condition     = length(azurerm_static_web_app_custom_domain.site) == 0
    error_message = "No custom domain unless one is set."
  }
}

run "paid_plan_refused_without_opt_in" {
  command = plan
  variables {
    plan = "Standard"
  }
  expect_failures = [azurerm_static_web_app.site]
}

run "paid_plan_allowed_with_explicit_opt_in" {
  command = plan
  variables {
    plan            = "Standard"
    allow_paid_plan = true
  }
  assert {
    condition     = azurerm_static_web_app.site.sku_tier == "Standard"
    error_message = "Opt-in should allow Standard."
  }
}

run "unsupported_region_rejected" {
  command = plan
  variables {
    location = "uksouth"
  }
  expect_failures = [var.location]
}

run "custom_domain_when_set" {
  command = plan
  variables {
    custom_domain = "ticketdle.example.com"
  }
  assert {
    condition     = azurerm_static_web_app_custom_domain.site[0].validation_type == "cname-delegation"
    error_message = "Custom domain should use CNAME validation."
  }
}
