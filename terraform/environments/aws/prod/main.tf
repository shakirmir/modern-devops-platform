provider "aws" {
  region = var.region
}

module "vpc" {
  source             = "../../../modules/aws-vpc"
  name_prefix        = var.name_prefix
  cluster_name       = var.cluster_name
  availability_zones = var.availability_zones
  single_nat_gateway = false
  tags               = local.tags
}

module "ecr" {
  source = "../../../modules/aws-ecr"
  name   = var.repository_name
  tags   = local.tags
}

module "eks" {
  source                 = "../../../modules/aws-eks"
  cluster_name           = var.cluster_name
  private_subnet_ids     = module.vpc.private_subnet_ids
  endpoint_public_access = false
  desired_size           = 3
  min_size               = 3
  max_size               = 9
  tags                   = local.tags
}

module "github_oidc" {
  source             = "../../../modules/aws-github-oidc"
  name_prefix        = var.name_prefix
  github_repository  = var.github_repository
  allowed_branch     = "main"
  ecr_repository_arn = module.ecr.arn
  tags               = local.tags
}
