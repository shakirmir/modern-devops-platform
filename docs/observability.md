# Observability and SLO Design

## 1. Application Instrumentation

[app/main.py](file:///d:/modern-devops-platform/app/main.py) provides:
- **Separate health semantics**: `/healthz` (and `/health`) checks process liveness without external dependencies; `/readyz` checks runtime drain state and dependency readiness (`503` when draining or degraded).
- **Prometheus RED metrics** at `/metrics`:
  - `http_requests_total{method,route,status_code}` (Rate & Errors)
  - `http_request_duration_seconds_bucket{method,route,le}` (Duration quantiles)
  - `http_requests_in_flight` (Saturation)
  - Uses FastAPI route templates (never raw paths) to prevent label cardinality explosions.
- **Structured JSON logs & trace correlation**: Emits single-line JSON logs including `request_id`, `trace_id` (from W3C `traceparent` or `X-Trace-ID`), `method`, `path`, `status_code`, and `duration_ms`.

## 2. Prometheus Operator & Grafana

[kubernetes/observability/](file:///d:/modern-devops-platform/kubernetes/observability/kustomization.yaml) includes:
- [servicemonitor.yaml](file:///d:/modern-devops-platform/kubernetes/observability/servicemonitor.yaml): Scrapes `/metrics` every 30 seconds.
- [prometheus-rule.yaml](file:///d:/modern-devops-platform/kubernetes/observability/prometheus-rule.yaml): Alerts on target unavailability (`up == 0`), **multi-window 5xx SLO error-budget burn rate** (`ModernDevOpsApiHighErrorRate`), and **p95 latency > 500ms** (`ModernDevOpsApiHighP95Latency`).
- [grafana-dashboard.json](file:///d:/modern-devops-platform/kubernetes/observability/grafana-dashboard.json): Importable Grafana dashboard for RPS, 5xx %, p50/p95/p99 latency, and in-flight requests.
