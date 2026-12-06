# One-time foundation, applied locally by a subscription Owner:
#   - remote state storage for infra/app (Entra ID auth only, no access keys)
#   - a GitHub Actions deploy identity using OIDC (no stored cloud secrets), scoped to ONE resource group
#   - a subscription budget with email alerts (the tripwire for anything that isn't free)
#   - the GitHub repository variables the pipeline reads
# See docs/DEPLOY.md for the exact commands.

terraform {
  required_version = ">= 1.9"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.81" }
    azuread = { source = "hashicorp/azuread", version = "~> 3.10" }
    github  = { source = "integrations/github", version = "~> 6.13" }
  }
  # Local state: this config holds no secrets (OIDC means there are none). Keep terraform.tfstate
  # backed up, or migrate it into the storage account it creates (docs/DEPLOY.md, "Optional").
}

provider "azurerm" {
  features {}
  subscription_id     = var.subscription_id
  storage_use_azuread = true # the state account has shared keys disabled
  # Registered here (as Owner) because the deploy identity can't register providers.
  resource_providers_to_register = ["Microsoft.Web", "Microsoft.Consumption", "Microsoft.Storage"]
}

provider "azuread" {}

provider "github" {
  owner = var.github_owner # token comes from GITHUB_TOKEN (export GITHUB_TOKEN=$(gh auth token))
}

data "azurerm_client_config" "me" {}
data "azurerm_subscription" "this" {}

locals {
  repo         = "${var.github_owner}/${var.github_repo}"
  state_suffix = substr(md5(var.subscription_id), 0, 8)
  tags         = { project = "ticketdle", managed_by = "terraform", layer = "bootstrap" }
}

# ---------------------------------------------------------------- resource groups
resource "azurerm_resource_group" "state" {
  name     = "rg-ticketdle-tfstate"
  location = var.location
  tags     = local.tags
}

resource "azurerm_resource_group" "app" {
  name     = "rg-ticketdle"
  location = var.location
  tags     = local.tags
}

# ---------------------------------------------------------------- terraform state storage
resource "azurerm_storage_account" "state" {
  name                            = "ticketdletf${local.state_suffix}"
  resource_group_name             = azurerm_resource_group.state.name
  location                        = azurerm_resource_group.state.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS" # a few KB of state: cents per year
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false # Entra ID (RBAC) only
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  tags                            = local.tags

  blob_properties {
    versioning_enabled = true # roll back a bad state write
  }
}

resource "azurerm_storage_container" "state" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"
}

# You (the person running bootstrap) can read/write state, e.g. to run infra/app locally.
resource "azurerm_role_assignment" "me_state" {
  scope                = azurerm_storage_account.state.id
  role_definition_name = "Storage Blob Data Owner"
  principal_id         = data.azurerm_client_config.me.object_id
}

# ---------------------------------------------------------------- GitHub Actions identity (OIDC)
resource "azuread_application" "deploy" {
  display_name = "ticketdle-github-deploy"
  owners       = [data.azurerm_client_config.me.object_id]
}

resource "azuread_service_principal" "deploy" {
  client_id = azuread_application.deploy.client_id
  owners    = [data.azurerm_client_config.me.object_id]
}

# Only workflow runs on main may apply; pull requests may plan. Nothing else in GitHub can sign in.
resource "azuread_application_federated_identity_credential" "main" {
  application_id = azuread_application.deploy.id
  display_name   = "github-main"
  issuer         = "https://token.actions.githubusercontent.com"
  audiences      = ["api://AzureADTokenExchange"]
  subject        = "repo:${local.repo}:ref:refs/heads/main"
}

resource "azuread_application_federated_identity_credential" "pull_request" {
  application_id = azuread_application.deploy.id
  display_name   = "github-pull-request"
  issuer         = "https://token.actions.githubusercontent.com"
  audiences      = ["api://AzureADTokenExchange"]
  subject        = "repo:${local.repo}:pull_request"
}

# Least privilege: the pipeline can only touch rg-ticketdle and the state container.
resource "azurerm_role_assignment" "deploy_app_rg" {
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Contributor"
  principal_id         = azuread_service_principal.deploy.object_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "deploy_state" {
  scope                = azurerm_storage_container.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azuread_service_principal.deploy.object_id
  principal_type       = "ServicePrincipal"
}

# ---------------------------------------------------------------- cost tripwire
# Azure budgets ALERT; they cannot stop pay-as-you-go spending. The hard cap is the Free tier itself
# (no overage billing). This catches anything else that starts costing money in the subscription.
resource "azurerm_consumption_budget_subscription" "monthly" {
  name            = "ticketdle-monthly"
  subscription_id = data.azurerm_subscription.this.id
  amount          = var.monthly_budget
  time_grain      = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  notification {
    enabled        = true
    operator       = "GreaterThanOrEqualTo"
    threshold      = 1 # any real spend at all; the expected bill is ~$0
    threshold_type = "Actual"
    contact_emails = var.alert_emails
  }

  notification {
    enabled        = true
    operator       = "GreaterThanOrEqualTo"
    threshold      = 100
    threshold_type = "Actual"
    contact_emails = var.alert_emails
  }

  notification {
    enabled        = true
    operator       = "GreaterThanOrEqualTo"
    threshold      = 100
    threshold_type = "Forecasted"
    contact_emails = var.alert_emails
  }

  lifecycle {
    ignore_changes = [time_period] # Azure normalises the start date
  }
}

# ---------------------------------------------------------------- GitHub repository variables
# Not secrets: OIDC needs only IDs. The pipeline skips all Azure steps until these exist.
locals {
  github_vars = {
    AZURE_CLIENT_ID         = azuread_application.deploy.client_id
    AZURE_TENANT_ID         = data.azurerm_client_config.me.tenant_id
    AZURE_SUBSCRIPTION_ID   = var.subscription_id
    TFSTATE_RESOURCE_GROUP  = azurerm_resource_group.state.name
    TFSTATE_STORAGE_ACCOUNT = azurerm_storage_account.state.name
    APP_RESOURCE_GROUP      = azurerm_resource_group.app.name
  }
}

resource "github_actions_variable" "pipeline" {
  for_each      = local.github_vars
  repository    = var.github_repo
  variable_name = each.key
  value         = each.value
}
