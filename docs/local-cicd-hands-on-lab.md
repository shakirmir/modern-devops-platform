# Local CI/CD, DevSecOps & GitOps Hands-On Lab (By Track)

Use this runbook to practice **Track 1, Track 2, and Track 3** manually on your local Windows machine (`D:\modern-devops-platform`) with zero cloud spend, before moving to [remote-cicd-cloud-setup.md](file:///d:/modern-devops-platform/docs/remote-cicd-cloud-setup.md).

---

## Shared Local Foundation (Required for All 3 Tracks)

### Step 0: Verify Local Tools (PowerShell)
Start **Docker Desktop**, then run:
```powershell
Set-Location D:\modern-devops-platform
docker version
kubectl version --client
kind version
helm version
terraform version
```

### Step 1: Run the App, RED Metrics & SRE Coding Drills
```powershell
# Run all 10 unit tests (7 API/telemetry tests + 3 SRE coding drills)
.\.venv\Scripts\python.exe -m pytest -v

# Start FastAPI locally
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```
In a **second PowerShell window**:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
Invoke-RestMethod http://127.0.0.1:8000/readyz
Invoke-RestMethod http://127.0.0.1:8000/version
Invoke-WebRequest http://127.0.0.1:8000/metrics | Select-Object -ExpandProperty Content | Select-String "http_requests_total"
```
Stop `uvicorn` with `Ctrl+C`.

### Step 2: Shared Container Build & Security Gates
```powershell
$Sha = git rev-parse --short HEAD

# Multi-stage non-root build + UID check (should return uid=10001)
docker build --build-arg GIT_SHA=$Sha -t "modern-devops-api:$Sha" -t modern-devops-api:dev .
docker run --rm --entrypoint id modern-devops-api:dev

# Dependency audit, lint/coverage, secret scan, image scan, and SBOM
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt
docker run --rm -v "${PWD}:/app" -w /app python:3.12-slim sh -c `
  "pip install -q -r requirements.txt ruff pytest-cov && ruff check app practice tests && pytest -q --cov=app --cov-fail-under=80"
docker run --rm -v "${PWD}:/path" zricethezav/gitleaks:latest detect --source="/path" --no-git
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.58.1 image --severity HIGH,CRITICAL modern-devops-api:dev
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock anchore/syft:latest modern-devops-api:dev -o cyclonedx-json > sbom.cdx.json
Remove-Item sbom.cdx.json
```

---

## Track 1 (Local): Git → GitHub Actions → GHCR → Argo CD → K8s (Kind)

Simulates [.github/workflows/reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml), [overlays/dev](file:///d:/modern-devops-platform/kubernetes/overlays/dev/kustomization.yaml), [overlays/production](file:///d:/modern-devops-platform/kubernetes/overlays/production/kustomization.yaml), [argocd/modern-devops-dev.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml), and [modern-devops-rollout.yaml](file:///d:/modern-devops-platform/kubernetes/rollouts/modern-devops-rollout.yaml).

### 1.1 Run Track 1 Policy & IaC Gates Locally
```powershell
docker run --rm -v "${PWD}:/work" -w /work openpolicyagent/conftest:v0.56.0 verify -p policies/kubernetes
foreach ($overlay in @('kubernetes/overlays/dev','kubernetes/overlays/production')) {
  kubectl kustomize $overlay | docker run --rm -i -v "${PWD}:/work" -w /work openpolicyagent/conftest:v0.56.0 test -p policies/kubernetes -
}
docker run --rm -v "${PWD}:/work" -w /work openpolicyagent/conftest:v0.56.0 test -p policies/kubernetes kubernetes/rollouts/modern-devops-rollout.yaml
terraform -chdir=terraform fmt -check -recursive
docker run --rm -v "${PWD}:/tf" bridgecrew/checkov:latest -d /tf/terraform --framework terraform
```

### 1.2 Deploy to Local Kind Cluster & Verify Workloads
```powershell
kind create cluster --config kind/cluster.yaml
kind load docker-image modern-devops-api:dev --name modern-devops
kubectl apply -k kubernetes/overlays/dev
kubectl -n modern-devops rollout status deployment/modern-devops-api
kubectl -n modern-devops get pods,svc,endpointslice,hpa,pdb,networkpolicy
.\scripts\k8s-daily-monitor.ps1
kubectl -n modern-devops port-forward service/modern-devops-api 8000:80
```

### 1.3 Install Argo CD, Prometheus/Grafana & Argo Rollouts in Kind
> **Important:** [modern-devops-dev.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml) tracks `targetRevision: main` on GitHub. Push and merge your branch to `main` first (or temporarily change `targetRevision` to your pushed branch).

```powershell
# Argo CD + self-heal test
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argocd/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deployment/argocd-server --timeout=180s
kubectl apply -f argocd/modern-devops-dev.yaml
kubectl -n modern-devops scale deployment/modern-devops-api --replicas=3
kubectl -n modern-devops get pods -w

# Prometheus Operator + Grafana + SLO alerts
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack `
  --namespace monitoring --create-namespace
kubectl apply -f argocd/modern-devops-observability.yaml

# Argo Rollouts canary + Prometheus AnalysisTemplate
kubectl create namespace argo-rollouts
kubectl apply -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
kubectl apply -f kubernetes/rollouts/modern-devops-rollout.yaml
kubectl get rollouts,analysistemplate -n modern-devops
```

### 1.4 Hands-On Failure Drills in Kind
1. **ImagePullBackOff**: Patch Deployment image to `modern-devops-api:nonexistent` → inspect `kubectl -n modern-devops describe pod` → restore `dev`.
2. **Broken Readiness**: Patch `readinessProbe` path to `/bad-path` → observe `kubectl -n modern-devops get endpointslices` has zero ready endpoints → restore `/readyz`.

*(Remote step: GitHub Actions hosted runner + GHCR push + Cosign OIDC signing are in [remote-cicd-cloud-setup.md](file:///d:/modern-devops-platform/docs/remote-cicd-cloud-setup.md#track-1-git--github-actions--ghcr--argo-cd--k8s).)*

---

## Track 2 (Local): Azure Repos → Azure DevOps → ACR → Argo CD → Kind

Runs the local validation & **Kind** deployment path for [azure-pipelines.yml](file:///d:/modern-devops-platform/azure-pipelines.yml), [overlays/kind-acr](file:///d:/modern-devops-platform/kubernetes/overlays/kind-acr/kustomization.yaml), and [argocd/modern-devops-kind-acr.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-kind-acr.yaml).

> **Local Boundary:** Azure DevOps Pipelines (`AzureCLI@2` OIDC service connection + Environment approval UI) execute on Azure DevOps; locally you validate the YAML, ACR/Azure Terraform, `overlays/kind-acr`, and deploy into your local **Kind** cluster.

### 2.1 Validate Azure Pipelines YAML, Azure Terraform & `kind-acr` Overlay
```powershell
# 1. Validate YAML syntax of azure-pipelines.yml and all templates
.\.venv\Scripts\python.exe -c "import yaml, glob; files = ['azure-pipelines.yml'] + glob.glob('azure-pipelines/templates/*.yml'); [yaml.safe_load(open(f, encoding='utf-8')) for f in files]; print(f'AZURE_YAML_OK ({len(files)} files)')"

# 2. Validate Azure Terraform roots
terraform -chdir=terraform/environments/azure/dev validate
terraform -chdir=terraform/environments/azure/prod validate
docker run --rm -v "${PWD}:/tf" bridgecrew/checkov:latest -d /tf/terraform/environments/azure --framework terraform

# 3. Render kind-acr overlay and validate against OPA Conftest policies
kubectl kustomize kubernetes/overlays/kind-acr | docker run --rm -i -v "${PWD}:/work" -w /work openpolicyagent/conftest:v0.56.0 test -p policies/kubernetes -

# 4. Validate Argo CD Kind-ACR Application YAML
.\.venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('argocd/modern-devops-kind-acr.yaml', encoding='utf-8')); print('ARGOCD_KIND_ACR_OK')"
```

### 2.2 Pull From ACR Into Local Kind via Argo CD
```powershell
kubectl create namespace modern-devops-acr

# Fetch a short-lived ACR token (never commit tokens!) and create imagePullSecret in Kind
$AcrName = "acrmoderndevopsprod01"
$AcrToken = az acr login --name $AcrName --expose-token --output tsv --query accessToken
kubectl -n modern-devops-acr create secret docker-registry acr-pull-secret `
  --docker-server="${AcrName}.azurecr.io" `
  --docker-username="00000000-0000-0000-0000-000000000000" `
  --docker-password="$AcrToken"

# Reconcile overlays/kind-acr into Kind via Argo CD
kubectl apply -f argocd/modern-devops-kind-acr.yaml
kubectl -n modern-devops-acr get pods,svc
```
*(For Azure DevOps OIDC setup & real AKS deployment, see [remote-cicd-cloud-setup.md](file:///d:/modern-devops-platform/docs/remote-cicd-cloud-setup.md#track-2-azure-repos--azure-devops--acr--argo-cd--aks).)*

---

## Track 3 (Local): Git → Jenkins → ECR → Argo CD → Kind

Runs [docker-compose.jenkins.yml](file:///d:/modern-devops-platform/docker-compose.jenkins.yml) + [Jenkinsfile](file:///d:/modern-devops-platform/Jenkinsfile) locally and reconciles [overlays/kind-ecr](file:///d:/modern-devops-platform/kubernetes/overlays/kind-ecr/kustomization.yaml) via [argocd/modern-devops-kind-ecr.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-kind-ecr.yaml) onto **Kind**.

### 3.1 Start Local Jenkins Controller & Run Pipeline
```powershell
docker compose -f docker-compose.jenkins.yml up --build
```
1. Open `http://localhost:8080`, finish the setup wizard, and register a Linux Docker-capable agent with labels `linux` and `docker`.
2. In **Manage Jenkins → System → Global Pipeline Libraries**, register `jenkins/shared-library` as `modern-devops-shared-library`.
3. Create a Pipeline-from-SCM job pointing to [Jenkinsfile](file:///d:/modern-devops-platform/Jenkinsfile) and run with **`PUBLISH_TO_ECR=false`** (local CI/scan only) or **`PUBLISH_TO_ECR=true`** (if pushing to ECR).

### 3.2 Validate AWS Terraform & `kind-ecr` Overlay Locally
```powershell
# 1. Validate AWS Terraform roots
terraform -chdir=terraform/environments/aws/dev validate
terraform -chdir=terraform/environments/aws/prod validate
docker run --rm -v "${PWD}:/tf" bridgecrew/checkov:latest -d /tf/terraform/environments/aws --framework terraform

# 2. Render kind-ecr overlay and test with OPA Conftest
kubectl kustomize kubernetes/overlays/kind-ecr | docker run --rm -i -v "${PWD}:/work" -w /work openpolicyagent/conftest:v0.56.0 test -p policies/kubernetes -

# 3. Validate Argo CD Kind-ECR Application YAML
.\.venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('argocd/modern-devops-kind-ecr.yaml', encoding='utf-8')); print('ARGOCD_KIND_ECR_OK')"
```

### 3.3 Pull From ECR Into Local Kind via Argo CD
```powershell
kubectl create namespace modern-devops-ecr

# Fetch a 12-hour ECR token (never commit tokens!) and create imagePullSecret in Kind
$AwsRegion = "ap-south-1"
$EcrRegistry = "111122223333.dkr.ecr.ap-south-1.amazonaws.com"
$EcrPassword = aws ecr get-login-password --region $AwsRegion
kubectl -n modern-devops-ecr create secret docker-registry ecr-pull-secret `
  --docker-server="$EcrRegistry" `
  --docker-username="AWS" `
  --docker-password="$EcrPassword"

# Reconcile overlays/kind-ecr into Kind via Argo CD
kubectl apply -f argocd/modern-devops-kind-ecr.yaml
kubectl -n modern-devops-ecr get pods,svc
```
*(For live EKS deployment, see [remote-cicd-cloud-setup.md](file:///d:/modern-devops-platform/docs/remote-cicd-cloud-setup.md#track-3-git--jenkins--ecr--argo-cd--eks).)*

---

## Record Evidence & Clean Up

Log every passed stage, image digest, and debugged failure in [evidence-log.md](file:///d:/modern-devops-platform/docs/evidence-log.md).

Clean up local cluster & Jenkins anytime:
```powershell
kind delete cluster --name modern-devops
docker compose -f docker-compose.jenkins.yml down
```
