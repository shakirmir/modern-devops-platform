# Modern DevOps Platform: Study and Interview Guide

Use this guide with `docs/implementation-roadmap.md`. The roadmap tells you
what to build; this guide helps you explain why it exists, troubleshoot it, and
answer interview questions from actual project files.

## 1. The platform in one explanation

```text
Developer commit
  -> application repository and pull-request review
  -> CI: GitHub Actions, Jenkins, or Azure Pipelines
  -> test, scan, build, and publish an immutable container image
  -> container registry: GHCR, ACR, or ECR
  -> reviewed GitOps change updates the deployed image digest
  -> Argo CD reconciles Git desired state to Kubernetes
  -> Deployment / ReplicaSet / Pods run the service
  -> Service / Ingress routes traffic
  -> Prometheus collects metrics and Grafana presents dashboards and alerts
```

The three CI tools are alternative ways to implement CI. A production service
normally has one required merge/release pipeline, not three tools all deploying
the same release. This portfolio demonstrates the same delivery design through
multiple tools so their trade-offs can be explained in interviews.

## 2. Responsibility boundaries

| Layer | Responsibility | Project evidence |
|---|---|---|
| Git | Version control, pull requests, reviews and audit trail | Application repository and future GitOps repository |
| CI | Test, scan, package, build and publish artifacts | `.github/`, `Jenkinsfile`, future `azure-pipelines.yml` |
| Registry | Store immutable container images | GHCR first; ACR/ECR as cloud extensions |
| GitOps | Store reviewed desired environment state | `kubernetes/`, `argocd/`; later separate GitOps repository |
| Argo CD | Compare Git state to live cluster and reconcile drift | `argocd/modern-devops-dev.yaml` |
| Kubernetes | Schedule and run workloads | `kubernetes/base/`, `kubernetes/overlays/` |
| Observability | Collect metrics, visualize service health and alert | `kubernetes/observability/`, `docs/observability.md` |

## 3. Core concepts

### CI, CD, and GitOps

- **Continuous integration (CI):** frequent code integration with automated
  validation. The output is a tested, traceable artifact.
- **Continuous delivery/deployment (CD):** the controlled movement of a
  validated artifact into an environment.
- **GitOps:** Git stores declarative desired state and a controller reconciles
  the live environment to it. Argo CD is the controller; it is not a build tool.
- **Build once, promote many:** build an image once, identify it by digest, and
  promote the same content through environments. Rebuilding for each environment
  risks deploying different artifacts.

### Containers

- **Image:** immutable package containing runtime filesystem and configuration.
- **Container:** a running instance of an image.
- **Multi-stage build:** uses one stage for dependencies/build output and a
  smaller stage for runtime, reducing size and attack surface.
- **Non-root runtime:** limits the effect of a compromised process. This project
  runs the application as UID `10001`.
- **Tag versus digest:** a tag is a mutable reference; a digest identifies exact
  image content. Production deployment should use digests.

### Kubernetes

- **Deployment:** declares desired application replicas and update strategy.
- **ReplicaSet:** maintains the requested number of Pods for a Deployment.
- **Pod:** smallest deployable unit; contains one or more containers.
- **Service:** stable network endpoint selecting matching Pods.
- **Ingress:** HTTP(S) routing rules implemented by an ingress controller.
- **Readiness probe:** decides whether a Pod may receive Service traffic.
- **Liveness probe:** decides whether Kubernetes should restart a container.
- **Requests and limits:** requests influence scheduling; limits restrict resource
  consumption.
- **HPA:** changes replica count using metrics. The Deployment must not fight the
  HPA by constantly setting a conflicting replica count through GitOps.

### Infrastructure as Code

- **Provider:** plugin through which Terraform communicates with a platform.
- **Resource:** object Terraform creates or manages.
- **Data source:** reads an existing object without managing its lifecycle.
- **Module:** reusable Terraform unit with inputs and outputs.
- **State:** Terraform's record of managed resources and their mapping to real
  infrastructure. Treat it as sensitive operational data.
- **Remote state and locking:** centralize state, enable recovery/versioning, and
  prevent concurrent changes from corrupting it.

### Security and identity

- Never commit secrets, tokens, access keys, kubeconfigs, or real tfvars files.
- Prefer short-lived OIDC/workload identity over static cloud credentials.
- Scan dependencies, source files, infrastructure definitions and final images.
- A security gate needs policy: severity threshold, exception owner,
  justification, compensating control, and expiry date.
- Cloud IAM and Kubernetes RBAC are separate authorization layers.

### Observability and reliability

- **Metrics:** numeric measurements such as request count, error rate, latency,
  CPU and memory.
- **Logs:** timestamped event records used for diagnosis.
- **Traces:** show a request across multiple services.
- **SLI:** measured indicator, such as successful request percentage.
- **SLO:** target for an SLI, such as 99.9% success over 30 days.
- **Error budget:** permitted unreliability before release velocity should slow.

## 4. How to explain the project in two minutes

“Modern DevOps Platform is a portfolio lab for a small FastAPI service. A code
change is tested and dependency-audited through GitHub Actions or Jenkins, then
packaged as a non-root Docker image. The target design publishes the image to a
registry under an immutable digest. A reviewed GitOps change then updates the
Kubernetes desired state. Argo CD detects that Git change and reconciles it to a
Kind cluster. Kubernetes manages the Deployment, Pods, Service, autoscaling,
disruption protection and network policy. Prometheus discovers the metrics
endpoint and Grafana can visualize service health. The same architecture can be
implemented with Jenkins, GitHub Actions, or Azure Pipelines, while Argo CD
remains responsible for deployment reconciliation.”

Finish by naming one real trade-off: “For a local lab, the image is loaded
directly into Kind. In production, I would use GHCR, ACR, or ECR, OIDC,
immutable digests, protected GitOps changes, and environment approvals.”

## 5. Day-by-day revision prompts

| Day | Topic | Be able to explain |
|---|---|---|
| 1 | FastAPI, tests, Docker | Why tests gate image creation; image versus container; non-root runtime |
| 2 | Reusable GitHub Actions | Caller workflow, reusable workflow, composite action, artifact versus cache |
| 3 | Jenkins | Controller versus agent, credentials, shared libraries, parallel gates |
| 4 | Quality gates | Unit/integration tests, coverage baseline, quality gate policy |
| 5 | Container security | Layers, build context, multi-stage builds, image scanning, digests |
| 6 | Kubernetes | Deployment, ReplicaSet, Pod, Service, probes, requests and limits |
| 7 | Networking | Service, EndpointSlice, Ingress, TLS and common 503 causes |
| 8 | GitOps | Desired versus live state, sync, self-heal, pruning, drift |
| 9 | Registries | GHCR/ACR/ECR identity models, tags, digests, promotion |
| 10 | Terraform basics | Provider/resource/data source, plan, lock file, variable safety |
| 11 | Remote state | Encryption, versioning, locking, state boundaries and recovery |
| 12 | Terraform design | Modules, environments, `for_each`, moved blocks and imports |
| 13 | DevSecOps | SCA, IaC scan, image scan, OPA policy, OIDC and exceptions |
| 14 | Progressive delivery | Rolling, blue-green, canary, promotion, abort and analysis |

## 6. Senior interview questions and model answers

### 1. What is the difference between CI, CD, and GitOps?

CI validates source changes and produces a trustworthy artifact. CD moves that
artifact toward an environment. GitOps is one CD operating model where Git is
the approved desired state and a controller such as Argo CD reconciles the live
cluster. CI should not directly patch Kubernetes if Argo CD owns reconciliation.

### 2. Why separate the application and GitOps repositories?

It separates who can change code from who can approve an environment release,
makes deployed versions auditable, and lets Argo CD have narrowly scoped access.
It is not mandatory for a learning lab, but it is a strong enterprise pattern.

### 3. Why use an image digest rather than a tag?

Tags can be moved to different content. A digest is content-addressable, so it
proves exactly what was scanned, approved, and deployed.

### 4. How would you secure registry access from CI?

Use workload identity/OIDC wherever supported, scope the trust policy to the
repository and environment, grant only the registry permissions needed, and
avoid long-lived access keys. Mask secrets and rotate any exposed credential.

### 5. What happens after a Deployment update?

The Deployment controller creates or updates a ReplicaSet. The ReplicaSet
creates Pods. Readiness checks determine when new Pods can receive Service
traffic. The update strategy and availability settings control how old and new
Pods coexist.

### 6. Readiness probe versus liveness probe?

Readiness removes an unready Pod from Service endpoints without necessarily
restarting it. Liveness detects a process that should be restarted. Using a
strict liveness probe for a temporarily slow dependency can create restart
loops, so the checks need different intent.

### 7. How do you investigate ImagePullBackOff?

Describe the Pod and inspect events. Check the complete image reference and
tag/digest, registry reachability, image-pull identity, repository permission,
and whether the image exists for the target platform.

### 8. How do you investigate CrashLoopBackOff?

Inspect current and previous container logs, the command/arguments, environment
configuration, mounted files, resource limits, and probe failures. Then check
events for restart timing and exit code.

### 9. What does Argo CD self-heal do?

With automated sync and self-heal enabled, Argo CD detects a live resource that
differs from Git and reapplies the declared Git state. This is why manual
production changes are usually reverted; make the change through Git instead.

### 10. What is Terraform state and why is it sensitive?

State maps Terraform resource addresses to real infrastructure and can contain
resource attributes or secrets. Store it in an encrypted, versioned remote
backend with least-privilege access and locking; do not commit it to Git.

### 11. How do you avoid a dangerous Terraform change?

Run `fmt`, `validate`, and a saved plan; inspect every create, update, and
destroy; use separate state per environment; require review for production; and
use moved/import blocks when refactoring or adopting existing resources.

### 12. Checkov versus Trivy?

Checkov is commonly used for infrastructure/configuration policy checks. Trivy
can scan filesystems, dependencies, container images, secrets and supported
misconfigurations. They complement each other because they examine different
parts of the delivery chain.

### 13. What makes a useful security gate?

A useful gate has a clear policy, appropriate severity threshold, ownership,
fast feedback, a controlled exception path, and an expiry. Failing every
informational issue creates noise and encourages bypassing the control.

### 14. How does the HPA interact with GitOps?

The HPA adjusts replica count from metrics. The desired manifest should not
continually reassert a conflicting replica count, or GitOps and the HPA will
fight each other. This project leaves replica ownership to the HPA.

### 15. Rolling update, blue-green, and canary: when do you choose each?

Use rolling updates for routine compatible changes. Use blue-green when a
preview environment and fast all-at-once switch are appropriate and capacity is
available. Use canary to limit blast radius through gradual exposure when old
and new versions can safely run together.

### 16. Argo CD versus Argo Rollouts?

Argo CD reconciles Git-defined Kubernetes resources. Argo Rollouts is a
workload controller that manages progressive release steps and ReplicaSets.
Argo CD deploys the Rollout definition; Rollouts executes the release strategy.

### 17. Does `setWeight: 20` always send exactly 20% of requests to canary?

No. Without a supported traffic-routing integration, it is an approximation
based on replica counts. Exact request-level weighting needs compatible ingress
or service-mesh traffic routing.

### 18. How do you roll back a bad release?

First stop further promotion. For a canary, abort based on predefined health
thresholds. Restore the last known-good image digest through a reviewed GitOps
change, let Argo CD reconcile it, then verify health, error rate, latency,
events, logs and any data-migration compatibility.

### 19. What would you monitor first for this API?

Availability, request volume, error rate, latency, saturation, Pod restarts,
CPU/memory, image-pull failures, rollout health, and Argo CD sync/health. Add
alerts only for actionable conditions with a documented response.

### 20. How would you make this platform production ready?

Use a real registry and digest promotion, protected branches/environments,
OIDC, secret management, remote Terraform state, production namespaces and
RBAC, backup/DR, SLOs, dashboards, alert runbooks, image signing/SBOM, network
controls, capacity testing, and tested rollback procedures.

## 7. Daily 2.5-hour preparation method

1. **30 minutes:** Read the related roadmap section and explain the design
   without notes.
2. **75 minutes:** Implement or validate one concrete step.
3. **30 minutes:** Answer five questions from this guide aloud using actual
   repository files as examples.
4. **15 minutes:** Add the outcome, failure, fix, and next action to
   `docs/evidence-log.md`.

Every week, draw the end-to-end architecture from memory and perform one safe
failure scenario: a failed test, wrong image reference, failed readiness probe,
GitOps drift, or Terraform plan review.

## 8. Portfolio credibility checklist

- [ ] Every claimed feature has a repository file and validation evidence.
- [ ] The README describes what is implemented versus planned.
- [ ] No credentials, state files, kubeconfigs, or sensitive screenshots exist
  in Git history.
- [ ] At least one CI run, Jenkins run, Kubernetes rollout, Argo CD sync, and
  observability result are retained as safe evidence.
- [ ] You can explain one failure, root cause, fix, and prevention for every
  major platform layer.
- [ ] Resume claims distinguish production experience from this portfolio lab.
