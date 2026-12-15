provider "aws" {
  region = var.region
}

module "ecr" {
  source = "../../../modules/aws-ecr"
  name   = var.repository_name
  tags   = local.tags
}
