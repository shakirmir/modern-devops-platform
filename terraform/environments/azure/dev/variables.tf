variable "subscription_id" {
  type      = string
  sensitive = true
}
variable "resource_group_name" { type = string }
variable "location" {
  type    = string
  default = "centralindia"
}
variable "acr_name" { type = string }
