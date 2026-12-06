# terraform -chdir=infra/bootstrap init && terraform -chdir=infra/bootstrap test
# Mocked providers: checks the security and cost guard rails without touching Azure or GitHub.

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      object_id = "11111111-1111-1111-1111-111111111111"
      tenant_id = "22222222-2222-2222-2222-222222222222"
    }
  }
  mock_data "azurerm_subscription" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000" }
  }
  mock_resource "azurerm_resource_group" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ticketdle" }
  }
  mock_resource "azurerm_storage_account" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ticketdle-tfstate/providers/Microsoft.Storage/storageAccounts/ticketdletfabc" }
  }
  mock_resource "azurerm_storage_container" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ticketdle-tfstate/providers/Microsoft.Storage/storageAccounts/ticketdletfabc/blobServices/default/containers/tfstate" }
  }
}
mock_provider "azuread" {
  mock_resource "azuread_application" {
    defaults = {
      id        = "/applications/33333333-3333-3333-3333-333333333333"
      client_id = "44444444-4444-4444-4444-444444444444"
    }
  }
  mock_resource "azuread_service_principal" {
    defaults = { object_id = "55555555-5555-5555-5555-555555555555" }
  }
}
mock_provider "github" {}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000000"
  github_owner    = "octo"
  github_repo     = "ticketdle"
  alert_emails    = ["alerts@example.com"]
}

run "guard_rails" {
  command = apply # mocked: nothing is created

  assert {
    condition     = azuread_application_federated_identity_credential.main.subject == "repo:octo/ticketdle:ref:refs/heads/main"
    error_message = "Only the main branch may deploy."
  }
  assert {
    condition     = azuread_application_federated_identity_credential.pull_request.subject == "repo:octo/ticketdle:pull_request"
    error_message = "Pull requests get the plan-only credential subject."
  }
  assert {
    condition     = azurerm_role_assignment.deploy_app_rg.scope == azurerm_resource_group.app.id && azurerm_role_assignment.deploy_app_rg.role_definition_name == "Contributor"
    error_message = "Pipeline must be scoped to the app resource group only."
  }
  assert {
    condition     = azurerm_storage_account.state.shared_access_key_enabled == false && azurerm_storage_account.state.min_tls_version == "TLS1_2"
    error_message = "State storage must be Entra-ID-only with TLS 1.2."
  }
  assert {
    condition     = length(azurerm_storage_account.state.name) <= 24 && can(regex("^[a-z0-9]+$", azurerm_storage_account.state.name))
    error_message = "Storage account name must be 3-24 lowercase letters/digits."
  }
  assert {
    condition     = azurerm_consumption_budget_subscription.monthly.amount == 5 && length(azurerm_consumption_budget_subscription.monthly.notification) == 3
    error_message = "Budget should default to 5 with three alerts."
  }
  assert {
    condition     = length(github_actions_variable.pipeline) == 6 && github_actions_variable.pipeline["AZURE_CLIENT_ID"].value == "44444444-4444-4444-4444-444444444444"
    error_message = "Pipeline variables should be published to GitHub."
  }
}

run "budget_must_start_on_first_of_month" {
  command = plan
  variables {
    budget_start_date = "2026-12-15T00:00:00Z"
  }
  expect_failures = [var.budget_start_date]
}

run "alert_email_required" {
  command = plan
  variables {
    alert_emails = []
  }
  expect_failures = [var.alert_emails]
}
