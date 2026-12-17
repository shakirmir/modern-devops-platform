# CI/CD, DevSecOps & GitOps Architectural Diagrams (Every Track + Interview Scripts)

Visual reference and **60-second spoken explanation scripts** for every delivery track in `modern-devops-platform`.

---

## Side-by-Side Comparison Matrix

| Layer | Track 1 (GitHub + K8s) | Track 2A (Azure + AKS) | Track 2B (Azure + Kind) | Track 3A (Jenkins + EKS) | Track 3B (Jenkins + Kind) |
|---|---|---|---|---|---|
| **Source** | Git / GitHub | Azure Repos | Azure Repos | Git / GitHub | Git / GitHub |
| **CI** | GitHub Actions | Azure DevOps YAML | Azure DevOps YAML | Jenkins + Shared Lib | Jenkins + Shared Lib |
| **Registry** | GHCR (`ghcr.io`) | ACR Premium | ACR | Amazon ECR | Amazon ECR |
| **Image Auth (Pull)** | Public / GHCR Token | AKS `AcrPull` (Managed ID) | `acr-pull-secret` on SA | EKS Node IAM Role | `ecr-pull-secret` (12h token) on SA |
| **Overlay** | `overlays/dev` or `production` | `overlays/aks` | `overlays/kind-acr` | `overlays/eks` | `overlays/kind-ecr` |
| **Argo CD App** | `modern-devops-dev` / `prod` | `modern-devops-aks` | `modern-devops-kind-acr` | `modern-devops-eks` | `modern-devops-kind-ecr` |
| **Ingress** | `nginx` Ingress | `nginx` + `cert-manager` | `nginx` (HTTP lab) | AWS `alb` (`target-type: ip`) | `nginx` (HTTP lab) |

---

## Track 1: Git → GitHub Actions → GHCR → Argo CD → K8s (Kind / Cluster)

```mermaid
flowchart LR
    Git1["Git / GitHub PR"] --> GHA["GitHub Actions (reusable-ci.yml)"]
    subgraph Gates1["Quality & DevSecOps Gates"]
        GHA --> Q1["Ruff + Pytest >=80% + pip-audit"]
        GHA --> S1["Gitleaks + Checkov + OPA Conftest"]
        Q1 & S1 --> B1["Multi-Stage Docker Build (UID 10001) + Trivy + SBOM"]
    end
    B1 -->|"OIDC GITHUB_TOKEN + Cosign"| GHCR["GHCR (Immutable @sha256 digest)"]
    GHCR -->|"GitOps PR bumps digest"| Overlay1["overlays/dev or overlays/production"]
    Overlay1 -->|"Reconciles"| Argo1["Argo CD (dev auto-sync / prod manual)"]
    Argo1 --> K8s["Kind / K8s Cluster (nginx Ingress + HPA + PDB + NetworkPolicy)"]
    K8s --> Roll1["Argo Rollouts + Prometheus AnalysisTemplate"]
```

**How to explain in an interview:**
- *"Commits trigger our reusable GitHub Actions workflow (`reusable-ci.yml`), which runs linting, 80% coverage tests, `pip-audit`, `gitleaks`, `checkov`, and OPA `conftest` before building a single non-root container image."*
- *"The image is scanned with Trivy, an SBOM is archived, and on `main` it pushes to GHCR and signs the `@sha256` digest keylessly via Sigstore Cosign OIDC. Argo CD reconciles the Kustomize overlay onto Kind/Kubernetes, while Argo Rollouts gates canary traffic against Prometheus 5xx and p95 latency SLOs."*

---

## Track 2A: Azure Repos → Azure DevOps → ACR → Argo CD → AKS

```mermaid
flowchart LR
    AzRepo["Azure Repos (PR / main)"] --> AzDO["Azure DevOps (azure-pipelines.yml)"]
    subgraph Templates["Reusable YAML Templates"]
        AzDO --> T1["python-ci-gates.yml: Ruff, Pytest, pip-audit, TF, Checkov, Conftest"]
        T1 --> T2["acr-build-push.yml: Docker Build, Trivy, Syft SBOM"]
    end
    T2 -->|"Entra Workload Identity OIDC"| ACR["Azure Container Registry (ACR)"]
    ACR -->|"Environment Approvals (aks-staging -> aks-production)"| T3["gitops-promote.yml (@sha256 digest)"]
    T3 --> OverlayAKS["kubernetes/overlays/aks"]
    OverlayAKS -->|"Pull-Based Sync"| ArgoAKS["Argo CD (modern-devops-aks.yaml)"]
    ArgoAKS --> AKS["Azure Kubernetes Service (AKS: Workload Identity, Azure RBAC, AcrPull)"]
```

**How to explain in an interview:**
- *"Azure Pipelines uses reusable YAML templates (`python-ci-gates.yml`, `acr-build-push.yml`, `gitops-promote.yml`) and Workload Identity Federation (OIDC) so there are zero expiring Service Principal secrets."*
- *"We build and scan once, push an immutable tag/digest to ACR, and promote the exact same digest across Azure DevOps Environment approval gates (`aks-staging` → `aks-production`) into `kubernetes/overlays/aks`. Argo CD reconciles AKS, and AKS pulls from ACR using its kubelet `AcrPull` role assignment without any static pull secrets."*

---

## Track 2B (Hybrid Lab): Azure Repos → Azure DevOps → ACR → Argo CD → Kind

```mermaid
flowchart LR
    AzRepoK["Azure Repos"] --> AzDOK["Azure DevOps Pipeline (azure-pipelines.yml)"]
    AzDOK -->|"Lint, Test, Trivy, SBOM + OIDC Push"| ACRK["Azure Container Registry (ACR)"]
    ACRK -->|"Promote tag/digest"| OverlayKA["kubernetes/overlays/kind-acr"]
    OverlayKA -->|"Pull-Based Sync"| ArgoKA["Argo CD (modern-devops-kind-acr.yaml)"]
    ACRK -.->|"acr-pull-secret on ServiceAccount"| KindACR["Local Kind Cluster (ns: modern-devops-acr, nginx Ingress)"]
    ArgoKA --> KindACR
```

**How to explain in an interview:**
- *"To test real ACR artifacts and Argo CD GitOps locally without paying for AKS nodes, `overlays/kind-acr` targets a local Kind cluster in namespace `modern-devops-acr`."*
- *"Because Kind has no Azure Managed Identity, the overlay patches `imagePullSecrets: [acr-pull-secret]` onto the Pod's `ServiceAccount` using a short-lived ACR token (`az acr login --expose-token`) and switches Ingress TLS redirect off for local HTTP testing."*

---

## Track 3A: Git → Jenkins → ECR → Argo CD → EKS

```mermaid
flowchart LR
    Git3["Git SCM"] --> Ctrl["Jenkins Controller (No Docker Socket)"]
    Ctrl -->|"Schedules on linux && docker"| Agent["Jenkins Docker Agent + Shared Library"]
    subgraph Gates3["Parallel Gates + Build"]
        Agent --> P1["Ruff + Pytest >=80% + JUnit"]
        Agent --> P2["pip-audit"]
        Agent --> P3["OPA Conftest (Rego)"]
        P1 & P2 & P3 --> B3["docker.build + Trivy + Syft SBOM"]
    end
    B3 -->|"IAM Role: aws ecr get-login-password"| ECR["Amazon ECR (Immutable Tags + Lifecycle Policy)"]
    ECR -->|"Manual input Approval Stage"| OverlayEKS["kubernetes/overlays/eks"]
    OverlayEKS -->|"Reconciles"| ArgoEKS["Argo CD (modern-devops-eks.yaml)"]
    ArgoEKS --> EKS["Amazon EKS (3-AZ VPC, IRSA, KMS Secrets, ALB target-type: ip)"]
```

**How to explain in an interview:**
- *"The Jenkins controller stays isolated (no Docker socket mounted) and delegates work to `linux && docker` agents running our shared library (`modern-devops-shared-library`)."*
- *"After parallel quality, dependency, and OPA policy gates pass, Jenkins builds the image, runs Trivy and Syft SBOM, authenticates to Amazon ECR using an IAM role (`aws ecr get-login-password`), captures the `@sha256` digest, and pauses at a manual `input` approval before updating `overlays/eks` for Argo CD to reconcile onto EKS behind an AWS ALB (`target-type: ip`, `/readyz` healthcheck)."*

---

## Track 3B (Hybrid Lab): Git → Jenkins → ECR → Argo CD → Kind

```mermaid
flowchart LR
    Git3K["Git SCM"] --> JenkK["Local Jenkins Lab (docker-compose.jenkins.yml)"]
    JenkK -->|"Parallel Gates, Trivy, SBOM + IAM Push"| ECRK["Amazon ECR"]
    ECRK -->|"Promote tag/digest"| OverlayKE["kubernetes/overlays/kind-ecr"]
    OverlayKE -->|"Pull-Based Sync"| ArgoKE["Argo CD (modern-devops-kind-ecr.yaml)"]
    ECRK -.->|"ecr-pull-secret 12h token on ServiceAccount"| KindECR["Local Kind Cluster (ns: modern-devops-ecr, nginx Ingress)"]
    ArgoKE --> KindECR
```

**How to explain in an interview:**
- *"This hybrid path runs Jenkins locally via `docker-compose.jenkins.yml`, pushes to Amazon ECR, and lets Argo CD reconcile `overlays/kind-ecr` onto my local Kind cluster."*
- *"Since local Kind runs outside AWS, `overlays/kind-ecr` switches Ingress from `alb` to local `nginx` and attaches `ecr-pull-secret` (12-hour `aws ecr get-login-password` token) on the `ServiceAccount` — which is also why off-AWS production clusters need an automated token refresher or `ecr-credential-helper`."*

---

## Local CI & DevSecOps Execution Flow (Windows + Docker Desktop)

```mermaid
flowchart LR
    WS["Local Repo (D:\\modern-devops-platform)"]
    WS --> Pytest["Local .venv: pytest -v (10 Tests) & pip_audit"]
    WS --> Native["Native CLIs: terraform fmt/validate & kubectl kustomize"]
    WS --> Docker["Docker Desktop Containers: conftest, gitleaks, checkov, trivy, syft"]
    WS --> JenkinsLocal["docker-compose.jenkins.yml (Local Controller Lab)"]
    WS --> KindLocal["Kind Cluster + Argo CD + Argo Rollouts + Prometheus"]
```
