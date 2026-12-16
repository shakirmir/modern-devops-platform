# 50 LPA DevOps / SRE / Platform Interview Prep: Internals, Debugging & Coding

Use this alongside [study-guide-interview.md](file:///d:/modern-devops-platform/docs/study-guide-interview.md) and [architecture-design-50lpa.md](file:///d:/modern-devops-platform/docs/architecture-design-50lpa.md). At 40–60 LPA, interviewers probe **how things break under the hood** and test **live coding/debugging**.

---

## 1. Deep Kubernetes & Linux Internals Q&A

### Q1. Why do senior SREs sometimes remove CPU `limits` while keeping CPU `requests` and Memory `requests == limits`?
- **Memory is non-compressible**: If a container exceeds its memory limit, the Linux kernel OOM killer terminates the process (`Exit Code 137 / OOMKilled`). Setting `requests == limits` gives `Guaranteed` QoS (for memory) and prevents node overcommit surprises.
- **CPU is compressible**: CPU limits are enforced by Linux **CFS (Completely Fair Scheduler)** quotas (e.g., `500m` = 50ms of CPU time per 100ms period). A multi-threaded app (like Go/JVM/Uvicorn workers) can burn its 50ms quota in 12ms across 4 cores and get **throttled for the remaining 88ms**, causing severe p99 tail-latency spikes even when the node has plenty of idle CPU!
- **Trade-off**: Removing CPU limits improves p99 latency on non-noisy clusters, while keeping CPU `requests` protects scheduling; only enforce CPU limits when noisy-neighbor isolation or strict FinOps chargeback requires hard capping.

### Q2. Walk through what happens during a zero-downtime Pod termination (`kubectl rollout restart`) and why 502s still happen without `preStop`.
1. Kubernetes sends `SIGTERM` to the Pod **and concurrently** tells the EndpointSlice controller, `kube-proxy`, and Ingress controller to remove the Pod IP.
2. Endpoint propagation (`kube-proxy` iptables/IPVS update or AWS ALB target deregistration) is **asynchronous** and takes 1–3 seconds.
3. If the container immediately stops listening on `SIGTERM`, in-flight or newly routed packets hit a closed socket -> **502 Bad Gateway**.
4. **How our repo prevents this** ([deployment.yaml](file:///d:/modern-devops-platform/kubernetes/base/deployment.yaml) + [app/main.py](file:///d:/modern-devops-platform/app/main.py)):
   - `lifecycle.preStop` sleeps `5s` while Kubernetes removes the Pod from EndpointSlices.
   - `terminationGracePeriodSeconds: 30` gives Uvicorn time to finish in-flight requests before `SIGKILL`.
   - `/readyz` checks `runtime_state.draining` so readiness turns `503` immediately during shutdown drain.

### Q3. Why does DNS resolution inside Kubernetes Pods sometimes take 5+ seconds (`ndots:5` & `conntrack`)?
- By default, Kubernetes injects `options ndots:5` into `/etc/resolv.conf`. Any external domain with fewer than 5 dots (e.g., `api.github.com` has 2 dots) triggers **search path expansion** across `<ns>.svc.cluster.local`, `svc.cluster.local`, `cluster.local`, and cloud DNS before trying the FQDN — generating **4–8x extra UDP DNS queries** (A + AAAA)!
- Under high concurrency, Linux `nf_conntrack` table fills up or UDP source-port races occur in kernel conntrack, causing dropped DNS packets and 5-second `glibc` retry timeouts.
- **Fixes**: Use trailing dot or `dnsConfig: options: [{name: ndots, value: "2"}]`, deploy **NodeLocal DNSCache** (TCP to CoreDNS, bypassing conntrack UDP races), and monitor `conntrack_entries` vs `conntrack_max`.

### Q4. `kube-proxy` iptables vs IPVS vs eBPF (Cilium): what changes at 5,000+ Services?
- **iptables**: Rules are evaluated sequentially (`O(N)` chain traversal), and every Service/Endpoint change requires rewriting the entire iptables ruleset (`iptables-restore`), causing CPU spikes and latency churn at scale.
- **IPVS**: Uses kernel hash tables (`O(1)` lookup) and supports richer load-balancing algorithms (`lc`, `sh`, `sed`), though still relies on netfilter/conntrack.
- **eBPF (Cilium)**: Attaches programs directly at socket/TC/XDP hooks, bypassing `kube-proxy` and much of netfilter (`O(1)` hash maps), enabling kube-proxy-less clusters, L7 identity-aware NetworkPolicies, and Hubble flow observability.

### Q5. Explain `etcd` quorum, split-brain prevention, and why odd cluster sizes (3 or 5) matter.
- `etcd` uses the **Raft consensus algorithm** requiring a strict majority quorum: `floor(N/2) + 1`.
- 3 nodes tolerate 1 failure (quorum = 2). 4 nodes still require 3 (tolerates only 1 failure, same as 3, while adding write latency!). 5 nodes tolerate 2 failures (quorum = 3).
- Disk fsync latency (`wal_fsync_duration_seconds`) is the #1 silent etcd killer — always run etcd on dedicated low-latency NVMe SSDs and monitor leader elections and DB size (`auto-compaction` / defrag).

### Q6. How does AWS EKS VPC CNI work, and what causes "Pod stuck in ContainerCreating: failed to assign IP"?
- AWS VPC CNI assigns **real VPC ENI secondary IPs** directly to Pods (no VXLAN overlay hop -> near-native network performance).
- **Failure mode**: Each EC2 instance type caps the max ENIs and IPs per ENI (e.g., `t3.medium` supports 3 ENIs x 6 IPs = 17 usable pod IPs). Also small `/24` subnets run out of free IPs quickly.
- **Solutions**: Enable **VPC CNI Prefix Delegation** (allocates `/28` = 16 IPs per slot, multiplying pod density), size node subnets `/20` or `/19`, or use custom networking / Cilium overlay if IP space is severely constrained.

### Q7. How does IRSA (IAM Roles for Service Accounts) work under the hood?
1. EKS exposes an OIDC issuer URL registered in AWS IAM ([aws-eks/main.tf](file:///d:/modern-devops-platform/terraform/modules/aws-eks/main.tf)).
2. The Pod Identity Webhook injects `AWS_WEB_IDENTITY_TOKEN_FILE` (a projected, short-lived Kubernetes ServiceAccount JWT) and `AWS_ROLE_ARN` into the Pod.
3. The AWS SDK calls `sts:AssumeRoleWithWebIdentity` with that JWT; AWS STS verifies the signature via the EKS OIDC discovery endpoint and issues temporary STS credentials scoped to that exact `namespace:serviceaccount`.
4. **Why it matters**: Eliminates static IAM keys and prevents Pods from abusing the node's EC2 instance profile (further hardened by enforcing IMDSv2 `http_tokens = "required"` with `http_put_response_hop_limit = 1` in our launch template).

---

## 2. Supply Chain Security & GitOps Q&A

### Q8. Walk through how you prevent a compromised CI step or dependency from reaching production.
- **Code & Secrets**: Branch protection + required reviews + `gitleaks` in CI ([reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml)).
- **Dependencies & IaC**: `pip-audit` fails build on known CVEs; `checkov` blocks insecure Terraform (e.g., public buckets, IMDSv1, unencrypted EBS); `conftest` enforces OPA policies ([required-resources.rego](file:///d:/modern-devops-platform/policies/kubernetes/required-resources.rego)).
- **Artifact Integrity**: Build once, scan with `trivy`, generate CycloneDX SBOM (for rapid zero-day impact queries), push to GHCR/ECR with immutable tags, and **sign the `@sha256:...` digest using Cosign keyless OIDC** (recorded in Rekor transparency log).
- **Runtime & Admission**: Promote by **digest** (never `:latest`), verify Cosign signatures at cluster admission (Kyverno `verifyImages`), and run containers non-root + read-only rootfs.

### Q9. A zero-day CVE (like Log4Shell / OpenSSL) drops at 2 AM. How do you respond across 150 services?
1. **Inventory in < 5 minutes**: Query stored CycloneDX/SPDX SBOM artifacts (or container registry vulnerability DB) to list every production image digest containing the affected package.
2. **Immediate Containment**: Apply temporary WAF / NetworkPolicy egress/ingress mitigations if patch isn't available yet.
3. **Remediate & Verify**: Bump pinned base image / dependency, let CI rebuild + scan + sign new immutable digests, and roll out via Argo CD / Rollouts canary analysis.
4. **Prevent Recurrence**: Add regression gate in CI and document any temporary exceptions with an owner and expiry date.

---

## 3. Coding & Scripting Drills (Python / SRE Automation)

Top 50 LPA loops test clean, defensive Python/Go without heavy frameworks. Practice writing these **from scratch in 20–25 minutes** with edge-case handling:

### Drill 1: Concurrent Health Checker with Bounded Concurrency, Timeout & Jittered Retry
*Prompt: Given 500 service URLs, check health concurrently (max 20 in-flight), retry transient 5xx/timeouts up to 3 times with exponential backoff + jitter, and return p95 latency + failed endpoints.*

```python
import asyncio
import random
import time
from dataclasses import dataclass
import httpx


@dataclass
class CheckResult:
    url: str
    ok: bool
    status_code: int | None
    latency_ms: float
    error: str | None = None


async def check_one(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    url: str,
    max_retries: int = 3,
) -> CheckResult:
    async with sem:
        for attempt in range(max_retries):
            start = time.perf_counter()
            try:
                resp = await client.get(url, timeout=2.0)
                latency_ms = (time.perf_counter() - start) * 1000
                if resp.status_code < 500:
                    return CheckResult(url, resp.status_code == 200, resp.status_code, latency_ms)
                err = f"http_{resp.status_code}"
            except httpx.RequestError as exc:
                latency_ms = (time.perf_counter() - start) * 1000
                err = type(exc).__name__

            if attempt < max_retries - 1:
                backoff = (0.1 * (2 ** attempt)) + random.uniform(0, 0.05)
                await asyncio.sleep(backoff)

        return CheckResult(url, False, None, latency_ms, err)


async def check_fleet(urls: list[str], concurrency: int = 20) -> list[CheckResult]:
    sem = asyncio.Semaphore(concurrency)
    async with httpx.AsyncClient() as client:
        tasks = [check_one(client, sem, u) for u in urls]
        return await asyncio.gather(*tasks)
```

### Drill 2: Streaming Log Aggregator (Memory-Bounded Top-K Error Endpoints + p95)
*Implemented and unit-tested in `summarize_access_logs` ([sre_drills.py](file:///d:/modern-devops-platform/practice/sre_drills.py), [test_sre_drills.py](file:///d:/modern-devops-platform/tests/test_sre_drills.py)).*
- **Key interview signals**: Stream line-by-line (`O(1)` file memory), tolerate malformed JSON lines, bound route cardinality, use `heapq.nlargest` for Top-K, and discuss reservoir sampling or t-digest when exact sorting of billions of latencies exceeds RAM.

### Drill 3: Thread-Safe Sliding-Window Rate Limiter (and Distributed Redis Extension)
*Implemented and unit-tested in `SlidingWindowRateLimiter` ([sre_drills.py](file:///d:/modern-devops-platform/practice/sre_drills.py), [test_sre_drills.py](file:///d:/modern-devops-platform/tests/test_sre_drills.py)).*
- **Key interview signals**: `collections.deque` eviction of timestamps older than `now - window_seconds`, `threading.Lock` for thread safety, monotonic clock (`time.monotonic()`) to avoid NTP wall-clock jumps, and injectable clock for deterministic unit tests. To scale across N Kubernetes Pods, replace the in-memory `deque` with a **Redis Sorted Set (`ZREMRANGEBYSCORE` + `ZCARD` + `ZADD`) inside an atomic Lua script**.

### Drill 4: Dependency Graph / Deployment Order Resolution (DAG Topological Sort)
*Implemented and unit-tested in `resolve_deployment_order` ([sre_drills.py](file:///d:/modern-devops-platform/practice/sre_drills.py), [test_sre_drills.py](file:///d:/modern-devops-platform/tests/test_sre_drills.py)).*
- **Key interview signals**: Kahn's BFS topological sort with a min-heap for deterministic ordering and explicit cycle detection (`len(order) != len(nodes)`). Directly models Terraform resource graphs, CI stage DAGs, and microservice startup ordering.

### High-ROI DSA Patterns Tested in 50 LPA Platform Loops
1. **Hash Maps + Heaps (`heapq`)**: Top-K noisy tenants, top error endpoints, log frequency counters.
2. **Sliding Window (`deque`)**: Rate limiters, error-rate rolling windows, burst detection.
3. **Graph / Topological Sort**: Terraform / Helm / CI DAG dependency scheduling & cycle detection.
4. **Interval Merging / Sweeps**: Overlapping maintenance windows, alert-silencing windows, log session reconstruction.
5. **LRU / TTL Cache (`OrderedDict` + Lock)**: Config/token caching with expiry and thread safety.

---

## 4. Production Incident War-Story Structure (STAR for 50 LPA)

Prepare **3 distinct, quantified incidents** you personally drove (never fabricate lab work as production; keep lab experiments clearly labeled):

1. **Latency / Saturation Incident**: *"p99 jumped 10x after deploy -> diagnosed CFS CPU throttling / DB connection pool exhaustion -> mitigated via rollback + pool tuning -> reduced p99 from 1.8s to 110ms and added canary `AnalysisTemplate` gate."*
2. **Infrastructure / Networking Outage**: *"Service unreachable / DNS timeouts during scale-out -> identified conntrack / IP exhaustion / broken NetworkPolicy -> restored traffic in X min -> added NodeLocal DNSCache & pre-flight OPA checks."*
3. **Cost / Platform Transformation**: *"Cloud bill growing 25% MoM -> audited NAT egress, idle EBS, over-provisioned requests -> introduced Karpenter Spot + VPC endpoints + ECR lifecycle -> saved $X/month (Y%)."*
