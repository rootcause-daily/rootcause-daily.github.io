variable "resource_group_name" {
  description = "Created by infra/bootstrap. The pipeline passes it in from the APP_RESOURCE_GROUP variable."
  type        = string
  default     = "rg-ticketdle"
}

variable "app_name" {
  description = "Static Web App name (also the start of its default hostname)."
  type        = string
  default     = "ticketdle"
}

variable "location" {
  description = "Static Web Apps regions: westus2, centralus, eastus2, westeurope, eastasia. Content is served globally either way."
  type        = string
  default     = "eastus2"

  validation {
    condition     = contains(["westus2", "centralus", "eastus2", "westeurope", "eastasia"], var.location)
    error_message = "Static Web Apps is available in westus2, centralus, eastus2, westeurope or eastasia."
  }
}

variable "plan" {
  description = "Free (no overage billing: the site pauses at the quota) or Standard (overage billed, uncapped)."
  type        = string
  default     = "Free"

  validation {
    condition     = contains(["Free", "Standard"], var.plan)
    error_message = "plan must be Free or Standard."
  }
}

variable "allow_paid_plan" {
  description = "Safety catch. Must be true before plan = Standard is accepted."
  type        = bool
  default     = false
}

variable "custom_domain" {
  description = "Optional custom domain, e.g. ticketdle.example.com. Create its CNAME to the default hostname first."
  type        = string
  default     = ""
}
