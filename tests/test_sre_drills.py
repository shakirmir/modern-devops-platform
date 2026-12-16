import json
import pytest

from practice.sre_drills import (
    SlidingWindowRateLimiter,
    resolve_deployment_order,
    summarize_access_logs,
)


def test_summarize_access_logs_handles_malformed_and_computes_top_errors():
    logs = [
        json.dumps({"path": "/api/v1/devops", "status_code": 200, "duration_ms": 12.0}),
        json.dumps({"path": "/api/v1/devops", "status_code": 502, "duration_ms": 210.0}),
        json.dumps({"path": "/health", "status_code": 200, "duration_ms": 2.0}),
        json.dumps({"path": "/orders", "status_code": 500, "duration_ms": 40.0}),
        json.dumps({"path": "/orders", "status_code": 503, "duration_ms": 95.0}),
        "{bad json line",
        "",
    ]

    summary = summarize_access_logs(logs, top_k=2)

    assert summary["malformed_lines"] == 1
    assert summary["top_error_routes"][0].route == "/orders"
    assert summary["top_error_routes"][0].error_5xx_count == 2
    assert summary["routes"]["/api/v1/devops"].p95_latency_ms == 210.0


def test_sliding_window_rate_limiter_enforces_and_expires_window():
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=10.0)

    assert limiter.allow("tenant-a", now=0.0) is True
    assert limiter.allow("tenant-a", now=5.0) is True
    assert limiter.allow("tenant-a", now=9.0) is False
    assert limiter.allow("tenant-b", now=9.0) is True
    # First event at t=0.0 expires once timestamp >= 10.0
    assert limiter.allow("tenant-a", now=10.0) is True


def test_resolve_deployment_order_deterministic_and_detects_cycles():
    order = resolve_deployment_order(
        {
            "app": ["eks", "rds"],
            "eks": ["vpc"],
            "rds": ["vpc"],
            "vpc": [],
        }
    )
    assert order == ["vpc", "eks", "rds", "app"]

    with pytest.raises(ValueError, match="Cyclic"):
        resolve_deployment_order({"a": ["b"], "b": ["a"]})
