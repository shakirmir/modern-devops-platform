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

## 9. Extended interview question bank

Use these answers as speaking prompts, not scripts to memorize. For every
answer, add one truthful example from your production experience or this lab,
and clearly label portfolio work as a lab when it is not production work.

### Git, source control, and delivery governance

#### 21. What branching model would you use?

Use short-lived feature branches with pull requests into a protected integration
branch, then promote reviewed changes to protected environment branches or tags.
Require reviews, status checks, and clear ownership for production changes.
Choose the model around release frequency and risk; avoid complex branching
without a real release-management need.

#### 22. Trunk-based development versus GitFlow?

Trunk-based development favors small, frequent integration to main with feature
flags and strong automation. GitFlow adds long-lived release branches and is
useful where formal release support is necessary, but it increases merge and
drift risk. For cloud-native continuous delivery, I normally prefer a protected
trunk with short-lived branches.

#### 23. How do you prevent an unsafe production deployment?

Use protected branches/environments, required reviews, passing CI/security
gates, immutable artifacts, a reviewed GitOps change, least-privilege deploy
identity, and a tested rollback path. Approval alone is not enough; the
artifact, configuration, and evidence must be traceable.

#### 24. How do you version an application release?

Use a human-readable release version when useful, but deploy using a commit SHA
and image digest. Record the source revision, image digest, configuration
revision, deployment time, and approver so a running version can be traced back
to its exact source and build.

#### 25. What should be stored in Git?

Store source code, tests, declarative infrastructure, Kubernetes manifests,
pipeline definitions, non-secret configuration, and documentation. Do not store
tokens, private keys, kubeconfigs, real tfvars, Terraform state, generated
build artifacts, or production secrets.

### CI pipelines: GitHub Actions, Jenkins, and Azure DevOps

#### 26. Reusable workflow versus composite GitHub Action?

A reusable workflow is called at the job level and can define multiple jobs,
dependencies, permissions, and outputs. A composite action is called within a
job step and packages a repeated sequence of steps. This project uses both: a
composite Python setup action and a reusable CI workflow.

#### 27. Cache versus artifact?

A cache speeds repeated work, such as package dependency restoration, and can
be discarded safely. An artifact is output retained as evidence or consumed by
later work, such as a JUnit report, coverage result, SBOM, or packaged build.

#### 28. Why use pipeline concurrency controls?

They prevent obsolete runs for the same branch from consuming capacity or
publishing stale results. Cancellation is useful for pull-request validation;
production-release workflows need more careful locking so a valid deployment is
not interrupted midway.

#### 29. Jenkins controller versus agent?

The controller schedules builds, manages jobs, credentials, and pipeline state.
Agents run build steps and provide isolated toolchains and capacity. Keep risky
Docker builds and untrusted code off the controller.

#### 30. How do you scale Jenkins safely?

Use ephemeral agents, labels for workload isolation, a shared library for common
standards, controller backups, role-based access, credential scoping, build
retention, and capacity monitoring. Do not run all jobs on the controller.

#### 31. Why use a Jenkins shared library?

It centralizes approved pipeline behavior such as dependency installation,
testing, security checks, metadata, and notifications. Version it, test it, and
avoid turning it into an unreviewed hidden framework.

#### 32. How do you handle secrets in Jenkins?

Use the credentials store, reference credentials by ID, scope access to the
smallest job/folder, mask output, avoid echoing variables, and prefer temporary
cloud identity over stored static credentials. Rotate any accidentally exposed
secret.

#### 33. What are Azure DevOps service connections?

They are managed authentication configurations that let Azure Pipelines access
external systems such as Azure subscriptions or container registries. Use
workload identity federation where possible, scope permissions narrowly, and
restrict which pipelines can use the connection.

#### 34. How do Azure DevOps environments help production governance?

Environments can record deployment history and apply checks/approvals before a
stage proceeds. They should complement—not replace—protected GitOps changes,
least privilege, automated validation, and a rollback plan.

#### 35. Why should CI not run privileged pull-request code?

Pull-request code may be untrusted and could exfiltrate secrets, modify build
agents, or misuse cloud credentials. Use isolated non-privileged runners and do
not expose deployment credentials to untrusted fork builds.

### Docker, registries, and supply chain

#### 36. How do you reduce a Docker image size and risk?

Use a small trusted base, multi-stage builds, a `.dockerignore`, only runtime
dependencies, a non-root user, no secrets in layers, pinned dependencies, and
regular vulnerability scanning. Size reduction is useful only when it does not
remove required runtime content.

#### 37. Why is `latest` unsafe for deployment?

It is mutable and gives no reliable record of what is running. A tag can point
to different content over time. Use a digest for the deployment reference and
retain tags only as convenient labels.

#### 38. How do you promote an image across DEV, QA, and PROD?

Build and scan once, record the digest, then update each environment's reviewed
GitOps configuration to reference the same digest. Do not rebuild separately for
each environment, because the resulting images may differ.

#### 39. GHCR versus ACR versus ECR?

GHCR integrates naturally with GitHub packages and repository permissions. ACR
integrates with Azure Entra ID, AKS, and Azure networking. ECR integrates with
AWS IAM and EKS. Select the registry close to the runtime cloud and identity
model; use GHCR first for this portfolio's GitHub path.

#### 40. What is an SBOM and why use it?

A software bill of materials lists software components in an artifact. It helps
with vulnerability response, license visibility, supply-chain inventory, and
proving which dependency versions reached production.

#### 41. What is image signing?

It cryptographically associates an approved producer with an image digest.
Admission policy can then reject unsigned or untrusted images. Signing adds
value only when key/identity management and verification are enforced.

### Kubernetes operations and design

#### 42. What happens when a node fails?

The control plane marks the node unhealthy after configured grace periods.
Controllers try to restore desired replica count on healthy nodes, subject to
capacity, scheduling rules, disruption budgets, volume constraints, and the
application's ability to recover. Stateless workloads recover more easily than
stateful ones.

#### 43. What is the difference between ConfigMap and Secret?

A ConfigMap holds non-sensitive configuration. A Secret is intended for
sensitive values but is not automatically safe: protect it with RBAC,
encryption-at-rest, auditing, and preferably an external secret-management
integration. Do not commit either containing production credentials.

#### 44. When would you use StatefulSet instead of Deployment?

Use a Deployment for interchangeable stateless replicas. Use a StatefulSet when
replicas need stable identities, ordered creation/termination, or persistent
volume association, such as some databases and clustered systems.

#### 45. What is a DaemonSet?

A DaemonSet ensures one Pod runs on every eligible node, commonly for log
collection, security agents, node-level monitoring, or networking components.

#### 46. What is a Job and CronJob?

A Job runs work to completion, such as a migration or batch task. A CronJob
creates Jobs on a schedule. Control retries, concurrency, deadlines, history,
and idempotency so repeated execution is safe.

#### 47. How do you troubleshoot a Service with no traffic?

Check the Service selector, Pod labels, ports and targetPort, EndpointSlices,
Pod readiness, NetworkPolicy, DNS, and client request path. A Service exists
even when it has zero ready endpoints.

#### 48. What is a NetworkPolicy?

It is a Kubernetes resource that restricts allowed traffic to/from selected
Pods when the network plugin enforces it. Start with required flows—such as
ingress controller and monitoring to the API—then validate that DNS and required
dependencies remain reachable.

#### 49. How do you secure a Pod?

Run non-root, drop Linux capabilities, prevent privilege escalation, use a
runtime-default seccomp profile, use read-only filesystem where feasible, set
resource limits, avoid host access, and apply least-privilege service-account
RBAC. Validate with policy checks and runtime monitoring.

#### 50. What is a PodDisruptionBudget?

It limits voluntary disruption during maintenance by requiring a minimum number
or percentage of available Pods. It does not protect against every failure, and
an overly strict budget can block necessary maintenance.

#### 51. How does a HorizontalPodAutoscaler work?

It observes supported metrics and adjusts replicas within configured minimum and
maximum boundaries. It needs a metrics source and sensible requests; scaling is
not instant, so applications still need capacity planning and back-pressure.

#### 52. What is the difference between Ingress and Gateway API?

Ingress is a widely adopted HTTP(S) routing API with controller-specific
features. Gateway API is a newer, more expressive role-oriented model for
infrastructure and application teams. Use the API supported by the platform and
avoid assuming portability across controllers without testing.

#### 53. How would you manage database migrations during deployment?

Use backward/forward-compatible expand-and-contract changes. Run migrations as
controlled, observable Jobs or a deliberate release step, keep old and new
application versions compatible during rollout, back up critical data, and test
rollback implications before production.

### GitOps, Helm, and progressive delivery

#### 54. Kustomize versus Helm?

Kustomize composes and patches plain Kubernetes YAML without a template
language, which works well for environment overlays. Helm packages reusable
charts with values and templates, useful for distributed applications and
third-party components. Both can be reconciled by Argo CD; choose based on
complexity and team conventions.

#### 55. What is Argo CD sync status versus health status?

Sync says whether live resources match the declared Git revision. Health says
whether Argo CD considers resources operational. An application can be Synced
but Degraded, or OutOfSync while its currently running version remains healthy.

#### 56. What is pruning in Argo CD?

Pruning removes live resources that are no longer declared in Git. It prevents
orphaned resources but can delete important objects if ownership and manifests
are wrong. Enable it only after reviewing scope and deletion consequences.

#### 57. How do you prevent two systems from managing the same resource?

Define a clear owner. In this design, CI publishes artifacts and proposes Git
changes; Argo CD reconciles the cluster; HPA owns replica count. Avoid direct
`kubectl` patching or another controller continuously changing the same fields.

#### 58. What is a canary analysis?

It evaluates release metrics during progressive delivery, such as error rate,
latency, saturation, synthetic checks, and business outcomes. A good analysis
has a baseline, interval, threshold, failure limit, and a reliable action when
it fails.

#### 59. When is canary deployment unsafe?

When old and new versions cannot safely coexist: breaking database changes,
incompatible messages, shared locks, non-compatible sessions, or external API
contract breaks. Solve compatibility first or use a different release strategy.

#### 60. How would you roll back a GitOps deployment?

Revert or create a new reviewed commit that restores the last known-good
configuration and image digest. Let Argo CD reconcile it, then confirm workload
health and investigate the original failure rather than repeatedly toggling
live-cluster state.

### Terraform and cloud architecture

#### 61. What is the difference between `count` and `for_each`?

`count` creates indexed instances and is suitable for a simple ordered number.
`for_each` creates instances keyed by stable names and is better for named
resources such as repositories or environments. Stable keys reduce accidental
replacement when the collection changes.

#### 62. What are Terraform moved and import blocks?

A moved block tells Terraform a managed resource changed address, preventing a
destroy/create during refactoring. An import block declares adoption of an
existing remote resource into state. Both require a reviewed plan because state
mapping is operationally important.

#### 63. How do you structure Terraform for multiple environments?

Use reusable modules plus separate environment root modules and state
boundaries. Pass environment-specific values through approved inputs; do not
use one shared state for unrelated clouds or production environments.

#### 64. Why use a remote backend?

It provides shared state, controlled access, versioning/recovery, and locking.
Local state is appropriate only for disposable individual experiments.

#### 65. How do you handle Terraform secrets?

Keep real values outside source control, use secret-management or CI secure
variables, mark sensitive outputs, limit who can read state, and remember that
sensitive marking hides CLI display but does not remove a value from state.

#### 66. What Azure components would you design for a production AKS platform?

At minimum: subscription and management groups, RBAC, virtual network/subnets,
private or controlled API access, AKS, ACR, Key Vault, managed identities,
monitoring, policy, DNS, ingress, backup/DR, and cost governance. The exact
design depends on compliance, connectivity, tenancy, and availability needs.

#### 67. What AWS components would you design for an EKS platform?

At minimum: accounts/organizations, IAM roles, VPC/subnets, EKS control plane
and node compute, ECR, load balancing/ingress, secrets, logging/metrics, DNS,
backup/DR, network controls, and cost allocation. Use IAM roles for workloads
instead of distributing static AWS keys.

#### 68. What is OIDC federation for CI?

The CI platform obtains a short-lived signed token. The cloud verifies the token
against a trust policy and issues temporary permissions. This removes the need
to store long-lived cloud access keys in CI.

#### 69. How do you design least privilege?

Start with the task's exact actions, scope them to the intended repository,
environment, subscription/account, resource group/project, and time window.
Separate read, deploy, and admin roles; log use; review grants; and remove
unused permissions.

### SRE, observability, performance, and incident response

#### 70. What are the four golden signals?

Latency, traffic, errors, and saturation. They provide a useful first view of
user impact and system pressure, but must be complemented by service-specific
business and dependency metrics.

#### 71. How would you define an SLO for this API?

For example: 99.9% of valid HTTP requests return a non-5xx response within an
agreed latency threshold over 30 days. Define exclusions, data source, error
budget, alert policy, and what release behavior changes when the budget is low.

#### 72. Alert versus dashboard?

A dashboard helps humans explore and understand system state. An alert should
identify an actionable condition requiring timely response. Avoid alerts for
every metric movement; they create fatigue and reduce trust.

#### 73. How do you respond to a high error-rate alert?

Confirm user impact and scope, check recent changes, dashboards, rollout state,
logs, traces and dependencies, mitigate by rollback/traffic reduction/capacity
if required, communicate status, then write a blameless root-cause analysis and
prevention actions.

#### 74. What should an incident postmortem include?

Timeline, impact, detection, technical root cause, contributing conditions,
mitigation, recovery, what went well, what did not, and owned prevention items
with due dates. Focus on system improvement rather than individual blame.

#### 75. How do you distinguish a symptom from root cause?

A symptom is visible behavior, such as 5xx errors or high CPU. Root cause is
the underlying condition that produced it, such as an inefficient deployment,
bad query, dependency outage, or capacity configuration. Fixing a symptom may
restore service but does not necessarily prevent recurrence.

#### 76. How would you troubleshoot a slow API?

Measure latency by endpoint and percentile, correlate with traffic, errors,
saturation, recent deployment, dependency timing, database behavior, resource
limits, network behavior and traces. Avoid assuming CPU is the cause just
because it is visible.

### Architecture, leadership, and behavioural questions

#### 77. Describe a difficult production incident.

Use STAR: state the user/business impact, your role, how you established a safe
timeline and diagnosis, the mitigation and communication, the root cause, and
the prevention you drove. Be precise about your contribution and avoid claiming
sole credit for team work.

#### 78. How do you decide whether to introduce a new DevOps tool?

Start with the problem, users, operational cost, security/compliance needs,
integration and migration impact, ownership model, failure modes, and success
metric. Pilot narrowly, document the trade-off, and avoid tool adoption merely
because it is fashionable.

#### 79. How do you balance speed and control?

Automate low-risk, repeatable changes with strong tests and policy gates; apply
additional review and approval to high-blast-radius changes. Good controls are
fast feedback and auditable defaults, not manual bureaucracy for every change.

#### 80. How do you mentor a junior engineer?

Give a safe, scoped problem; explain the system context and expected evidence;
review the reasoning as well as the code; let them troubleshoot with support;
and document reusable learning. Measure success by growing independent judgment.

#### 81. How do you handle disagreement with developers or security teams?

Align on the shared outcome: safe, reliable delivery. Bring evidence, explain
risk and constraints, propose options with trade-offs, make the decision owner
clear, and document the outcome. Do not frame reliability and security as
opponents of delivery speed.

#### 82. What would you do in your first 90 days?

Understand service ownership, architecture, on-call/incident patterns, current
delivery metrics, security posture, cloud spend and developer pain points. Then
deliver a few measurable improvements, such as safer deployment evidence,
reduced pipeline duration, better alerts, or an agreed IaC baseline, before
attempting a broad platform rewrite.

#### 83. How do you communicate risk to non-technical stakeholders?

Describe impact, likelihood, affected users/services, available options, cost
and time of mitigation, and the decision needed. Avoid tool jargon. For example:
“A single-region dependency can interrupt customer checkout; we can accept the
risk, add recovery automation, or fund multi-region resilience.”

## 10. Practice plan for interviews

### Daily

1. Select five questions from different sections.
2. Answer aloud in two minutes each without reading.
3. Name the relevant repository file or a real experience example.
4. Identify one gap and complete its roadmap validation step.
5. Write the corrected answer or learning in the evidence log.

### Weekly mock interview

1. Explain the architecture in five minutes on a blank page.
2. Debug one injected failure in the local lab.
3. Complete one Terraform plan review or Kubernetes manifest review.
4. Answer one incident, one design, and one leadership question using STAR.
5. Review only claims you can prove in your resume and portfolio.
