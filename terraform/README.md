# Terraform layout

The configurations create one development container registry per cloud. They are safe to format and validate locally, but an apply creates billable cloud resources and requires an approved, least-privilege identity.

Start without a backend only for syntax validation. Before an apply, configure a separate encrypted and versioned remote backend for each cloud and environment; backend credentials and real `terraform.tfvars` files must remain outside Git.

```powershell
terraform -chdir=environments/azure/dev init -backend=false
terraform -chdir=environments/azure/dev validate
terraform -chdir=environments/aws/dev init -backend=false
terraform -chdir=environments/aws/dev validate
```
