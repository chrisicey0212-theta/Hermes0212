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
