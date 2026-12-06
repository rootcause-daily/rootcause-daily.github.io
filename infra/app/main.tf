# The Ticketdle website: one Azure Static Web App on the Free plan.
# Applied by GitHub Actions on every push to main (see .github/workflows/pipeline.yml).
#
# COST SAFETY: on the Free plan, Azure does not bill bandwidth overage. Past 100 GB/month
# (per subscription) the site stops being served until the next month. The paid Standard plan
# bills overage with no cap, so moving to it takes an explicit, reviewed code change
# (allow_paid_plan = true).

terraform {
  required_version = ">= 1.9"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.81" }
  }
  # Partial config. The rest comes from -backend-config flags (see the pipeline / docs/DEPLOY.md).
  backend "azurerm" {
    container_name   = "tfstate"
    key              = "ticketdle.tfstate"
    use_azuread_auth = true
  }
}

provider "azurerm" {
  features {}
  # The deploy identity only has rights on one resource group, so it can't register providers.
  # Bootstrap (run as Owner) registers the ones needed.
  resource_provider_registrations = "none"
  # subscription_id comes from ARM_SUBSCRIPTION_ID
}

data "azurerm_resource_group" "app" {
  name = var.resource_group_name
}

resource "azurerm_static_web_app" "site" {
  name                = var.app_name
  resource_group_name = data.azurerm_resource_group.app.name
  location            = var.location
  sku_tier            = var.plan
  sku_size            = var.plan

  preview_environments_enabled       = false # PR previews would share the same bandwidth quota
  configuration_file_changes_enabled = true  # site/staticwebapp.config.json sets headers & caching

  tags = { project = "ticketdle", managed_by = "terraform", layer = "app" }

  lifecycle {
    precondition {
      condition     = var.plan == "Free" || var.allow_paid_plan
      error_message = "The Standard plan bills bandwidth overage with no cap. Set allow_paid_plan = true only on purpose (see docs/DEPLOY.md, Cost safety)."
    }
  }
}

# Optional custom domain: create the CNAME first (www.example.com → default_host_name), then set var.custom_domain.
resource "azurerm_static_web_app_custom_domain" "site" {
  count             = var.custom_domain == "" ? 0 : 1
  static_web_app_id = azurerm_static_web_app.site.id
  domain_name       = var.custom_domain
  validation_type   = "cname-delegation"
}
