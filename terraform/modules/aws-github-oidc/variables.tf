variable "name_prefix" {
  type = string
}

variable "github_repository" {
  type        = string
  description = "GitHub repository in owner/repo format."
}

variable "allowed_branch" {
  type        = string
  default     = "main"
  description = "Branch permitted to assume the CI deployment role."
}

variable "ecr_repository_arn" {
  type        = string
  description = "Target ECR repository ARN scoped to least-privilege push permissions."
}

variable "tags" {
  type    = map(string)
  default = {}
}
