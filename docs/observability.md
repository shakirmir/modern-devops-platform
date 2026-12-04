# Observability

The API exposes Prometheus-compatible process and runtime metrics at `/metrics`. This endpoint is intentionally separate from `/health`: health checks answer whether the process can serve traffic, while metrics support longer-term operations and alerting.

The Kubernetes base includes two Prometheus Operator custom resources:

- `ServiceMonitor` discovers the service and scrapes `/metrics` every 30 seconds.
- `PrometheusRule` alerts when the API has not been scrapeable for five minutes.

These resources require a Prometheus Operator installation such as `kube-prometheus-stack`. The selector label `release: kube-prometheus-stack` must match the release name of that installation. The NetworkPolicy also permits inbound scrapes from the `monitoring` namespace.

For this local lab, Argo CD manages these resources through `argocd/modern-devops-observability.yaml` after Prometheus Operator is installed. To apply without Argo CD, use `kubectl apply -k kubernetes/observability`. Confirm the target is up in Prometheus before relying on the alert. Production would additionally add application request, error, latency, saturation, and SLO-based alerts; the current application intentionally keeps the instrumentation minimal and vendor-neutral.
