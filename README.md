# Modern DevOps Platform

A portfolio lab that demonstrates a production-minded delivery path for a small FastAPI service.

## What is implemented

- Multi-stage Docker build running as a non-root user.
- FastAPI health and service-information endpoints with unit tests.
- GitHub Actions caller workflow, reusable CI workflow, JUnit artifact upload, pip caching, least-privilege permissions, and commit-SHA image tags.
- Jenkins declarative pipeline with parallel quality gates, Docker agents, a shared-library layout, credential-bound optional registry publishing, and image inspection.
- Kubernetes base manifests and Kustomize environment overlays with probes, resource governance, autoscaling, disruption protection, network policy, and non-root runtime hardening.
- Kind and Argo CD manifests for a local GitOps delivery lab.
- Prometheus-compatible API metrics with Prometheus Operator discovery and an availability alert rule.
- Required dependency-vulnerability gates in GitHub Actions and Jenkins before Docker image creation.

## Local verification

```powershell
D:\modern-devops-platform\.venv\Scripts\python.exe -m pytest -v
```

Follow the [day-by-day local implementation roadmap](docs/implementation-roadmap.md) and record each successful result in the [implementation evidence log](docs/evidence-log.md). The roadmap separates local lab work from optional cloud steps, so no cloud resource is required before the CI, Docker, Kubernetes, and GitOps path works.

For architecture concepts, senior interview questions, and concise model answers, use the [study and interview guide](docs/study-guide-interview.md) alongside the implementation roadmap.

## Jenkins lab

Start a local controller after Docker Desktop is running:

```powershell
docker compose -f docker-compose.jenkins.yml up --build
```

Then open `http://localhost:8080`, complete the Jenkins setup wizard, and configure a Linux agent with Docker access and the labels `linux` and `docker`. Configure `jenkins/shared-library` as the global library named `modern-devops-shared-library`.

See [Jenkins pipeline guide](docs/jenkins.md) for the required job, credential, and agent setup. No cloud credentials or registry secrets are stored in this repository.

## Kubernetes and GitOps lab

The local cluster and GitOps flow is documented in [Kubernetes and GitOps guide](docs/kubernetes-gitops.md). The development overlay uses a local Kind image; the production overlay intentionally requires a real registry owner and immutable image tag before it can be deployed.

## Observability

The API exposes metrics at `/metrics`. See [observability guide](docs/observability.md) for Prometheus Operator integration and the availability-alert design.

## DevSecOps

See [DevSecOps controls](docs/devsecops.md) for the dependency-audit gate and the deliberately deferred controls that need a real registry or deployment environment.
