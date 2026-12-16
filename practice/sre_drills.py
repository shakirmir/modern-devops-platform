from __future__ import annotations

import heapq
import json
import math
import threading
import time
from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class RouteStats:
    route: str
    total_requests: int
    error_5xx_count: int
    p95_latency_ms: float


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    rank = max(0, math.ceil((pct / 100.0) * len(sorted_values)) - 1)
    return round(sorted_values[rank], 2)


def summarize_access_logs(lines: Iterable[str], top_k: int = 5) -> dict[str, object]:
    """Stream JSON access logs and return Top-K 5xx routes plus per-route p95 latency."""
    totals: dict[str, int] = defaultdict(int)
    errors_5xx: dict[str, int] = defaultdict(int)
    latencies: dict[str, list[float]] = defaultdict(list)
    malformed_lines = 0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            malformed_lines += 1
            continue

        route = str(record.get("path") or record.get("route") or "unknown")
        status_code = int(record.get("status_code", 0))
        duration_ms = float(record.get("duration_ms", 0.0))

        totals[route] += 1
        if 500 <= status_code < 600:
            errors_5xx[route] += 1
        latencies[route].append(duration_ms)

    route_stats = [
        RouteStats(
            route=route,
            total_requests=totals[route],
            error_5xx_count=errors_5xx[route],
            p95_latency_ms=_percentile(sorted(latencies[route]), 95.0),
        )
        for route in totals
    ]

    top_error_routes = heapq.nlargest(
        top_k,
        route_stats,
        key=lambda item: (item.error_5xx_count, item.p95_latency_ms, item.route),
    )

    return {
        "malformed_lines": malformed_lines,
        "routes": {item.route: item for item in route_stats},
        "top_error_routes": top_error_routes,
    }


class SlidingWindowRateLimiter:
    """Thread-safe per-tenant sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        if max_requests <= 0 or window_seconds <= 0:
            raise ValueError("max_requests and window_seconds must be positive")
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, tenant_id: str, now: float | None = None) -> bool:
        timestamp = time.monotonic() if now is None else now
        cutoff = timestamp - self._window_seconds

        with self._lock:
            bucket = self._events[tenant_id]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                return False

            bucket.append(timestamp)
            return True


def resolve_deployment_order(dependencies: dict[str, Iterable[str]]) -> list[str]:
    """Return a deterministic topological deployment order or raise ValueError on cycles."""
    in_degree: dict[str, int] = {}
    dependents: dict[str, list[str]] = defaultdict(list)

    for node, deps in dependencies.items():
        in_degree.setdefault(node, 0)
        for dep in deps:
            in_degree.setdefault(dep, 0)
            dependents[dep].append(node)
            in_degree[node] += 1

    ready_heap = [node for node, deg in in_degree.items() if deg == 0]
    heapq.heapify(ready_heap)
    order: list[str] = []

    while ready_heap:
        current = heapq.heappop(ready_heap)
        order.append(current)
        for nxt in dependents[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(ready_heap, nxt)

    if len(order) != len(in_degree):
        raise ValueError("Cyclic dependency detected in deployment graph")

    return order
