# Terraform Layout and Cloud Architecture

The Terraform tree separates reusable cloud modules from isolated environment roots:

- `terraform/modules/aws-ecr`: Immutable ECR repository, scan-on-push, AES-256 encryption, and lifecycle retention policy.
- `terraform/modules/aws-vpc`: Multi-AZ VPC with public/private subnets, Kubernetes ELB discovery tags, configurable NAT gateways (single NAT in dev for FinOps vs per-AZ NAT in prod for HA), and restricted default security group.
- `terraform/modules/aws-eks`: EKS cluster with KMS envelope encryption for Secrets, all 5 control-plane log types, OIDC provider for IRSA, and private managed node group with IMDSv2 enforced (`http_tokens = "required"`) and encrypted gp3 volumes.
- `terraform/modules/aws-github-oidc`: Keyless GitHub Actions OIDC identity provider and branch-scoped IAM role for least-privilege ECR pushes.
- `terraform/modules/azure-acr`: Azure Container Registry with admin user disabled.
- `terraform/modules/azure-aks`: Azure VNet, AKS cluster with OIDC + Workload Identity, Azure RBAC, Azure Policy, Log Analytics monitoring, and least-privilege `AcrPull` assignment.
- `terraform/environments/aws/dev`, `terraform/environments/aws/prod`, `terraform/environments/azure/dev`, `terraform/environments/azure/prod`: Environment roots with isolated state boundaries.

## Local Validation

Start without a backend for syntax and schema validation (`-plugin-dir` reuses locally cached providers when offline):

```powershell
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform/environments/aws/dev init -backend=false
terraform -chdir=terraform/environments/aws/dev validate
terraform -chdir=terraform/environments/aws/prod init -backend=false
terraform -chdir=terraform/environments/aws/prod validate
terraform -chdir=terraform/environments/azure/dev init -backend=false
terraform -chdir=terraform/environments/azure/dev validate
terraform -chdir=terraform/environments/azure/prod init -backend=false
terraform -chdir=terraform/environments/azure/prod validate
```

Never commit `*.tfstate`, `*.tfvars`, or `backend.tf` with real account/bucket identifiers. See `terraform/environments/aws/prod/backend.tf.example` (S3 native `use_lockfile = true` + KMS) and `terraform/environments/azure/prod/backend.tf.example` (AzureRM OIDC remote state).
