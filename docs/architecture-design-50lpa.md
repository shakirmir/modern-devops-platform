# Senior & Staff DevOps Architecture Design Guide (50 LPA Target)

This guide connects the concrete implementation in this repository with the **system-design, scale, networking, security, and FinOps trade-offs** tested in 40–60 LPA DevOps, SRE, and Platform Engineer interviews.

---

## 1. End-to-End Platform Architecture (Implemented Blueprint)

```mermaid
flowchart LR
    Dev["Developer PR"] --> CI["GitHub Actions Reusable CI"]
    subgraph Gates["Parallel Quality and DevSecOps Gates"]
        CI --> Lint["Ruff + Pytest >=80% Cov"]
        CI --> SCA["pip-audit (SCA)"]
        CI --> Sec["Gitleaks (Secrets)"]
        CI --> IaC["Terraform fmt/validate + Checkov"]
        CI --> OPA["Kustomize + OPA Conftest"]
    end
    Gates --> Build["Docker Multi-Stage Build (UID 10001)"]
    Build --> Scan["Trivy Image Scan + CycloneDX SBOM"]
    Scan --> Sign["GHCR Push + Cosign Keyless OIDC Sign"]
    Sign --> GitOps["GitOps Manifests (Immutable Digest)"]
    GitOps --> Argo["Argo CD Reconciliation"]
    subgraph Cluster["Kubernetes (Kind Local / EKS Prod)"]
        Argo --> Ingress["Ingress + TLS"]
        Ingress --> Svc["Service + EndpointSlice"]
        Svc --> Rollout["Argo Rollouts / Deployment"]
        Rollout --> Pod["Non-Root Read-Only Pod (/readyz, /healthz, preStop)"]
        HPA["HPA + PDB + NetworkPolicy"] -. governs .-> Pod
        Prom["Prometheus + Alerting (SLO Burn Rate)"] --> Rollout
        Prom --> Graf["Grafana RED Dashboard"]
    end
```

### Key Architectural Boundaries Mapped to Repo Files
- **Application & Telemetry**: [app/main.py](file:///d:/modern-devops-platform/app/main.py) separates `/healthz` (liveness) from `/readyz` (dependency/drain gate), emits structured JSON logs with `trace_id`/`request_id`, and exposes Prometheus RED metrics using **low-cardinality route templates**.
- **CI & Supply Chain**: [.github/workflows/reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml) enforces code quality, `pip-audit`, `gitleaks`, `checkov`, `conftest` ([required-resources.rego](file:///d:/modern-devops-platform/policies/kubernetes/required-resources.rego)), `trivy`, CycloneDX SBOM, and keyless `cosign` signing via OIDC.
- **GitOps & Progressive Delivery**: [argocd/](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml) separates auto-synced `dev` from manually approved `prod` ([modern-devops-prod.yaml](file:///d:/modern-devops-platform/argocd/modern-devops-prod.yaml)), while [modern-devops-rollout.yaml](file:///d:/modern-devops-platform/kubernetes/rollouts/modern-devops-rollout.yaml) pairs canary steps with a Prometheus `AnalysisTemplate` for automated rollback.
- **Cloud IaC**: [terraform/environments/aws/prod/main.tf](file:///d:/modern-devops-platform/terraform/environments/aws/prod/main.tf) composes multi-AZ VPC, KMS-encrypted EKS with IRSA OIDC, ECR with lifecycle retention, and keyless GitHub Actions OIDC ([aws-github-oidc](file:///d:/modern-devops-platform/terraform/modules/aws-github-oidc/main.tf)).

---

## 2. Four Staff/Principal Platform System Design Scenarios

### Design 1: Multi-Region Disaster Recovery (RTO < 5m, RPO < 1m)
**Interview prompt:** *"Your payment/API platform runs on EKS in `ap-south-1`. Design active-passive or active-active multi-region DR."*

- **Edge & DNS**: Route 53 latency/failover routing with health checks (or CloudFront + Global Accelerator for sub-second connection draining without DNS TTL caching delays).
- **Compute**: Identical stateless EKS clusters in `ap-south-1` and `ap-southeast-1` reconciled from the same GitOps repo via Argo CD ApplicationSets. Warm standby keeps `minReplicas` pre-scaled so cold cluster auto-scaling doesn't blow the 5-minute RTO.
- **Data Tier (the real bottleneck)**:
  - Active-active writes introduce split-brain and conflict resolution complexity. Prefer **active-passive** (single primary writer + Aurora Global Database async replication, typically < 1s lag) or shard writes by tenant geography.
  - **Failover trap**: Never auto-promote a standby DB blindly on a transient network blip—use multi-signal health checks and automated runbooks with explicit failover guardrails.
- **Container Registry & Secrets**: Cross-region ECR replication so the DR region pulls local images even if the primary region is down; replicate secrets via AWS Secrets Manager multi-region replication + External Secrets Operator.

---

### Design 2: Internal Developer Platform (IDP) for 200+ Microservices
**Interview prompt:** *"Developers wait 2 weeks for infra tickets. Design a self-service IDP without sacrificing security or cost."*

- **Golden Path Templates**: Service scaffolding (Backstage or GitHub template repo) generates the FastAPI/Go service, reusable CI caller ([ci.yml](file:///d:/modern-devops-platform/.github/workflows/ci.yml)), Kustomize/Helm base, ServiceMonitor, and Argo CD `ApplicationSet`.
- **Policy Guardrails (Shift-Left + Admission)**:
  - CI runs OPA/Conftest ([required-resources.rego](file:///d:/modern-devops-platform/policies/kubernetes/required-resources.rego)) and Checkov before merge so developers get feedback in 60 seconds, not after deploy.
  - Cluster runs Kyverno/Gatekeeper to verify Cosign image signatures and block `:latest`, privileged pods, or missing resource limits at admission time.
- **Multi-Tenancy Model**:
  - Soft multi-tenancy (internal teams): Namespace-per-team + `ResourceQuota` + `LimitRange` + `NetworkPolicy` (default deny ingress/egress, explicit DNS/ingress allow) + dedicated IRSA IAM roles per service account.
  - Hard multi-tenancy (untrusted external workloads): Separate clusters or node pools with gVisor/Kata Containers.

---

### Design 3: Observability & SLO Alerting at Scale
**Interview prompt:** *"Prometheus is OOMing at 10M active series and engineers ignore PagerDuty alerts. Fix it."*

1. **Tame Cardinality First**:
   - Never put `user_id`, `request_id`, or raw URL paths (`/users/12345`) into Prometheus labels. Notice how [app/main.py](file:///d:/modern-devops-platform/app/main.py) resolves the FastAPI **route template** (`_resolve_route_template`) rather than raw `request.url.path`.
   - Use metric relabeling (`drop` unused high-cardinality metrics at scrape time).
2. **Scale Storage**:
   - Pair local Prometheus (short 24h retention) with `remote_write` or Thanos/Mimir backed by S3 object storage for long-term querying and cross-cluster federation.
3. **Replace Noisy Thresholds with Multi-Window SLO Burn-Rate Alerts**:
   - Instead of paging on every CPU spike, define a **99.9% availability SLO** (43.2 minutes error budget per 30 days) and page only on sustained budget burn:
     - **Fast burn (page)**: > 14.4x burn rate over 1h AND 5m (consumes 2% of monthly budget in 1 hour).
     - **Slow burn (ticket)**: > 3x burn rate over 6h AND 30m.
   - See [prometheus-rule.yaml](file:///d:/modern-devops-platform/kubernetes/observability/prometheus-rule.yaml) for the multi-window pattern implemented in this repo.
4. **Logs & Traces Correlation**:
   - Inject `trace_id` into JSON logs ([app/main.py](file:///d:/modern-devops-platform/app/main.py)) so on-call engineers jump directly from a 5xx alert -> Grafana RED panel -> Tempo/Jaeger trace -> Loki JSON log lines.

---

### Design 4: FinOps & Cutting Cloud Spend by 35–50%
**Interview prompt:** *"Our AWS EKS + networking bill doubled this quarter. Where do you look first and how do you fix it sustainably?"*

1. **Compute Right-Sizing & Karpenter + Spot**:
   - Compare `kubectl top` / p95 usage vs `requests` — teams routinely over-request 3–4x.
   - Replace static ASG node groups with **Karpenter** consolidating fragmented nodes and mixing On-Demand (control/critical baseline) + Spot (stateless workers protected by PDBs + `topologySpreadConstraints`).
2. **Hidden Networking Costs (Often 20–30% of AWS bills)**:
   - **NAT Gateway data processing** ($0.045/GB): Route S3, ECR, STS, and CloudWatch traffic through **VPC Gateway/Interface Endpoints** instead of NAT Gateways.
   - **Cross-AZ traffic** ($0.01/GB each way): Enable **Topology Aware Routing** (`service.kubernetes.io/topology-mode: Auto`) for chatty east-west microservices.
   - **Non-prod NAT savings**: Our [aws-vpc module](file:///d:/modern-devops-platform/terraform/modules/aws-vpc/main.tf) parameterizes `single_nat_gateway = true` for `dev` and `false` for `prod`.
3. **Registry & Log Hygiene**:
   - Enforce **ECR Lifecycle Policies** ([aws-ecr/main.tf](file:///d:/modern-devops-platform/terraform/modules/aws-ecr/main.tf)) to expire untagged layers after 7 days and retain only the last 30 tagged images.
   - Set CloudWatch/Loki retention policies (7–30 days for debug/dev, 90+ days only for audit logs) and drop health-check access log noise at the ingress/router where appropriate.
