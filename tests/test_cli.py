import io
import os
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from gksa.cli import main


class CliTest(unittest.TestCase):
    def test_insecure_remote_endpoint_is_a_clean_cli_error(self):
        env = {"LLM_API_KEY": "llm-key", "PARALLEL_API_KEY": "parallel-key", "LLM_MODEL": "test-model"}
        stderr = io.StringIO()
        with patch.dict(os.environ, env, clear=False), redirect_stderr(stderr):
            status = main(["question", "--llm-base-url", "http://llm.example/v1"])
        self.assertEqual(status, 1)
        self.assertIn("must use HTTPS", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_malformed_endpoint_is_a_clean_cli_error(self):
        env = {"LLM_API_KEY": "llm-key", "PARALLEL_API_KEY": "parallel-key", "LLM_MODEL": "test-model"}
        stderr = io.StringIO()
        with patch.dict(os.environ, env, clear=False), redirect_stderr(stderr):
            status = main(["question", "--llm-base-url", "https://[not-an-ip"])
        self.assertEqual(status, 1)
        self.assertIn("gksa: Invalid LLM base URL.", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
