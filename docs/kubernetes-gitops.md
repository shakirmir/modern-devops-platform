# Kubernetes and GitOps lab

## What is included

`kubernetes/base` contains portable application manifests. They define a non-root, restricted container, probes, resource requests and limits, a disruption budget, autoscaling, and ingress traffic restricted to the `ingress-nginx` namespace. The HPA requires Metrics Server in the target cluster.

The `dev` overlay changes the image tag to `dev` and configures the HPA to keep one to three replicas. The Deployment itself does not declare a replica count: that field is owned exclusively by the HPA, preventing GitOps reconciliation from fighting autoscaling. The production overlay keeps the base HPA range of two to five replicas and is deliberately not deployable until `REPLACE_WITH_OWNER` is replaced with the owner of a real container registry and an immutable image tag is supplied.

`argocd/modern-devops-dev.yaml` points Argo CD at the committed development overlay. Argo CD must be installed before applying it.

## Local Kind flow

1. Start Docker Desktop.
2. Create the cluster: `kind create cluster --config kind/cluster.yaml`.
3. Build the local image: `docker build -t modern-devops-api:dev .`.
4. Load it into Kind: `kind load docker-image modern-devops-api:dev --name modern-devops`.
5. Render before applying: `kubectl kustomize kubernetes/overlays/dev`.
6. Apply it: `kubectl apply -k kubernetes/overlays/dev`.
7. Verify rollout: `kubectl -n modern-devops rollout status deployment/modern-devops-api`.
8. Port-forward for a quick check: `kubectl -n modern-devops port-forward service/modern-devops-api 8000:80` and open `http://localhost:8000/health`.

For this lab, `argocd/modern-devops-dev.yaml` tracks `feat/reusable-ci-workflow`, which contains the current implementation. After merging the work, change `targetRevision` to the protected environment branch (normally `develop`) and apply the Application again. Argo CD will then reconcile the development overlay. Do not enable automatic sync for production until its environment, registry access, and approval rules are defined.

Prometheus resources are optional and require Prometheus Operator. After it is installed, apply them with `kubectl apply -k kubernetes/observability`.
