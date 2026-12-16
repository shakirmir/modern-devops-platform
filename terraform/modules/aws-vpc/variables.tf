variable "name_prefix" {
  type        = string
  description = "Prefix applied to VPC resource names."
}

variable "cluster_name" {
  type        = string
  description = "EKS cluster name used for subnet discovery tags."
}

variable "vpc_cidr" {
  type        = string
  default     = "10.20.0.0/16"
  description = "IPv4 CIDR block for the VPC."
}

variable "availability_zones" {
  type        = list(string)
  description = "Availability zones used for public and private subnets."
}

variable "single_nat_gateway" {
  type        = bool
  default     = true
  description = "Use one NAT Gateway in non-prod to reduce cost; false in prod for per-AZ fault isolation."
}

variable "tags" {
  type        = map(string)
  default     = {}
  description = "Common resource tags."
}
