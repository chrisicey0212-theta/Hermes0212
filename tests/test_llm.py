import json
import unittest

import httpx

from gksa.llm import ChatClient


class ChatClientTest(unittest.TestCase):
    def test_unpaired_surrogates_are_replaced_before_encoding(self):
        seen = []

        def handler(request):
            payload = json.loads(request.content)
            seen.append(payload["messages"][0]["content"])
            return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "ok"}}]})

        http = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(http.close)
        client = ChatClient("key", "https://llm.example/v1", "model", http)
        message = client.complete([{"role": "user", "content": "bad \ud800 text"}])
        self.assertEqual(message["content"], "ok")
        self.assertEqual(seen, ["bad ? text"])

    def test_usage_tokens_accumulate_across_calls(self):
        def handler(request):
            return httpx.Response(200, json={
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 20},
            })

        http = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(http.close)
        client = ChatClient("key", "https://llm.example/v1", "model", http)
        client.complete([{"role": "user", "content": "one"}])
        client.complete([{"role": "user", "content": "two"}])
        self.assertEqual(client.input_tokens, 200)
        self.assertEqual(client.output_tokens, 40)

    def test_missing_or_malformed_usage_is_tolerated(self):
        responses = iter([
            {"choices": [{"message": {"role": "assistant", "content": "ok"}}]},
            {"choices": [{"message": {"role": "assistant", "content": "ok"}}],
             "usage": {"prompt_tokens": "junk", "completion_tokens": None}},
        ])

        def handler(request):
            return httpx.Response(200, json=next(responses))

        http = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(http.close)
        client = ChatClient("key", "https://llm.example/v1", "model", http)
        client.complete([{"role": "user", "content": "one"}])
        client.complete([{"role": "user", "content": "two"}])
        self.assertEqual(client.input_tokens, 0)
        self.assertEqual(client.output_tokens, 0)
