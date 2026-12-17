# Advanced Platform Engineering Roadmap — 2027

**Target:** Senior/Lead DevOps and Platform Engineering interviews (Jan–Mar 2027).  
**Primary cloud:** Azure. **Secondary cloud:** AWS.  
**Lab:** Existing Windows 11 + Docker Desktop + Kind + Argo CD. Reuse these; do not create duplicate clusters.

## Current repository baseline (read before extending)
The README currently describes a substantial portfolio implementation:
- FastAPI service with health/readiness/version endpoints, structured logs and Prometheus RED metrics.
- Multi-stage non-root Docker image.
- Reusable GitHub Actions workflow with tests, coverage, dependency/secret/IaC/Kubernetes policy/image scanning, SBOM upload and keyless Cosign signing.
- Jenkins pipeline and shared library.
- Kustomize overlays, Argo CD, Argo Rollouts canary analysis and production manual approval.
- Prometheus rules, SLO burn-rate alerts and Grafana dashboard.
- Terraform modules for Azure ACR/AKS/Workload Identity and AWS VPC/EKS/ECR/GitHub OIDC.

These are repository-described capabilities, not proof that every workflow has passed or every cloud resource has been deployed. First collect local run outputs and CI evidence.

## Phase 0 — Baseline verification (first; no new tools)
1. Record branch, clean/dirty worktree, recent commits and workflow status.
2. Run existing Python tests and coverage; record actual result.
3. Build the Docker image; inspect image user, size and metadata.
4. Render dev and production Kustomize overlays; run schema/policy validation already configured.
5. Inspect current Kind context, nodes, namespaces, Pods, Services, EndpointSlices, HPA/PDB and Argo CD Applications.
6. Review Argo CD diff/sync status. Do not sync, prune, delete, restart or replace resources until intended changes are reviewed.
7. Run existing Terraform fmt/validate and security checks in each root without apply.
8. Record pass/fail/skipped with command, date, commit SHA and evidence.

Exit gate: baseline is reproducible and known failures are documented. No claim of “production ready” from static files alone.

## Phase 1 — CI/CD and delivery engineering
- Reusable workflows, pinned actions, least-privilege permissions, concurrency, environments and protected deployments.
- Jenkins vs GitHub Actions: orchestration trade-offs, shared libraries, ephemeral agents and credential isolation.
- Artifact immutability, promotion by digest, provenance, rollback and deployment strategies.
- DORA metrics: deployment frequency, lead time, change failure rate and time to restore; interpret in context.

## Phase 2 — Kubernetes and GitOps operations
- Workloads, probes, resource sizing, autoscaling, disruption budgets, topology spread, scheduling and network policy.
- Helm chart authoring, values schema, templates, dependency pinning, lint/template/package/upgrade/rollback.
- Argo CD app-of-apps or ApplicationSet only when justified; sync waves, health checks, drift, self-heal, prune safeguards and multi-environment promotion.
- Progressive delivery with Argo Rollouts; define metric analysis and abort thresholds before canary.
- Observability: metrics, logs, traces, RED/USE, cardinality, alert quality and runbooks.

## Phase 3 — Azure platform (primary)
- Terraform remote state with Azure Storage, state locking/lease behavior, encryption, RBAC, environment isolation and drift detection.
- ACR private access, retention, image digest promotion and AKS pull identity.
- AKS architecture: private/public API trade-offs, Azure CNI choice, node pools, upgrade channels, maintenance windows, autoscaler, availability zones and backup/restore.
- Microsoft Entra Workload ID: OIDC issuer, federated credential subject/audience, Kubernetes ServiceAccount, managed identity and narrowly scoped Key Vault RBAC.
- Key Vault CSI/Secrets Store integration, rotation and secret refresh behavior; never put secret values in Terraform state or Git.
- Azure Monitor / Managed Prometheus / Grafana integration and cost controls.
- Validate supported Kubernetes versions in the target region and upgrade before EOL; do not pin a version based on a tutorial.

## Phase 4 — AWS as secondary cloud
- Terraform VPC design: public/private subnets, route tables, NAT cost, endpoints, security groups and flow logs.
- EKS control plane/node groups, managed add-ons, upgrade planning, cluster access entries/RBAC and IRSA vs EKS Pod Identity.
- ECR lifecycle, immutable tags/digests, scanning and cross-account image pull.
- IAM least privilege, KMS encryption, CloudWatch/Prometheus observability, backup and restore.
- Reuse the same application and delivery contract; keep cloud-specific modules behind stable interfaces.

## Phase 5 — Platform as a Product
- Identify developer personas and top friction points; define platform product outcomes.
- Build a golden path for a new service: repository scaffold, CI, secure container, policy checks, GitOps deployment, secrets identity, dashboard, alerts and service ownership metadata.
- Backstage service catalog: ownership, lifecycle, system/component/API relationships, scorecards and documentation links.
- Scaffolder templates and approved actions; avoid a portal that merely links to scripts.
- Self-service with guardrails: quotas, policy, environment approvals, identity, audit, cost allocation and safe defaults.
- Measure time-to-first-deploy, paved-road adoption, developer satisfaction, change failure rate and toil.

## Phase 6 — DevSecOps and software supply chain
- Threat model source → build → artifact → registry → deployment.
- SBOM generation (CycloneDX/SPDX), vulnerability triage, VEX where useful, provenance and artifact signing.
- Keyless signing with OIDC; verify signatures and attestations at deploy/admission time.
- Secret scanning, dependency pinning, action pinning by immutable SHA, least-privilege CI permissions and isolated runners.
- Policy as code with OPA/Conftest or Kyverno; test policy with positive and negative fixtures.
- Admission controls: trusted registries, non-root, resource limits, signed artifacts, restricted capabilities and approved namespaces.
- Document exception workflow, expiry, owner and compensating control.

## Phase 7 — SRE, resilience and operations
- Define user journeys and SLIs; choose SLOs from user needs, not arbitrary 99.99% targets.
- Error budgets and release policy; multi-window burn-rate alerts and actionable paging.
- Incident command, severity, communications, timeline, mitigation, recovery verification and blameless postmortem.
- RTO/RPO, backup consistency, restore drills, regional failure scenarios and dependency mapping.
- Capacity planning, load testing, chaos experiments in isolated environments and toil reduction.
- FinOps: tagging, budgets, rightsizing, idle resource cleanup and unit cost per service/team.

## Phase 8 — Technical leadership and interviews
- Architecture design: requirements, constraints, alternatives, failure domains, security, cost and migration.
- Lead cross-team platform adoption; RFCs, ADRs, rollout plans, stakeholder communication and mentoring.
- Prepare six truthful STAR stories: incident, delivery improvement, security improvement, cost optimization, conflict/trade-off and leadership without authority.
- Distinguish production experience from portfolio lab. State precisely what you personally designed, implemented, operated and measured.

## Daily evidence tracker
For each lesson record four independent states:
- Lesson delivered: yes/no
- Files/config documented: yes/no
- User implementation confirmed: yes/no
- Validation passed: yes/no (attach command output/CI evidence)

A written manifest or generated instruction is not proof of implementation. A successful local render is not proof of a live cluster deployment.

## Current version hygiene
Before any AKS/EKS lab:
- Check provider and CLI versions and release notes.
- Query supported Kubernetes versions for the chosen cloud and region.
- Prefer latest patch of a supported minor; plan upgrades and removed APIs.
- Pin tested provider/action/chart versions and update through PRs.
- Never use preview features in the core path without labelling them.
