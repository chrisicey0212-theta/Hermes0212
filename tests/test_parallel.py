import json
import unittest
from unittest.mock import patch

import httpx

from gksa.parallel import ParallelClient, ParallelError


class ParallelClientTest(unittest.TestCase):
    def client(self, handler):
        http = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(http.close)
        return ParallelClient("test-key", http)

    def test_search_v1_fast_and_exact_metadata_overrides_sku(self):
        def handler(request):
            self.assertEqual(str(request.url), "https://api.parallel.ai/v1/search")
            self.assertEqual(request.headers["x-api-key"], "test-key")
            self.assertEqual(json.loads(request.content), {
                "objective": "UN origins", "search_queries": ["UN founding", "聯合國 成立"],
                "mode": "fast",
            })
            return httpx.Response(200, json={
                "results": [], "usage": [{"name": "sku_search", "count": 1}],
                "_meta": {"parallel/usage": {"cost_usd": "0.0004"}},
            })

        client = self.client(handler)
        client.web_search("UN origins", ["UN founding", "聯合國 成立"])
        self.assertEqual(client.costs.summary(),
                         "Parallel cost: US$0.0004 (reported usage; 1 completed calls)")
        with self.assertRaises(ValueError):
            client.web_search("UN origins", [])

    def test_extract_v1_excerpts_and_full_content(self):
        bodies = []

        def handler(request):
            self.assertEqual(request.url.path, "/v1/extract")
            self.assertEqual(request.headers["x-api-key"], "test-key")
            bodies.append(json.loads(request.content))
            return httpx.Response(200, json={
                "results": [], "errors": [], "usage": [{"name": "sku_extract_excerpts", "count": 2}],
            })

        client = self.client(handler)
        client.web_fetch(["https://www.un.org"], "Get dates")
        client.web_fetch(["https://www.un.org"], "Get dates", full_content=True)
        self.assertEqual(bodies, [
            {"urls": ["https://www.un.org"], "objective": "Get dates"},
            {"urls": ["https://www.un.org"], "objective": "Get dates",
             "advanced_settings": {"full_content": True}},
        ])
        self.assertEqual(client.costs.summary(),
                         "Parallel cost: US$0.004 (list-price estimate; 2 completed calls)")

    def test_responses_tiers_and_follow_up(self):
        requests = []

        def handler(request):
            self.assertEqual(request.url.path, "/v1/responses")
            self.assertEqual(request.headers["authorization"], "Bearer test-key")
            self.assertNotIn("x-api-key", request.headers)
            requests.append(json.loads(request.content))
            return httpx.Response(200, json={"id": "resp_test", "status": "completed", "usage": None})

        client = self.client(handler)
        client.web_research("UN founding?", "low")
        client.web_research("Other sources?", "high", previous_response_id="resp_test")
        self.assertEqual(requests, [
            {"model": "parallel", "input": "UN founding?", "reasoning": {"effort": "low"}},
            {"model": "parallel", "input": "Other sources?", "reasoning": {"effort": "high"},
             "previous_response_id": "resp_test"},
        ])
        self.assertEqual(client.costs.summary(),
                         "Parallel cost: US$0.26 (list-price estimate; 2 completed calls)")

    @patch("gksa.parallel.sleep")
    def test_task_reuses_run_after_408_and_bills_once(self, sleep):
        calls = []

        def handler(request):
            self.assertEqual(request.headers["x-api-key"], "test-key")
            calls.append((request.method, str(request.url)))
            if request.method == "POST":
                self.assertEqual(json.loads(request.content), {
                    "processor": "pro", "input": "Research UN history",
                    "task_spec": {"output_schema": {"type": "text"}},
                })
                return httpx.Response(200, json={"run_id": "trun_test", "status": "queued"})
            if len(calls) == 2:
                return httpx.Response(408)
            return httpx.Response(200, json={
                "run": {"run_id": "trun_test", "status": "completed"},
                "output": {"content": "History", "basis": []},
            })

        client = self.client(handler)
        self.assertEqual(client.deep_research("Research UN history")["output"]["content"], "History")
        self.assertEqual(calls, [
            ("POST", "https://api.parallel.ai/v1/tasks/runs"),
            ("GET", "https://api.parallel.ai/v1/tasks/runs/trun_test/result?timeout=25"),
            ("GET", "https://api.parallel.ai/v1/tasks/runs/trun_test/result?timeout=25"),
        ])
        sleep.assert_called_once_with(1)
        self.assertEqual(client.costs.summary(),
                         "Parallel cost: US$0.1 (list-price estimate; 1 completed calls)")

    def test_errors_do_not_expose_response_bodies_or_record_success(self):
        client = self.client(lambda _: httpx.Response(401, json={"detail": "private response"}))
        with self.assertRaisesRegex(ParallelError, r"^Parallel POST returned HTTP 401\.$"):
            client.web_research("Question")
        self.assertEqual(client.costs.entries, [])
