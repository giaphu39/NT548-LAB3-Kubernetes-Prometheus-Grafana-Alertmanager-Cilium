import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import Metrics, dispatch


class Lab3Tests(unittest.TestCase):
    def test_catalog(self):
        status, data, _ = dispatch("catalog", "/items")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 2)

    def test_orders(self):
        self.assertEqual(dispatch("orders", "/orders")[0], 200)

    def test_gateway(self):
        status, data, route = dispatch("gateway", "/api/summary", lambda url: {"url": url})
        self.assertEqual((status, route), (200, "/api/summary"))
        self.assertIn("catalog", data)
        self.assertIn("orders", data)

    def test_upstream_failure(self):
        def fail(url):
            raise OSError("offline")
        self.assertEqual(dispatch("gateway", "/api/summary", fail)[0], 502)

    def test_demo_and_unknown(self):
        self.assertEqual(dispatch("gateway", "/api/fail")[0], 503)
        self.assertEqual(dispatch("gateway", "/api/slow")[0], 200)
        self.assertEqual(dispatch("gateway", "/missing")[2], "/other")
        self.assertIsNone(dispatch("gateway", "/healthz")[2])

    def test_metrics(self):
        metrics = Metrics()
        metrics.observe("/api/summary", 200, 0.02)
        metrics.observe("/api/summary", 503, 0.5)
        output = metrics.render()
        self.assertIn('lab3_http_requests_total{route="/api/summary",status="503"} 1', output)
        self.assertIn('le="+Inf"} 2', output)
        self.assertIn('lab3_http_request_duration_seconds_count{route="/api/summary"} 2', output)
        self.assertIn('le="0.025"} 1', output)


if __name__ == "__main__":
    unittest.main()

