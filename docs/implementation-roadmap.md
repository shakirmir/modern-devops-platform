# Modern DevOps Platform: Local Implementation Roadmap

This is the executable companion to the daywise handbook. Follow the days in order. A day is complete only after its validation succeeds and the result is recorded in `docs/evidence-log.md`.

## Before starting

Use PowerShell from the repository root:

```powershell
Set-Location D:\modern-devops-platform
git status
docker version
kubectl version --client
kind version
terraform version
```

Do not put passwords, cloud keys, kubeconfigs, or tokens in this repository. The local lab uses Docker Desktop and Kind. Azure, AWS, and remote registries are later optional steps.

## Completion rules

- Record the exact command, date, result, and evidence location after each day.
- Review `git diff` and `terraform plan` before making changes.
- Use a commit SHA or image digest for an environment release; never promote `latest`.

## Day 1: application, tests, and Docker

**Files:** `app/main.py`, `tests/test_main.py`, `requirements.txt`, and `Dockerfile`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
docker build -t modern-devops-api:dev .
docker run --rm -p 8000:8000 modern-devops-api:dev
# In another PowerShell window:
Invoke-RestMethod http://localhost:8000/health
Invoke-WebRequest http://localhost:8000/metrics | Select-Object -Expand Content
```

**Pass:** all tests pass, `/health` returns `healthy`, and `/metrics` has Prometheus data. Stop the container with `Ctrl+C`.

## Day 2: reusable GitHub Actions CI

**Files:** `.github/actions/python-setup/action.yml`, `.github/workflows/ci.yml`, and `.github/workflows/reusable-ci.yml`.

1. Read the caller workflow, reusable workflow, then composite action.
2. Commit a non-secret documentation change to a covered branch.
3. Confirm Test, Dependency audit, and Build Docker image succeed in GitHub Actions.
4. Inspect the `junit-test-results` artifact.

**Pass:** one green hosted workflow and its JUnit artifact.

## Day 3: Jenkins enterprise pipeline

**Files:** `docker-compose.jenkins.yml`, `Jenkinsfile`, `jenkins/controller/`, and `jenkins/shared-library/`.

1. Start Docker Desktop and run `docker compose -f docker-compose.jenkins.yml up --build`.
2. Complete the setup wizard and create an administrator account.
3. Register a Linux Docker-capable agent with labels `linux` and `docker`; do not mount Docker into the controller.
4. Register `jenkins/shared-library` as `modern-devops-shared-library`.
5. Create a Pipeline-from-SCM job and run it with `PUBLISH_IMAGE=false`.

**Pass:** a JUnit result is published and the image is built/inspected. Keep registry publishing disabled until Day 9.

## Day 4: tests, coverage, and quality gates

```powershell
.\.venv\Scripts\python.exe -m pip install pytest-cov
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-report=xml:coverage.xml
```

Upload reports from CI, baseline current coverage, then decide a threshold. Do not claim a SonarQube gate without a server, project, token, and gate result.

**Pass:** tests pass and `coverage.xml` is generated.

## Day 5: container hardening and scan

Confirm the Dockerfile runs as UID `10001` and `.dockerignore` excludes Git metadata, virtual environments, and `.env` files. After installing Trivy by an approved method:

```powershell
docker build -t modern-devops-api:day5 .
docker image inspect modern-devops-api:day5
trivy image --severity HIGH,CRITICAL modern-devops-api:day5
```

**Pass:** the image runs non-root and findings are reviewed. Accepted findings need an owner and expiry.

## Day 6: Kubernetes workload

**Files:** `kind/cluster.yaml`, `kubernetes/base/`, and `kubernetes/overlays/dev/`.

```powershell
kind create cluster --config kind/cluster.yaml
docker build -t modern-devops-api:dev .
kind load docker-image modern-devops-api:dev --name modern-devops
kubectl kustomize kubernetes/overlays/dev
kubectl apply -k kubernetes/overlays/dev
kubectl -n modern-devops rollout status deployment/modern-devops-api
kubectl -n modern-devops get pods,svc,hpa,pdb
kubectl -n modern-devops port-forward service/modern-devops-api 8000:80
```

**Pass:** a ready Pod serves `/health`; HPA, PDB, resources, and NetworkPolicy render. Reuse the existing cluster if it exists.

## Day 7: ingress, networking, and TLS

1. Confirm an ingress controller exists in the existing Kind cluster.
2. Check the Service selectors and EndpointSlices before creating an Ingress.
3. Add a hostname and TLS only after DNS/host routing and an issuer are ready.

```powershell
kubectl -n modern-devops get svc,endpointslice,pods
kubectl get pods -n ingress-nginx
kubectl get ingress -A
```

**Pass:** ingress traffic reaches a ready Pod through the intended Service.

## Day 8: Argo CD GitOps

**Files:** `argocd/modern-devops-dev.yaml` and `argocd/modern-devops-observability.yaml`.

```powershell
kubectl get pods -n argocd
kubectl apply -f argocd/modern-devops-dev.yaml
kubectl get applications -n argocd
kubectl describe application modern-devops-dev -n argocd
```

Check `targetRevision` and path first. In a disposable lab, scale the deployment and observe self-heal.

**Pass:** Argo CD reports Synced and Healthy and corrects the deliberate drift. Make normal changes in Git, not directly in the cluster.

## Day 9: registry publishing and promotion

Use GHCR first. Create a package with least-privilege permissions, publish a commit-SHA tag, inspect its digest, then update the GitOps image reference with that digest through a reviewed commit.

```powershell
$Tag = git rev-parse --short HEAD
$Image = "ghcr.io/<github-owner>/modern-devops-platform"
docker tag modern-devops-api:dev "${Image}:$Tag"
# Authenticate outside Git using a least-privilege token.
docker push "${Image}:$Tag"
docker buildx imagetools inspect "${Image}:$Tag"
```

**Pass:** the digest is in the evidence log and the deployment points to the immutable artifact. Never commit a registry token.

## Day 10: Terraform foundations

Terraform belongs in `terraform/`. Format and validate locally before any cloud action:

```powershell
terraform -chdir=terraform/environments/azure/dev init -backend=false
terraform -chdir=terraform/environments/azure/dev fmt -check -recursive
terraform -chdir=terraform/environments/azure/dev validate
terraform -chdir=terraform/environments/aws/dev init -backend=false
terraform -chdir=terraform/environments/aws/dev fmt -check -recursive
terraform -chdir=terraform/environments/aws/dev validate
```

**Pass:** validation succeeds. Do not run `apply` until remote state is configured and the plan is reviewed.

## Day 11: Terraform remote state and locking

Create state storage separately from workload resources only after cloud approval. Enable encryption, versioning, least privilege, and locking. Copy backend values outside Git, back up state, and run `terraform init -migrate-state` only after review.

**Pass:** each cloud/environment has a separate remote state key and recovery owner. Do not routinely use `-lock=false`.

## Day 12: modules and environments

Keep reusable resources under `terraform/modules/` and isolated Azure/AWS environment roots under `terraform/environments/`. Use `for_each` for named repositories. Use `moved` blocks for refactors and `import` blocks for existing resources.

**Pass:** each root passes `fmt`, `validate`, and a reviewed no-surprise plan.

## Day 13: DevSecOps gates

Dependency auditing is already in GitHub Actions and Jenkins. Add secret scanning, Checkov after Terraform exists, Trivy filesystem/image scans, and a policy test requiring Kubernetes requests and limits.

```powershell
python -m pip install checkov
checkov -d terraform --framework terraform
trivy fs --scanners vuln,misconfig,secret --severity HIGH,CRITICAL .
```

**Pass:** a deliberately unsafe configuration fails a gate and its corrected version passes. Record severity policy, exception owner, justification, compensating control, and expiry.

## Day 14: progressive delivery with Argo Rollouts

Confirm the existing Kind and Argo CD lab first. Install the controller only if its CRD is absent. Validate the demo manifest server-side, apply it through GitOps, then observe pause, promotion, and abort.

```powershell
kubectl get crd rollouts.argoproj.io
kubectl apply --dry-run=server -f kubernetes/rollouts/demo-rollout.yaml
kubectl apply -f kubernetes/rollouts/demo-rollout.yaml
kubectl get rollouts -n devops-demo
```

**Pass:** a new ReplicaSet appears, the rollout pauses, promotion makes it stable, and abort returns to the previous stable revision. Without traffic routing, `setWeight` is approximate, not an exact request percentage.

## Evidence to retain

Keep safe command output, non-secret screenshots, run URLs, image digests, Terraform plan summaries, and Argo CD status. Never upload tokens, kubeconfigs, registry credentials, cloud account IDs, or private endpoints.
