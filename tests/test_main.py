from fastapi.testclient import TestClient

from app.main import app, runtime_state

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert body["application"] == "modern-devops-platform"
    assert "version" in body
    assert "X-Request-ID" in response.headers
    assert "X-Trace-ID" in response.headers


def test_health_and_healthz_endpoints():
    for path in ("/health", "/healthz"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


def test_readiness_endpoint_ready_and_draining():
    runtime_state.draining = False
    runtime_state.dependency_ok = True
    ready_resp = client.get("/readyz")
    assert ready_resp.status_code == 200
    assert ready_resp.json()["status"] == "ready"

    try:
        runtime_state.draining = True
        draining_resp = client.get("/readyz")
        assert draining_resp.status_code == 503
        assert draining_resp.json()["reason"] == "draining"
    finally:
        runtime_state.draining = False


def test_readiness_endpoint_dependency_failure():
    try:
        runtime_state.dependency_ok = False
        resp = client.get("/readyz")
        assert resp.status_code == 503
        assert resp.json()["reason"] == "dependency_unhealthy"
    finally:
        runtime_state.dependency_ok = True


def test_version_and_devops_endpoints():
    version_resp = client.get("/version")
    assert version_resp.status_code == 200
    assert version_resp.json()["application"] == "modern-devops-platform"

    devops_resp = client.get("/api/v1/devops")
    assert devops_resp.status_code == 200
    assert "Azure" in devops_resp.json()["clouds"]
    assert "AWS" in devops_resp.json()["clouds"]


def test_request_id_and_traceparent_propagation():
    trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    response = client.get(
        "/health",
        headers={
            "X-Request-ID": "req-12345",
            "traceparent": f"00-{trace_id}-00f067aa0ba902b7-01",
        },
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req-12345"
    assert response.headers["X-Trace-ID"] == trace_id


def test_metrics_endpoint_exposes_red_metrics():
    client.get("/api/v1/devops")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "python_info" in response.text
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds_bucket" in response.text
    assert "http_requests_in_flight" in response.text
