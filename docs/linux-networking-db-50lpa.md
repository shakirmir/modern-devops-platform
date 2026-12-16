# Linux, Networking, Databases & January Sprint Plan (50 LPA Target)

This guide closes the operational depth gaps tested in Senior/Staff DevOps & SRE loops: **live Linux triage, load-balancer/network failure modes, stateful database/cache bottlenecks, and a day-by-day Dec–Jan preparation schedule**.

---

## 1. Linux Production Troubleshooting Playbook (USE Method)

When dropped into a broken Linux host during a live round, follow **Utilization → Saturation → Errors** systematically rather than guessing:

### 60-Second Triage Sequence
```bash
uptime                         # Load average vs CPU count (nproc)
dmesg -T | tail -n 30          # Kernel OOM kills, hardware/NIC errors, disk resets
vmstat 1 5                     # r (runnable queue), si/so (swap thrashing), wa (I/O wait), cs (context switches)
mpstat -P ALL 1 3              # Per-core CPU saturation (single-threaded bottleneck vs all cores)
pidstat -u -r -d 1 3           # Top CPU, memory, and disk-I/O processes
iostat -xz 1 3                 # Disk await (ms), %util, queue depth (aqu-sz)
free -m                        # Available memory vs buffers/page cache
ss -s && ss -tunap | head -30  # Socket states (TIME_WAIT, CLOSE_WAIT, SYN_RECV)
```

### Classic Linux Traps Asked in 50 LPA Interviews

1. **`No space left on device` when `df -h` shows 40% free**:
   - **Cause A — Inode exhaustion**: Millions of tiny files (e.g., session files, uncleaned cache) consumed all inodes. Verify with `df -i`.
   - **Cause B — Deleted-but-open file descriptors**: A process (or log shipper) still holds an open FD to an unlinked large log file, so kernel won't reclaim blocks until FD closes. Find with `lsof +L1` (or `ls -la /proc/<pid>/fd | grep deleted`). Fix safely by truncating (`: > /proc/<pid>/fd/<fd>`) or gracefully reloading the daemon — never blindly `kill -9` a DB.
2. **High Load Average with Low CPU %**:
   - Linux load average counts both **runnable (`R`)** and **uninterruptible sleep (`D` — typically blocked disk/NFS I/O)** processes. Check `vmstat` `b` and `wa` columns + `iostat -xz` `await` to confirm I/O saturation rather than CPU exhaustion.
3. **Ephemeral Port / `conntrack` Exhaustion on NAT/Proxy Nodes**:
   - High short-lived outbound HTTP traffic leaves sockets in `TIME_WAIT` (60s) or fills `nf_conntrack_max`.
   - Inspect: `cat /proc/sys/net/netfilter/nf_conntrack_count` vs `nf_conntrack_max`, and `ss -tan state time-wait | wc -l`.
   - Fix: Enable HTTP keep-alive connection pooling in clients, widen `ip_local_port_range`, or tune `nf_conntrack_max` + `tcp_tw_reuse` carefully.
4. **Packet Loss / Hung Syscalls**:
   - Network proof: `tcpdump -ni eth0 port 8000 -vv` or `nc -zv <host> <port>`.
   - Process hung on lock/DNS/socket: `strace -f -p <pid> -e trace=network,file` (or `-c` for syscall latency summary).
   - Systemd unit crash history: `journalctl -u <service> --since "15 minutes ago" -p err..emerg`.

---

## 2. Networking, Load Balancers & Classic 502/504 Bugs

### The Classic Intermittent 502 Bug: Keep-Alive Timeout Race
- **Scenario**: Clients behind AWS ALB (or Nginx) randomly receive `502 Bad Gateway` under moderate load, while `/health` passes.
- **Root Cause**:
  - ALB defaults to `idle_timeout = 60s` and reuses pooled TCP connections to backend Pods.
  - Uvicorn (`--timeout-keep-alive`, default `5s`!) or Gunicorn/Nginx closes its idle TCP socket at `5s`.
  - If ALB sends a new HTTP request on that pooled connection at the exact millisecond Uvicorn sends a TCP `FIN`, ALB hits a closed/reset socket and returns `502` to the client.
- **Rule of Thumb**: **Always set backend keep-alive timeout strictly HIGHER than the upstream load balancer's idle timeout** (e.g., ALB `60s` → Uvicorn `--timeout-keep-alive 65` or `75`).

### L4 (NLB) vs L7 (ALB / Nginx / Envoy) Trade-Offs
| Dimension | L4 Load Balancer (AWS NLB) | L7 Load Balancer (ALB / Envoy / Nginx) |
|---|---|---|
| Operates on | TCP/UDP/TLS passthrough | HTTP/HTTPS/gRPC headers, paths, hostnames |
| Latency & Throughput | Ultra-low latency, millions of RPS, static IPs | Slight proxy overhead, terminates TLS |
| Features | Preserves client source IP natively; zero HTTP inspection | Canary weights, WAF, OIDC auth, retries, rate limiting |
| When to choose | gRPC high-throughput, non-HTTP TCP, static IP allowlists, Envoy ingress behind NLB | Standard web/API routing, path/header routing, WAF |

### Ingress vs Gateway API vs Service Mesh (mTLS)
- **Ingress**: Simple single-team HTTP(S) routing; advanced features require controller-specific annotations.
- **Gateway API**: Role-oriented (`GatewayClass` → infra team, `Gateway` → platform team, `HTTPRoute` → app teams), native weighted traffic splitting (`weight: 90/10`), header matching, and portable across controllers.
- **Service Mesh (Istio / Linkerd / Cilium)**: Adds **zero-trust mTLS** between Pods, L7 retries/timeouts/circuit breaking, and golden-signal telemetry without touching app code — at the cost of sidecar/agent memory, CPU, and operational complexity. Adopt a mesh only when mTLS compliance or cross-service L7 traffic control justifies the tax.

### Enterprise Cloud Connectivity
- **VPC Peering vs Transit Gateway (TGW)**: Peering is non-transitive (`N*(N-1)/2` mesh explosion past ~5 VPCs); TGW is a hub-and-spoke router supporting transitive routing across hundreds of VPCs + VPN/Direct Connect.
- **PrivateLink / VPC Endpoints**: Exposes internal services or AWS APIs (S3, ECR, Secrets Manager, STS) privately without traversing public internet or paying NAT Gateway per-GB data processing fees.

---

## 3. Databases, Caching & Stateful Bottlenecks

### Q1. Why do Kubernetes autoscaled Pods crash PostgreSQL during traffic spikes?
- **Problem**: FastAPI Pods scale from 5 → 50 via HPA. If each Pod opens a pool of 20 DB connections, PostgreSQL suddenly receives 1,000 connections — exhausting `max_connections` and thrashing memory/CPU on backend forks.
- **Solution**: Place **PgBouncer** in `transaction` pooling mode between Pods and PostgreSQL (multiplexing thousands of short app sessions onto ~50–100 actual DB connections), enforce connection timeouts, and set HPA max/circuit breakers aligned with DB capacity.

### Q2. How do you execute zero-downtime schema migrations with Canary / Rolling deployments?
Use the **Expand-and-Contract** pattern across 3 independent releases (never bundle breaking `ALTER TABLE ... RENAME/DROP` with app code):
1. **Expand**: Add new nullable column/table (`ADD COLUMN ... NULL`, or `CREATE INDEX CONCURRENTLY` to avoid locking writes!). Dual-write to old and new columns if needed; backfill in small throttled batches.
2. **Migrate Traffic**: Deploy new app version reading/writing the new schema while old canary/rolling pods still work safely with the old columns.
3. **Contract**: Only after 100% of old Pods are retired and rollback window has passed, drop the deprecated column/trigger.

### Q3. How do you protect Redis and PostgreSQL from a "Cache Stampede" (Thundering Herd)?
- **Problem**: A hot cache key expires (or Redis restarts), and 5,000 concurrent API requests simultaneously miss Redis and slam PostgreSQL with identical expensive queries.
- **Mitigations**:
  1. **Jittered TTLs**: Add random jitter (`ttl + random(0, 60s)`) so keys don't expire simultaneously.
  2. **Single-flight / Mutex lock**: Only one worker recomputes the key on miss while peers wait briefly or serve stale-while-revalidate.
  3. **Memory & Eviction hygiene**: Set explicit `maxmemory` and `allkeys-lru` (for pure cache) vs `noeviction` (for session/queue stores where silent key drops cause corruption).

---

## 4. Dec 16 → January: 3-Week 50 LPA Interview Sprint Schedule

Aim for **2.5–3 hours/day** on weekdays and **4 hours/day** on weekends:

| Days | Focus | Concrete Daily Output |
|---|---|---|
| **Days 1–3** | **Ship & Verify Repo on `main`** | Merge branch to `main`, verify GitHub Actions green (Ruff, Pytest >=80%, Pip-Audit, Gitleaks, Checkov, Conftest, Trivy, SBOM, Cosign). Run Kind + Argo CD + Rollouts locally and log digests/URLs in [evidence-log.md](file:///d:/modern-devops-platform/docs/evidence-log.md). |
| **Days 4–7** | **Python/SRE Coding + DSA Drills** | Solve [practice/sre_drills.py](file:///d:/modern-devops-platform/practice/sre_drills.py) from blank file in < 25m each (concurrent health checker, streaming log parser, sliding-window rate limiter, DAG topological sort) + 10 LeetCode Mediums (HashMap, Heap/Top-K, Sliding Window, BFS/TopoSort, Intervals). |
| **Days 8–11** | **Linux & K8s Live Debugging** | Practice breaking & fixing your Kind cluster: bad image digest (`ImagePullBackOff`), wrong `readinessProbe` path, broken `NetworkPolicy` blocking CoreDNS, tight memory limit (`OOMKilled` 137), and `preStop`/keep-alive tests. Drill all Linux commands in Section 1. |
| **Days 12–15** | **System Design Whiteboarding** | Draw from memory in 35 minutes each: (1) Multi-Region DR, (2) IDP for 200+ Services, (3) Observability & Multi-Window SLO Burn Rates, (4) FinOps 40% Cost Reduction — using [architecture-design-50lpa.md](file:///d:/modern-devops-platform/docs/architecture-design-50lpa.md). |
| **Days 16–21** | **Full Mock Loops & STAR Stories** | Polish 4 quantified production STAR stories (MTTR reduction, Cost savings, Migration/Zero-downtime, Security/Compliance win). Run 2 timed 60-minute mock interviews covering coding + debugging + architecture. |

### 50 LPA Readiness Scorecard (Self-Check Before Interviews)
- [ ] GitHub `main` branch has green CI + SBOM + Cosign + OPA + Checkov + Trivy evidence.
- [ ] Can write a bounded-concurrency retry script, streaming log aggregator, and rate limiter in Python without Googling syntax.
- [ ] Can explain `preStop` + `/readyz`, CFS CPU throttling, `ndots:5` + `conntrack`, Keep-Alive 502 race, and IRSA end-to-end on a whiteboard.
- [ ] Can design Multi-Region DR (RPO/RTO + DB split-brain), IDP multi-tenancy, and FinOps cost reduction with concrete numbers.
- [ ] Have 3–4 truthful, quantified production STAR stories ready (clearly distinguishing real production impact from this portfolio lab).
