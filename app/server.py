"""Three local microservices using only Python standard library."""
import json
import os
import threading
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen
from urllib.parse import urlsplit

BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5)


class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = defaultdict(int)
        self.latencies = defaultdict(lambda: [0, 0.0, [0] * len(BUCKETS)])

    def observe(self, route, status, elapsed):
        with self.lock:
            self.requests[(route, status)] += 1
            record = self.latencies[route]
            record[0] += 1
            record[1] += elapsed
            for i, bound in enumerate(BUCKETS):
                if elapsed <= bound:
                    record[2][i] += 1

    def render(self):
        lines = [
            "# HELP lab3_http_requests_total HTTP API responses by route and status.",
            "# TYPE lab3_http_requests_total counter",
        ]
        with self.lock:
            for (route, status), count in sorted(self.requests.items()):
                lines.append(f'lab3_http_requests_total{{route="{route}",status="{status}"}} {count}')
            lines += [
                "# HELP lab3_http_request_duration_seconds HTTP API handler latency in seconds.",
                "# TYPE lab3_http_request_duration_seconds histogram",
            ]
            for route, (count, total, buckets) in sorted(self.latencies.items()):
                for bound, hits in zip(BUCKETS, buckets):
                    lines.append(f'lab3_http_request_duration_seconds_bucket{{route="{route}",le="{bound}"}} {hits}')
                lines.append(f'lab3_http_request_duration_seconds_bucket{{route="{route}",le="+Inf"}} {count}')
                lines.append(f'lab3_http_request_duration_seconds_sum{{route="{route}"}} {total}')
                lines.append(f'lab3_http_request_duration_seconds_count{{route="{route}"}} {count}')
        return "\n".join(lines) + "\n"


ROLE = os.getenv("SERVICE_ROLE", "gateway")
METRICS = Metrics()
CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8080/items")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders:8080/orders")


def fetch_json(url):
    with urlopen(url, timeout=2) as response:
        return json.load(response)


def dispatch(role, path, fetch=fetch_json):
    """Return status, JSON body and bounded route label."""
    if path == "/healthz":
        return 200, {"service": role, "status": "ok"}, None
    if role == "catalog" and path == "/items":
        return 200, {"items": [{"id": 1, "name": "Notebook"}, {"id": 2, "name": "Pen"}]}, "/items"
    if role == "orders" and path == "/orders":
        return 200, {"orders": [{"id": 101, "item_id": 1, "quantity": 2}]}, "/orders"
    if role == "gateway":
        if path == "/api/summary":
            try:
                return 200, {"catalog": fetch(CATALOG_URL), "orders": fetch(ORDERS_URL)}, "/api/summary"
            except (OSError, ValueError):
                return 502, {"error": "upstream unavailable"}, "/api/summary"
        if path == "/api/fail":
            return 503, {"error": "intentional lab demo failure"}, "/api/fail"
        if path == "/api/slow":
            time.sleep(0.4)
            return 200, {"status": "slow demo response"}, "/api/slow"
    return 404, {"error": "not found"}, "/other"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        started = time.monotonic()
        path = urlsplit(self.path).path
        if path == "/metrics":
            status = 200
            body = METRICS.render().encode()
            content_type = "text/plain; version=0.0.4; charset=utf-8"
        else:
            status, payload, route = dispatch(ROLE, path)
            body = json.dumps(payload).encode()
            content_type = "application/json"
            if route is not None:
                METRICS.observe(route, status, time.monotonic() - started)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()

