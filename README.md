# Modern DevOps Platform

An end-to-end DevSecOps, GitOps, Cloud IaC, and SRE portfolio platform built around a production-hardened FastAPI microservice—designed as both a working lab and a **Senior / Staff DevOps (50 LPA) interview preparation workspace**.

## Three End-to-End CI/CD → GitOps Tracks Implemented

1. **Git → GitHub Actions → GHCR → Argo CD → Kubernetes (Kind/K8s)**: [ci.yml](file:///d:/modern-devops-platform/.github/workflows/ci.yml), [reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml), [modern-devops-dev.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml), [modern-devops-prod.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-prod.yaml)
2. **Azure Repos → Azure DevOps → ACR → Argo CD → AKS**: [azure-pipelines.yml](file:///d:/modern-devops-platform/azure-pipelines.yml), [azure-pipelines/templates/](file:///d:/modern-devops-platform/azure-pipelines/templates/python-ci-gates.yml), [overlays/aks](file:///d:/modern-devops-platform/kubernetes/overlays/aks/kustomization.yaml), [modern-devops-aks.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-aks.yaml)
3. **Git → Jenkins → ECR → Argo CD → EKS**: [Jenkinsfile](file:///d:/modern-devops-platform/Jenkinsfile), [jenkins/shared-library/](file:///d:/modern-devops-platform/jenkins/shared-library/vars/pythonCi.groovy), [overlays/eks](file:///d:/modern-devops-platform/kubernetes/overlays/eks/kustomization.yaml), [modern-devops-eks.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-eks.yaml)

## What Is Implemented

- **Production-minded FastAPI service** ([app/main.py](file:///d:/modern-devops-platform/app/main.py)): Separate `/healthz` (liveness) and `/readyz` (readiness + graceful drain gate), `/version`, structured JSON logging with `request_id`/`trace_id`, and Prometheus RED metrics (`http_requests_total`, `http_request_duration_seconds`, `http_requests_in_flight`) at `/metrics`.
- **Hardened multi-stage container** ([Dockerfile](file:///d:/modern-devops-platform/Dockerfile)): Non-root UID/GID `10001`, build-arg `GIT_SHA` metadata, minimal runtime stage.
- **Reusable GitHub Actions + DevSecOps pipeline** ([reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml)): `ruff` lint, `pytest-cov` (>=80% coverage), `pip-audit`, `gitleaks` secret scan, Terraform `fmt`/`validate` + `checkov`, Kustomize + OPA `conftest` policy gate ([required-resources.rego](file:///d:/modern-devops-platform/policies/kubernetes/required-resources.rego)), `trivy` image scan, CycloneDX SBOM upload, GHCR push, and keyless `cosign` OIDC signing.
- **Jenkins enterprise pipeline** ([Jenkinsfile](file:///d:/modern-devops-platform/Jenkinsfile)): Parallel lint/tests/coverage (`ruff`, `pytest-cov`), `pip-audit`, OPA `conftest`, Docker build, `trivy` image scan, and shared library ([jenkins/shared-library/](file:///d:/modern-devops-platform/jenkins/shared-library/vars/pythonCi.groovy)).
- **Kubernetes, GitOps & Progressive Delivery**:
  - Kustomize `base` + `dev`/`production` overlays with `ServiceAccount`, `Ingress`, `HPA`, `PDB`, `topologySpreadConstraints`, `preStop` drain hook, bidirectional `NetworkPolicy` (Ingress + DNS Egress), and External Secrets reference ([kubernetes/security/external-secret.yaml](file:///d:/modern-devops-platform/kubernetes/security/external-secret.yaml)).
  - Argo CD applications ([argocd/](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml)) separating auto-synced `dev` from manually approved `prod`.
  - Argo Rollouts canary + Prometheus `AnalysisTemplate` auto-rollback ([modern-devops-rollout.yaml](file:///d:/modern-devops-platform/kubernetes/rollouts/modern-devops-rollout.yaml)).
- **Observability** ([kubernetes/observability/](file:///d:/modern-devops-platform/kubernetes/observability/prometheus-rule.yaml)): `ServiceMonitor`, multi-window SLO error-budget burn-rate + p95 latency `PrometheusRule` alerts, and an importable Grafana RED dashboard ([grafana-dashboard.json](file:///d:/modern-devops-platform/kubernetes/observability/grafana-dashboard.json)).
- **Multi-Cloud Terraform IaC** ([terraform/README.md](file:///d:/modern-devops-platform/terraform/README.md)): Reusable modules for AWS (`aws-vpc`, `aws-eks` with KMS + IRSA + IMDSv2, `aws-ecr` with lifecycle rules, `aws-github-oidc`) and Azure (`azure-acr`, `azure-aks` with VNet + Workload Identity + Azure RBAC), plus isolated environment roots (`aws/dev`, `aws/prod`, `azure/dev`, `azure/prod`).

## Local Verification

```powershell
# Python unit tests (app + SRE coding drills)
D:\modern-devops-platform\.venv\Scripts\python.exe -m pytest -v

# Render Kubernetes manifests
kubectl kustomize kubernetes/overlays/dev
kubectl kustomize kubernetes/overlays/production
kubectl kustomize kubernetes/overlays/aks
kubectl kustomize kubernetes/overlays/eks

# Validate Terraform
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform/environments/aws/prod validate
terraform -chdir=terraform/environments/azure/prod validate
```

## 50 LPA Interview & Architecture Guides

- [Local CI/CD, DevSecOps & GitOps Hands-On Lab](docs/local-cicd-hands-on-lab.md): Complete step-by-step PowerShell runbook to execute every CI/DevSecOps gate, Jenkins, Kind, Argo CD, Prometheus, and Rollouts manually on your local machine first.
- [Remote CI/CD, OIDC & Cloud Setup Guide](docs/remote-cicd-cloud-setup.md): Step-by-step setup for GitHub Actions + GHCR + Cosign OIDC, Azure DevOps + ACR OIDC + AKS, and Jenkins + ECR + EKS.
- [50 LPA Architecture & System Design Guide](docs/architecture-design-50lpa.md): End-to-end architecture diagram plus 4 staff-level designs (Multi-Region DR, IDP, Scale Observability, FinOps).
- [CI/CD, DevSecOps & GitOps Architectural Diagrams](docs/cicd-architecture-diagrams.md): 5 visual Mermaid blueprints covering the 11-stage CI/CD flow, local Dockerized CI gates, Jenkins controller–agent architecture, Kind GitOps/Rollouts cluster, and remote cloud OIDC promotion.
- [50 LPA Internals, Debugging & Coding Prep](docs/senior-interview-qa-50lpa.md): Linux/K8s internals, supply-chain security, DSA patterns, and runnable Python SRE drills ([practice/sre_drills.py](file:///d:/modern-devops-platform/practice/sre_drills.py)).
- [Linux, Networking, Databases & Jan Sprint Plan](docs/linux-networking-db-50lpa.md): Linux USE triage, ALB/Uvicorn keep-alive 502 race, PostgreSQL/PgBouncer & Redis bottlenecks, and a 3-week prep schedule.
- [Study & Interview Guide (Foundations + 83 Q&A)](docs/study-guide-interview.md)
- [Day-by-Day Local Implementation Roadmap](docs/implementation-roadmap.md)
- [Implementation Evidence Log](docs/evidence-log.md)
- [Upgrade Change Log & Verification](docs/change-log-and-verification.md)


## Advanced Platform Engineering & 2027 Interview Preparation

- [Advanced platform engineering roadmap](docs/advanced-platform-engineering-roadmap.md)
- [Advanced platform engineering interview Q&A](docs/advanced-interview-qna.md)
- [₹50 LPA career plan for Jan–Mar 2027](docs/50lpa-career-plan-2027.md)
- [Corrected Day 15 Kubernetes operations lesson](docs/day-15-kubernetes-workload-operations.md)
- [Kubernetes daily health monitor](scripts/k8s-daily-monitor.ps1)

These documents describe the learning and portfolio plan. Repository configuration is not evidence of a successful local or production deployment; see the evidence tracker in each lesson.
