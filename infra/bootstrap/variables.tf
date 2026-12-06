variable "subscription_id" {
  description = "Azure subscription to deploy into. A dedicated subscription is best: the Free tier's 100 GB/month and the budget then cover only this project."
  type        = string
}

variable "location" {
  description = "Region for the resource groups and state storage."
  type        = string
  default     = "eastus2"
}

variable "github_owner" {
  description = "GitHub user or organisation that owns the repository."
  type        = string
}

variable "github_repo" {
  description = "Repository name (without owner)."
  type        = string
  default     = "ticketdle"
}

variable "monthly_budget" {
  description = "Monthly budget in your billing currency. Alerts fire on any spend, at 100% actual, and at 100% forecast."
  type        = number
  default     = 5

  validation {
    condition     = var.monthly_budget > 0
    error_message = "monthly_budget must be greater than 0."
  }
}

variable "budget_start_date" {
  description = "First day of a month, RFC 3339 (e.g. 2026-12-01T00:00:00Z). Azure requires the 1st of a month."
  type        = string
  default     = "2026-12-01T00:00:00Z"

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-01T00:00:00Z$", var.budget_start_date))
    error_message = "budget_start_date must be the first of a month, e.g. 2026-12-01T00:00:00Z."
  }
}

variable "alert_emails" {
  description = "Where budget alerts go."
  type        = list(string)

  validation {
    condition     = length(var.alert_emails) > 0
    error_message = "Give at least one email address for budget alerts."
  }
}
