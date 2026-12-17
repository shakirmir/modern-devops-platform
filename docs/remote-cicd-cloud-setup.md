# Remote CI/CD, OIDC & Cloud Setup Guide (All 3 Tracks)

After verifying everything locally using [local-cicd-hands-on-lab.md](file:///d:/modern-devops-platform/docs/local-cicd-hands-on-lab.md), use this runbook to execute the **remote CI/CD, keyless OIDC authentication, registry digest promotion, and cloud Kubernetes** stages across all three tracks.

> **Cost Safety Rule:** Local Kind + Docker labs cost \$0. Before running `terraform apply` on AWS EKS or Azure AKS, set a cloud billing alert, deploy only during your lab session, and run `terraform destroy` as soon as you finish capturing evidence.

---

## Track 1: Git → GitHub Actions → GHCR → Argo CD → K8s

Uses [.github/workflows/ci.yml](file:///d:/modern-devops-platform/.github/workflows/ci.yml) and [.github/workflows/reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml).

### Step 1: Commit and Push to `main` via Pull Request
```powershell
Set-Location D:\modern-devops-platform
git status
git add -A
git commit -m "feat: add 3-track CI/CD, DevSecOps gates, observability, and cloud IaC"
git push -u origin feat/reusable-ci-workflow
```
1. Open a Pull Request on GitHub into `main`.
2. Verify all 4 PR gate jobs go green (`test-and-lint`, `dependency-audit`, `secret-scan`, `iac-and-policy-gates`) plus `docker-build` (Trivy + CycloneDX SBOM).
3. Merge the PR into `main`.

### Step 2: Verify GHCR Push & Keyless Cosign OIDC Signature
On merge to `main`, `push-image` evaluates to `true`:
1. GitHub Actions logs into `ghcr.io` using short-lived `GITHUB_TOKEN` (`packages: write`).
2. Pushes `ghcr.io/<owner>/modern-devops-api:<12-char-sha>` and outputs its `@sha256:...` digest.
3. Signs the digest keylessly with Sigstore Cosign (`id-token: write`).
4. Verify locally from PowerShell (install `cosign` or run via container):
   ```powershell
   docker run --rm gcr.io/projectsigstore/cosign:v2.4.1 verify `
     --certificate-identity-regexp="https://github.com/shakirmir/modern-devops-platform/.*" `
     --certificate-oidc-issuer="https://token.actions.githubusercontent.com" `
     "ghcr.io/shakirmir/modern-devops-api@sha256:<DIGEST>"
   ```

### Step 3: Promote Immutable Digest via GitOps & Argo CD
1. Update `newTag` / `digest` in [kubernetes/overlays/production/kustomization.yaml](file:///d:/modern-devops-platform/kubernetes/overlays/production/kustomization.yaml) through a reviewed PR.
2. Apply [argocd/modern-devops-prod.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-prod.yaml) to your cluster and click **Sync** manually in Argo CD (production deliberately disables auto-sync).

---

## Track 2: Azure Repos → Azure DevOps → ACR → Argo CD → AKS

Uses [azure-pipelines.yml](file:///d:/modern-devops-platform/azure-pipelines.yml), [azure-pipelines/templates/](file:///d:/modern-devops-platform/azure-pipelines/templates/python-ci-gates.yml), [overlays/aks](file:///d:/modern-devops-platform/kubernetes/overlays/aks/kustomization.yaml), and [terraform/environments/azure/prod/](file:///d:/modern-devops-platform/terraform/environments/azure/prod/main.tf).

### Step 1: Provision Azure Remote State & AKS + ACR (Optional Cloud Lab)
```powershell
az login
# 1. Create remote state storage once (outside Terraform)
az group create -n rg-tfstate-platform -l centralindia
az storage account create -n sttfstateplatform01 -g rg-tfstate-platform -l centralindia --sku Standard_LRS --min-tls-version TLS1_2
az storage container create -n tfstate --account-name sttfstateplatform01

# 2. Configure backend.tf (copy from backend.tf.example, never commit backend.tf or *.tfvars)
Copy-Item terraform/environments/azure/prod/backend.tf.example terraform/environments/azure/prod/backend.tf
Copy-Item terraform/environments/azure/prod/terraform.tfvars.example terraform/environments/azure/prod/terraform.tfvars
# Edit backend.tf and terraform.tfvars with your real storage account, subscription_id, and globally unique acr_name

terraform -chdir=terraform/environments/azure/prod init
terraform -chdir=terraform/environments/azure/prod plan -out=tfplan
terraform -chdir=terraform/environments/azure/prod apply tfplan
```

### Step 2: Configure Workload Identity Federation (OIDC) in Azure DevOps
1. Mirror or push this repository into **Azure Repos**.
2. In **Azure DevOps → Project Settings → Service connections → New service connection → Azure Resource Manager → Workload Identity Federation (automatic)**:
   - Scope it to your `rg-modern-devops-prod` resource group (or ACR scope).
   - Name it `sc-azure-acr-oidc` (matching [azure-pipelines.yml](file:///d:/modern-devops-platform/azure-pipelines.yml)).
   - Grant it `AcrPush` role on your ACR.

### Step 3: Configure Azure DevOps Environments & Approval Gates
1. Go to **Pipelines → Environments** and create:
   - `aks-staging` (no manual approval — auto-promotes on `main`)
   - `aks-production` → **Approvals and checks → Approvals** → add yourself/lead reviewer as required approver.
2. Create the pipeline from existing YAML pointing to [azure-pipelines.yml](file:///d:/modern-devops-platform/azure-pipelines.yml).
3. Run on `main`:
   - `QualityAndDevSecOps` runs Ruff, Pytest + coverage, `pip-audit`, Terraform validate, Checkov, and OPA Conftest.
   - `BuildAndPublishACR` builds once, scans with Trivy, publishes CycloneDX SBOM, and pushes via OIDC to ACR, capturing `imageDigest`.
   - `Promote_aks_staging` and `Promote_aks_production` pause at your Environment gate before updating [overlays/aks](file:///d:/modern-devops-platform/kubernetes/overlays/aks/kustomization.yaml) for [modern-devops-aks.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-aks.yaml) (Argo CD → AKS).

---

## Track 3: Git → Jenkins → ECR → Argo CD → EKS

Uses [Jenkinsfile](file:///d:/modern-devops-platform/Jenkinsfile), [overlays/eks](file:///d:/modern-devops-platform/kubernetes/overlays/eks/kustomization.yaml), and [terraform/environments/aws/prod/](file:///d:/modern-devops-platform/terraform/environments/aws/prod/main.tf).

### Step 1: Provision AWS Remote State, VPC, EKS & ECR (Optional Cloud Lab)
```powershell
aws sts get-caller-identity
# 1. Create S3 remote state bucket with versioning & encryption
aws s3api create-bucket --bucket modern-devops-tfstate-prod --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1
aws s3api put-bucket-versioning --bucket modern-devops-tfstate-prod --versioning-configuration Status=Enabled

# 2. Configure backend.tf & terraform.tfvars (kept out of Git)
Copy-Item terraform/environments/aws/prod/backend.tf.example terraform/environments/aws/prod/backend.tf
Copy-Item terraform/environments/aws/prod/terraform.tfvars.example terraform/environments/aws/prod/terraform.tfvars

terraform -chdir=terraform/environments/aws/prod init
terraform -chdir=terraform/environments/aws/prod plan -out=tfplan
terraform -chdir=terraform/environments/aws/prod apply tfplan
```

### Step 2: Configure Jenkins Agent IAM Permissions & Run Pipeline
1. Ensure the Linux Docker Jenkins agent (`linux && docker`) has AWS CLI + an IAM role (or temporary STS role) permitting `ecr:GetAuthorizationToken`, `ecr:BatchCheckLayerAvailability`, `ecr:CompleteLayerUpload`, `ecr:InitiateLayerUpload`, `ecr:PutImage`, `ecr:UploadLayerPart`.
2. Run the Jenkins pipeline with parameters:
   - `PUBLISH_TO_ECR = true`
   - `RUN_TRIVY_SCAN = true`
   - `AWS_REGION = ap-south-1`
   - `ECR_REGISTRY = <account-id>.dkr.ecr.ap-south-1.amazonaws.com`
3. Jenkins logs into ECR via `aws ecr get-login-password`, pushes the immutable tag, captures `@sha256:...`, and pauses at `Promote to EKS GitOps (Argo CD)` (`input` step) before updating [overlays/eks](file:///d:/modern-devops-platform/kubernetes/overlays/eks/kustomization.yaml) for [modern-devops-eks.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-eks.yaml).

### Step 3: EKS Ingress & Argo CD Installation (When Testing Live EKS)
```powershell
aws eks update-kubeconfig --region ap-south-1 --name modern-devops-prod-eks
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argocd/argo-cd/stable/manifests/install.yaml
kubectl apply -f argocd/modern-devops-eks.yaml
```
*(Install AWS Load Balancer Controller via Helm with an IRSA role so `ingressClassName: alb` in [overlays/eks](file:///d:/modern-devops-platform/kubernetes/overlays/eks/kustomization.yaml) provisions an internet-facing ALB targeting pod IPs directly.)*

---

## Hybrid Lab Mode: ACR / ECR → Argo CD → Local Kind (Zero AKS/EKS Cost)

If you want to run real **Azure DevOps → ACR** or **Jenkins → ECR** pipelines and deploy the pushed registry images into your **local `kind` cluster** (instead of paying for AKS or EKS nodes), use these two Kind overlays:

- **Azure Repos → Azure DevOps → ACR → Argo CD → Kind**: [overlays/kind-acr](file:///d:/modern-devops-platform/kubernetes/overlays/kind-acr/kustomization.yaml) + [modern-devops-kind-acr.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-kind-acr.yaml)
- **Git → Jenkins → ECR → Argo CD → Kind**: [overlays/kind-ecr](file:///d:/modern-devops-platform/kubernetes/overlays/kind-ecr/kustomization.yaml) + [modern-devops-kind-ecr.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-kind-ecr.yaml)

Because local `kind` has no cloud IAM/Managed Identity, create a scoped pull secret in the target namespace so Pods do not hit `ImagePullBackOff`:

### A. Connect Local Kind to Private ACR (Track 2 → Kind)
```powershell
kubectl create namespace modern-devops-acr

# Fetch a short-lived ACR access token via Azure CLI (never commit tokens!)
$AcrName = "acrmoderndevopsprod01"
$AcrToken = az acr login --name $AcrName --expose-token --output tsv --query accessToken

kubectl -n modern-devops-acr create secret docker-registry acr-pull-secret `
  --docker-server="${AcrName}.azurecr.io" `
  --docker-username="00000000-0000-0000-0000-000000000000" `
  --docker-password="$AcrToken"

# Reconcile via Argo CD
kubectl apply -f argocd/modern-devops-kind-acr.yaml
kubectl -n modern-devops-acr get pods,svc
```

### B. Connect Local Kind to Private ECR (Track 3 → Kind)
```powershell
kubectl create namespace modern-devops-ecr

# Fetch a 12-hour AWS ECR authorization token (never commit tokens!)
$AwsRegion = "ap-south-1"
$EcrRegistry = "111122223333.dkr.ecr.ap-south-1.amazonaws.com"
$EcrPassword = aws ecr get-login-password --region $AwsRegion

kubectl -n modern-devops-ecr create secret docker-registry ecr-pull-secret `
  --docker-server="$EcrRegistry" `
  --docker-username="AWS" `
  --docker-password="$EcrPassword"

# Reconcile via Argo CD
kubectl apply -f argocd/modern-devops-kind-ecr.yaml
kubectl -n modern-devops-ecr get pods,svc
```
*(Note: ECR tokens expire every 12 hours; refresh `ecr-pull-secret` when expired, or explain in interviews that production off-AWS clusters use `ecr-credential-helper` / a CronJob refresher while EKS uses node IAM roles.)*

---

## Clean Up Cloud Resources Immediately After Lab Practice

```powershell
# AWS teardown
terraform -chdir=terraform/environments/aws/prod destroy

# Azure teardown
terraform -chdir=terraform/environments/azure/prod destroy
```

Record your GitHub Actions run URLs, ACR/ECR digests, and Argo CD sync screenshots (redacted of account IDs/tokens) in [evidence-log.md](file:///d:/modern-devops-platform/docs/evidence-log.md).
