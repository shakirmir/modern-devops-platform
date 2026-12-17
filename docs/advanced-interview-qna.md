# Advanced Platform Engineering Interview Q&A

Use this as a rehearsal guide. Keep answers truthful: describe the repository as a portfolio lab unless the exact capability has been operated in production. Structure answers as (1) concise spoken response, (2) technical depth, (3) scenario/trade-off.

## 1. Platform engineering

### Q1. What is platform engineering, and how is it different from DevOps?
**Spoken answer:** DevOps is a set of practices and shared responsibility for delivering and operating software. Platform engineering applies product thinking to build reusable capabilities that let development teams deliver safely with less cognitive load.  
**Depth:** A platform provides paved paths, APIs/templates, service catalog, identity, CI/CD, deployment, observability and guardrails. It is not just a Kubernetes cluster or a portal.  
**Scenario:** If five teams independently configure pipelines and monitoring, build a standard service template and measure adoption, lead time and failure rate. Allow documented escape hatches for legitimate needs.

### Q2. How would you design a golden path for a new microservice?
**Spoken answer:** I would make the secure, supported path the easiest path, from repository creation to production operations.  
**Depth:** Template repo, build/test, dependency and secret scans, image build, SBOM, signing/provenance, registry push, GitOps promotion, workload identity, policy, dashboard, alerts, owner metadata and runbook.  
**Scenario:** Pilot with one team; collect developer feedback; measure time-to-first-deploy and adoption before broad rollout.

### Q3. How do you prevent a golden path becoming a bottleneck?
Version templates, publish compatibility/deprecation policy, provide extension points, document exceptions with owners/expiry, and measure platform support queues. Treat the platform as a product with users and feedback loops.

### Q4. What belongs in Backstage service catalog?
A component's owner, lifecycle, system/domain, repository, API/dependency relationships, docs/runbook, operational dashboard and deployment links. Catalog metadata should be validated and ownership reviewed; stale catalog entries undermine trust.

## 2. Kubernetes and GitOps

### Q5. Readiness vs liveness vs startup probes?
Readiness controls whether a Pod receives Service traffic. Liveness restarts a container that is stuck. Startup protects slow-starting applications by delaying liveness/readiness evaluation until startup succeeds. Bad liveness probes can cause restart loops during dependency outages.

### Q6. HPA and GitOps both change replicas. How avoid conflict?
Define a single owner for replicas. When HPA controls scale, omit or ignore the replica field in GitOps reconciliation according to the chosen controller's documented behavior. Test drift and autoscaling in a non-production namespace; do not mask unrelated drift.

### Q7. How would you debug a Service with no endpoints?
Check namespace, selector-to-Pod labels, Pod readiness, EndpointSlice, targetPort/containerPort, NetworkPolicy and events. Commands: `kubectl get svc,endpointslice -n <ns>`, `kubectl get pods --show-labels -n <ns>`, `kubectl describe svc <name> -n <ns>`.

### Q8. How do you upgrade a production cluster?
Inventory API deprecations/add-ons, check cloud support calendar, test target minor in pre-production, verify backups, node pool capacity, PDBs and disruption budgets, define maintenance window and rollback/forward-fix plan, upgrade control plane then node pools per provider guidance, and validate workloads/SLIs afterward.

## 3. Azure architecture and identity

### Q9. Explain Microsoft Entra Workload ID on AKS.
AKS exposes an OIDC issuer. A Kubernetes ServiceAccount token is projected for a Pod. A federated identity credential trusts the exact issuer, subject (namespace/service-account) and audience; the workload exchanges the token for an Entra token and accesses Azure resources through a managed identity/service principal with scoped RBAC. No client secret is stored in the Pod.  
**Failure modes:** issuer mismatch, wrong subject, wrong audience, missing ServiceAccount annotation/Pod label, stale token, or insufficient Key Vault data-plane role.

### Q10. How do you secure Terraform state in Azure?
Use a dedicated Storage Account/container with encryption, private/network restrictions where practical, Entra authentication, least-privilege data-plane RBAC, versioning/soft delete and state locking via blob lease. Protect state because it may contain sensitive values. Separate environments/states, audit access and never commit state or plan files.

### Q11. AKS managed identity vs workload identity?
Cluster identities support cluster infrastructure operations and image pulls; workload identity is for a Pod to access Azure resources as its own identity. Use distinct least-privilege identities and avoid broad permissions on node identities.

## 4. AWS architecture and identity

### Q12. IRSA vs EKS Pod Identity?
Both provide workload-scoped temporary credentials. IRSA uses the cluster OIDC provider and AssumeRoleWithWebIdentity. EKS Pod Identity uses the Pod Identity Agent and EKS association; AWS currently recommends Pod Identity for many new use cases, while IRSA remains useful for supported scenarios and cross-account patterns. Choose based on region/cluster support, agent operations, trust model and cross-account needs.

### Q13. How would you design a secure EKS VPC?
Private worker subnets across multiple AZs, deliberate public ingress, controlled egress, route tables, NAT or VPC endpoints based on traffic/cost, restrictive security groups, private API endpoint where appropriate, flow logs, DNS and clear separation of cluster and application ingress.

## 5. DevSecOps and supply chain

### Q14. What does an SBOM prove?
An SBOM inventories components and versions; by itself it does not prove an artifact is safe or authentic. Combine it with vulnerability analysis, provenance, signing and policy verification.

### Q15. Why sign container images?
A signature binds an identity to an immutable artifact digest. Verify signature and provenance at deployment/admission, and constrain trusted identities/issuers/repositories. A tag alone is mutable and insufficient.

### Q16. How does OIDC improve CI security?
It exchanges a short-lived workload identity token for cloud credentials, avoiding long-lived static secrets. Restrict trust by issuer, audience, repository, branch/environment and workflow identity; grant minimum cloud permissions.

### Q17. OPA vs Kyverno?
OPA/Rego is a general policy engine used in CI and admission integrations. Kyverno is Kubernetes-native with YAML-oriented policies and mutation/validation/generation capabilities. Choose based on team skills, policy reuse, audit needs and operational complexity; test policies with allowed and denied fixtures.

## 6. SRE and observability

### Q18. Define SLI, SLO and SLA.
SLI is a measured indicator of service behavior; SLO is an internal target over a time window; SLA is a customer-facing agreement with consequences. Start from user journeys and choose a meaningful good-event/total-event ratio.

### Q19. What is an error budget?
The allowed unreliability implied by an SLO over its window. Burn rate indicates how quickly it is being consumed. If budget is exhausted, teams may slow risky releases and prioritize reliability work, according to an agreed policy.

### Q20. How do you reduce alert fatigue?
Page only on user-impacting symptoms or fast error-budget burn. Use severity, deduplication, inhibition, ownership, runbooks and actionable thresholds. Route lower-priority diagnostic alerts to tickets/dashboards, not paging.

### Q21. What is the difference between monitoring and observability?
Monitoring checks known conditions. Observability uses correlated metrics, logs and traces (plus context) to investigate unknown failure modes. OpenTelemetry standardizes telemetry instrumentation/collection; it does not replace a backend.

### Q22. What should a blameless postmortem contain?
Impact and duration, detection, timeline, contributing conditions, what went well/poorly, recovery, customer impact, corrective actions with owners/dates and follow-up verification. Focus on system conditions, not individual blame.

## 7. Leadership and architecture

### Q23. How do you choose between building and buying an internal developer platform?
Compare developer pain, differentiation, operating cost, integration, security/compliance, extensibility and long-term ownership. Prefer managed capabilities for commodity problems; build only where workflow or control requirements justify it. Validate with a small pilot and measurable outcomes.

### Q24. How do you drive adoption across teams?
Co-design with representative teams, publish an RFC and migration path, provide office hours and migration support, measure adoption and friction, keep compatibility commitments, and use guardrails proportionately. Avoid mandating a portal before the paved path is valuable.

### Q25. How do you communicate a production incident to leadership?
State customer impact, severity, current mitigation, known/unknown facts, next update time, risk and decision needed. Keep technical investigation separate from concise stakeholder updates. Do not speculate.

### Q26. How do you justify a ₹50 LPA senior role?
Demonstrate scope and outcomes, not tool count: reliability improved, delivery risk reduced, developer lead time shortened, security controls automated, cloud cost governed, and teams enabled. Quantify only with evidence and explain your personal contribution.

## 8. Honest portfolio-project framing

**Good phrasing:** “I designed and implemented this capability in my portfolio lab. I validated it with [specific command/CI run] and captured the result. I have not claimed it as production deployment.”

**Avoid:** “I run this at enterprise scale” unless that is genuinely true and you can explain scope, traffic, on-call responsibility, failure history and operational metrics.

## Revision checklist
- Explain platform as a product, not a tool stack.
- Draw identity flow for AKS Workload ID and EKS Pod Identity.
- Debug Service → EndpointSlice → ready Pod.
- Explain SBOM vs signature vs provenance.
- Derive error budget from SLO and explain burn-rate alerting.
- Present one architecture trade-off and one incident STAR story.
