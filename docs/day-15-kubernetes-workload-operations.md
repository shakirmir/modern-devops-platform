# Day 15 — Kubernetes Workload Architecture and Operations

This is the correct Day 15 in the agreed Days 15–21 Kubernetes, Helm and Argo CD/GitOps track. The earlier golden-path lesson was out of sequence; do not merge it as Day 15.

## Objectives
- Explain Deployment → ReplicaSet → Pod → Service → EndpointSlice.
- Understand probes, requests/limits, securityContext, HPA and PDB.
- Inspect and validate the existing Kustomize dev overlay.
- Troubleshoot Pending, CrashLoopBackOff, ImagePullBackOff and missing endpoints.
- Distinguish manifest rendering from a successful live deployment.

## Existing repository configuration reviewed
- `kubernetes/base/deployment.yaml`: `modern-devops-api`, container port 8000, `/health` readiness/liveness probes, requests 100m CPU/128Mi memory, limits 500m CPU/256Mi memory, non-root UID/GID 10001, RuntimeDefault seccomp, read-only root filesystem, no privilege escalation and dropped capabilities.
- `kubernetes/base/kustomization.yaml`: namespace `modern-devops`; Namespace, Deployment, Service, HPA, PDB and NetworkPolicy.
- `kubernetes/overlays/dev/kustomization.yaml`: HPA min/max 1–3; image tag `dev`.
- `argocd/modern-devops-dev.yaml` currently tracks `feat/reusable-ci-workflow`. Verify intended branch and live Application before changing it. Do not blindly change `targetRevision`.
- The Argo Rollouts demo already exists; it is not today's task.

## Architecture
Client → Service ClusterIP → EndpointSlice → ready Pod → container port 8000. Deployment manages ReplicaSets; ReplicaSet maintains Pods. Readiness controls traffic eligibility; liveness restarts a stuck container. Requests influence scheduling; limits cap use. HPA changes replicas; PDB constrains voluntary disruptions. GitOps must not fight HPA over replicas.

## PowerShell — inspect first
```powershell
Set-Location D:\modern-devops-platform
git status
kubectl config current-context
kubectl cluster-info
kubectl get nodes -o wide
kubectl get ns
kubectl get pods -A
kubectl get applications -n argocd
```
Expected: current context is the existing Kind cluster; nodes should be Ready. If cluster is absent, stop and report it—do not create a duplicate cluster.

## Render and validate desired state
```powershell
kubectl kustomize .\kubernetes\overlays\dev
kubectl kustomize .\kubernetes\overlays\dev | kubectl apply --dry-run=client -f -
```
Expected: Namespace, Deployment, Service, HPA, PDB and NetworkPolicy in `modern-devops`; image tag `dev`; HPA range 1–3. Client dry-run does not prove cluster admission or runtime health.

## Inspect live workload (only if already deployed)
```powershell
kubectl get all -n modern-devops
kubectl get deployment modern-devops-api -n modern-devops -o yaml
kubectl get rs,pods -n modern-devops -o wide
kubectl get svc,endpointslice -n modern-devops
kubectl get hpa,pdb,networkpolicy -n modern-devops
kubectl describe deployment modern-devops-api -n modern-devops
kubectl rollout status deployment/modern-devops-api -n modern-devops
```
If the workload is absent, confirm the intended existing cluster and local image before building/loading/applying anything.

## Runtime checks (if the service is already running)
```powershell
kubectl port-forward -n modern-devops service/modern-devops-api 8000:80
```
In another terminal:
```powershell
Invoke-RestMethod http://localhost:8000/healthz
Invoke-WebRequest http://localhost:8000/metrics | Select-Object -ExpandProperty StatusCode
```
Record actual results. Do not assume they pass.

## Failure injection and troubleshooting
1. Pending: `kubectl describe pod`; inspect scheduler events, requests vs allocatable, taints/tolerations, affinity, PVC, quota and node readiness.
2. CrashLoopBackOff: `kubectl logs <pod> -n modern-devops --previous`; inspect exit code, command, configuration, dependency reachability and liveness probe.
3. ImagePullBackOff: inspect image/tag, image availability in the correct Kind cluster, pull policy and registry authentication.
4. Service has no endpoints: compare Service selectors to Pod labels; inspect readiness and EndpointSlices.
5. HPA unknown metrics: verify Metrics Server (`kubectl get apiservices | Select-String metrics`) and `kubectl top nodes`.
6. No traffic: inspect NetworkPolicy, Service port/targetPort, endpoints and ingress/controller logs.
7. GitOps reverses manual replica changes: expected with self-heal. Change desired state in Git; if HPA owns replicas, do not set replicas in Deployment overlays.

Do not run disruptive tests against a shared cluster. Use a disposable namespace or get approval before destructive changes.

## Security, reliability and cost
- Retain non-root, seccomp, read-only filesystem, dropped capabilities and no privilege escalation.
- Set requests/limits from measured usage; poor values cause scheduling pressure, throttling or OOM.
- NetworkPolicy enforcement depends on CNI; verify required flows.
- PDB limits voluntary disruption; it does not guarantee availability during involuntary failure.
- HPA requires metrics and can increase cost; it does not solve downstream bottlenecks.
- Reuse Kind; defer AKS/EKS spend until local workload and GitOps behavior are proven.

## Senior interview Q&A
1. Deployment vs ReplicaSet vs Pod? Deployment manages rollout/ReplicaSets; ReplicaSet maintains Pod count; Pods are schedulable workload units.
2. Readiness vs liveness vs startup? Readiness controls traffic; liveness restarts unhealthy processes; startup accommodates slow initialization.
3. Why Service has no endpoints? Selector mismatch, Pods not Ready, wrong namespace or EndpointSlice issue.
4. How debug Pending? Events first, then capacity, requests, taints, affinity, storage, quota and autoscaler.
5. How HPA works? It compares observed metrics to target and adjusts scale; it requires metrics API and resource requests for CPU utilization.
6. What does PDB protect? Voluntary disruptions, not node crashes or every failure mode.
7. How does GitOps interact with HPA? Argo CD reconciles desired state; HPA owns replicas. Avoid conflicting ownership.
8. How design multi-tenant Kubernetes? Select boundaries from threat model; apply RBAC, quotas, NetworkPolicy, admission, workload identity, isolation, audit and cost allocation.

## Revision sheet
Deployment owns rollout; ReplicaSet owns Pod count; Service selects ready endpoints. Readiness gates traffic, liveness restarts, startup handles slow boot. Requests schedule; limits cap. HPA scales; PDB limits voluntary disruption. GitOps and HPA must not fight over replicas. Inspect events before changing manifests.

## Evidence tracker
- Lesson delivered: yes.
- Existing files reviewed: yes.
- New repository files required: none.
- User implementation confirmed: pending.
- Validation passed: pending actual PowerShell output.
