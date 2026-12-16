# Kubernetes and GitOps Lab

## What Is Included

- [kubernetes/base/](file:///d:/modern-devops-platform/kubernetes/base/kustomization.yaml): Portable Kustomize base with `Namespace`, least-privilege `ServiceAccount` (`automountServiceAccountToken: false`), hardened `Deployment` (`/healthz`, `/readyz`, `startupProbe`, `preStop` drain sleep, `topologySpreadConstraints`, non-root UID `10001`, read-only rootfs with `/tmp` `emptyDir`), `Service`, `Ingress`, `HPA`, `PDB`, and bidirectional `NetworkPolicy` (Ingress from `ingress-nginx`/`monitoring`; Egress to CoreDNS port 53).
- [kubernetes/overlays/dev/](file:///d:/modern-devops-platform/kubernetes/overlays/dev/kustomization.yaml): Kind lab overlay (HPA 1–3 replicas, `ENVIRONMENT=dev`, `ssl-redirect: "false"`).
- [kubernetes/overlays/production/](file:///d:/modern-devops-platform/kubernetes/overlays/production/kustomization.yaml): Production overlay (HPA 3–10 replicas, PDB `minAvailable: 2`, `cert-manager` TLS annotation, GHCR image reference ready for immutable `@sha256:...` digest promotion).
- [kubernetes/security/external-secret.yaml](file:///d:/modern-devops-platform/kubernetes/security/external-secret.yaml): Reference External Secrets Operator manifest (kept separate so clusters without ESO CRDs can still apply `dev`/`production` overlays).
- [kubernetes/rollouts/modern-devops-rollout.yaml](file:///d:/modern-devops-platform/kubernetes/rollouts/modern-devops-rollout.yaml): Argo Rollouts canary strategy coupled with a Prometheus `AnalysisTemplate` that automatically aborts on 5xx spikes or p95 latency > 500ms.
- [argocd/](file:///d:/modern-devops-platform/argocd/modern-devops-dev.yaml): `modern-devops-dev` and `modern-devops-observability` (auto-sync + self-heal tracking `main`), and `modern-devops-prod` (manual sync for explicit release approval).

## Local Kind Flow

```powershell
kind create cluster --config kind/cluster.yaml
docker build -t modern-devops-api:dev .
kind load docker-image modern-devops-api:dev --name modern-devops
kubectl kustomize kubernetes/overlays/dev
kubectl apply -k kubernetes/overlays/dev
kubectl -n modern-devops rollout status deployment/modern-devops-api
kubectl -n modern-devops port-forward service/modern-devops-api 8000:80
```
