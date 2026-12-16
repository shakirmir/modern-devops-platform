variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "name_prefix" {
  type    = string
  default = "modern-devops-prod"
}

variable "cluster_name" {
  type    = string
  default = "modern-devops-prod-eks"
}

variable "repository_name" {
  type    = string
  default = "modern-devops-api"
}

variable "availability_zones" {
  type    = list(string)
  default = ["ap-south-1a", "ap-south-1b", "ap-south-1c"]
}

variable "github_repository" {
  type    = string
  default = "shakirmir/modern-devops-platform"
}
