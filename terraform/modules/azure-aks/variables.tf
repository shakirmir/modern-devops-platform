variable "name_prefix" {
  type = string
}

variable "cluster_name" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "kubernetes_version" {
  type    = string
  default = "1.32"
}

variable "vnet_cidr" {
  type    = string
  default = "10.30.0.0/16"
}

variable "aks_subnet_cidr" {
  type    = string
  default = "10.30.1.0/24"
}

variable "node_vm_size" {
  type    = string
  default = "Standard_D2s_v5"
}

variable "min_count" {
  type    = number
  default = 2
}

variable "max_count" {
  type    = number
  default = 6
}

variable "availability_zones" {
  type    = list(string)
  default = ["1", "2", "3"]
}

variable "acr_id" {
  type        = string
  description = "Azure Container Registry resource ID for least-privilege AcrPull assignment."
}

variable "admin_group_object_ids" {
  type        = list(string)
  default     = []
  description = "Optional Entra ID group object IDs granted AKS cluster admin access."
}

variable "tags" {
  type    = map(string)
  default = {}
}
