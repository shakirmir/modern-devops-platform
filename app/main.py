from __future__ import annotations

import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Gauge, Histogram, make_asgi_app

APP_NAME = "modern-devops-platform"
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
GIT_SHA = os.getenv("GIT_SHA", "dev")
ENVIRONMENT = os.getenv("ENVIRONMENT", "local")


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON for log aggregation pipelines."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": APP_NAME,
            "environment": ENVIRONMENT,
            "version": APP_VERSION,
        }
        for key in ("request_id", "trace_id", "method", "path", "status_code", "duration_ms"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger(APP_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    return logger


logger = configure_logging()

# Prometheus RED (Rate, Errors, Duration) metrics + saturation gauge
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests processed by route template and status class.",
    labelnames=("method", "route", "status_code"),
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds.",
    labelnames=("method", "route"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
HTTP_REQUESTS_IN_FLIGHT = Gauge(
    "http_requests_in_flight",
    "Current number of in-flight HTTP requests.",
)


class AppState:
    """Mutable runtime health state supporting graceful drain and dependency checks."""

    def __init__(self) -> None:
        self.draining: bool = False
        self.dependency_ok: bool = True


runtime_state = AppState()


def _extract_trace_id(request: Request) -> str:
    traceparent = request.headers.get("traceparent", "")
    parts = traceparent.split("-")
    if len(parts) == 4 and len(parts[1]) == 32:
        return parts[1]
    return request.headers.get("x-trace-id") or uuid.uuid4().hex


def _resolve_route_template(request: Request) -> str:
    route = request.scope.get("route")
    if route is not None and hasattr(route, "path"):
        return str(route.path)
    return "unmatched"


@asynccontextmanager
async def lifespan(_: FastAPI):
    runtime_state.draining = False
    logger.info("Application startup completed")
    yield
    runtime_state.draining = True
    logger.info("Application entering graceful drain mode")


app = FastAPI(
    title="Modern DevOps Platform API",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def observability_middleware(request: Request, call_next: Callable) -> Response:
    if request.url.path.startswith("/metrics"):
        return await call_next(request)

    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    trace_id = _extract_trace_id(request)
    start = time.perf_counter()

    HTTP_REQUESTS_IN_FLIGHT.inc()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Trace-ID"] = trace_id
        return response
    finally:
        duration_seconds = time.perf_counter() - start
        route_template = _resolve_route_template(request)
        HTTP_REQUESTS_IN_FLIGHT.dec()
        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            route=route_template,
            status_code=str(status_code),
        ).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            route=route_template,
        ).observe(duration_seconds)

        logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "trace_id": trace_id,
                "method": request.method,
                "path": route_template,
                "status_code": status_code,
                "duration_ms": round(duration_seconds * 1000, 2),
            },
        )


@app.get("/")
def home():
    return {
        "application": APP_NAME,
        "message": "Application is running",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
    }


@app.get("/health")
@app.get("/healthz")
def health():
    """Liveness endpoint: verifies the Python process is responsive without probing downstream deps."""
    return {
        "status": "healthy",
        "version": APP_VERSION,
    }


@app.get("/readyz")
def readiness():
    """Readiness endpoint: gates Service traffic during shutdown drain or dependency outages."""
    if runtime_state.draining or not runtime_state.dependency_ok:
        reason = "draining" if runtime_state.draining else "dependency_unhealthy"
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "reason": reason},
        )
    return {
        "status": "ready",
        "checks": {"runtime": "ok", "dependencies": "ok"},
    }


@app.get("/version")
def version():
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "git_sha": GIT_SHA,
        "environment": ENVIRONMENT,
    }


@app.get("/api/v1/devops")
def devops_info():
    return {
        "platform": "Modern Enterprise DevOps",
        "ci": "GitHub Actions",
        "gitops": "Argo CD",
        "progressive_delivery": "Argo Rollouts",
        "container": "Docker",
        "clouds": ["Azure", "AWS"],
    }
