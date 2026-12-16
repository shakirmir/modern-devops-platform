variable "subscription_id" {
  type      = string
  sensitive = true
}

variable "resource_group_name" {
  type    = string
  default = "rg-modern-devops-prod"
}

variable "location" {
  type    = string
  default = "centralindia"
}

variable "name_prefix" {
  type    = string
  default = "modern-devops-prod"
}

variable "cluster_name" {
  type    = string
  default = "aks-modern-devops-prod"
}

variable "acr_name" {
  type        = string
  description = "Globally unique alphanumeric ACR name."
}
