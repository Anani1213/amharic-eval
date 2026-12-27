import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import providers  # noqa: E402

FAKE_KEY = "test-key-do-not-use-12345"
OPENAI_OK = {"model": "served-model-1",
             "choices": [{"message": {"content": "ሰላም"},
                          "finish_reason": "stop"}],
             "usage": {"total_tokens": 9}}


def fake_transport(responses, calls=None):
    """Transport returning queued (status, body); records calls."""
    queue = list(responses)

    def send(url, headers, payload, timeout):
        if calls is not None:
            calls.append({"url": url, "headers": headers,
                          "payload": payload, "timeout": timeout})
        return queue.pop(0)
    return send


class TestDryRun(unittest.TestCase):
    def test_mock_needs_no_key_no_network(self):
        def explode(*a):
            raise AssertionError("network touched in dry-run")
        record = providers.generate("mock", "demo", "ሰላም?",
                                    transport=explode, env={})
        self.assertTrue(record["dry_run"])
        self.assertIn("dry-run", record["raw_output"])
        self.assertEqual(record["temperature"], 0.0)
        self.assertEqual(record["attempts"], 0)
        for field in ("provider", "model_id", "date", "latency_ms",
                      "raw_output"):
            self.assertIn(field, record)

    def test_dry_run_flag_and_mock_responses(self):
        record = providers.generate(
            "openrouter", "m", "q", dry_run=True, env={},
            mock_responses={"q": "መልስ"})
        self.assertEqual(record["raw_output"], "መልስ")
        record = providers.generate(
            "groq", "m", "q", dry_run=True, env={},
            mock_responses=lambda prompt: "callable:" + prompt)
        self.assertEqual(record["raw_output"], "callable:q")


class TestProviders(unittest.TestCase):
    def test_openrouter_request_and_record(self):
        calls = []
        record = providers.generate(
            "openrouter", "some/model", "ሰላም?",
            env={"OPENROUTER_API_KEY": FAKE_KEY},
            transport=fake_transport([(200, OPENAI_OK)], calls),
            sleep=lambda s: None)
        self.assertEqual(record["raw_output"], "ሰላም")
        self.assertEqual(record["model_id"], "served-model-1")
        self.assertEqual(record["requested_model"], "some/model")
        self.assertEqual(record["attempts"], 1)
        self.assertIn("openrouter.ai", calls[0]["url"])
        self.assertEqual(calls[0]["payload"]["temperature"], 0.0)
        self.assertEqual(calls[0]["headers"]["Authorization"],
                         f"Bearer {FAKE_KEY}")
        self.assertNotIn(FAKE_KEY, json.dumps(record))

    def test_groq_and_huggingface_endpoints(self):
        for provider, env_var, fragment in (
                ("groq", "GROQ_API_KEY", "api.groq.com"),
                ("huggingface", "HF_TOKEN", "router.huggingface.co"),
                ("hf", "HUGGINGFACE_API_KEY", "router.huggingface.co")):
            calls = []
            providers.generate(provider, "m", "q", env={env_var: FAKE_KEY},
                               transport=fake_transport([(200, OPENAI_OK)],
                                                        calls),
                               sleep=lambda s: None)
            self.assertIn(fragment, calls[0]["url"])

    def test_gemini_header_auth_and_parsing(self):
        calls = []
        body = {"modelVersion": "gemini-x-001",
                "candidates": [{"content": {"parts": [{"text": "ሰላም "},
                                                      {"text": "ዓለም"}]},
                                "finishReason": "STOP"}],
                "usageMetadata": {"totalTokenCount": 5}}
        record = providers.generate(
            "gemini", "gemini-x", "ሰላም?",
            env={"GEMINI_API_KEY": FAKE_KEY},
            transport=fake_transport([(200, body)], calls),
            sleep=lambda s: None)
        self.assertEqual(record["raw_output"], "ሰላም ዓለም")
        self.assertEqual(record["model_id"], "gemini-x-001")
        self.assertEqual(calls[0]["headers"]["x-goog-api-key"], FAKE_KEY)
        self.assertNotIn(FAKE_KEY, calls[0]["url"])  # never in URL/logs
        self.assertEqual(
            calls[0]["payload"]["generationConfig"]["temperature"], 0.0)

    def test_missing_key_fails_before_network(self):
        def explode(*a):
            raise AssertionError("network touched without key")
        with self.assertRaises(providers.ProviderError) as ctx:
            providers.generate("groq", "m", "q", env={}, transport=explode)
        self.assertIn("GROQ_API_KEY", str(ctx.exception))

    def test_unknown_provider_and_bad_temperature(self):
        with self.assertRaises(providers.ProviderError):
            providers.generate("nope", "m", "q", env={})
        with self.assertRaises(providers.ProviderError):
            providers.generate("mock", "m", "q", temperature=3.0, env={})


class TestRetryAndErrors(unittest.TestCase):
    def test_retry_with_backoff_then_success(self):
        delays = []
        record = providers.generate(
            "groq", "m", "q", env={"GROQ_API_KEY": FAKE_KEY},
            transport=fake_transport([(429, {"error": "slow down"}),
                                      (503, "busy"),
                                      (200, OPENAI_OK)]),
            base_delay=0.5, sleep=delays.append)
        self.assertEqual(record["attempts"], 3)
        self.assertEqual(delays, [0.5, 1.0])  # exponential backoff

    def test_network_error_retried_then_raised_scrubbed(self):
        def send(url, headers, payload, timeout):
            raise urllib.error.URLError(f"failed with {FAKE_KEY}")
        with self.assertRaises(providers.ProviderError) as ctx:
            providers.generate("groq", "m", "q",
                               env={"GROQ_API_KEY": FAKE_KEY},
                               transport=send, max_retries=1,
                               sleep=lambda s: None)
        self.assertNotIn(FAKE_KEY, str(ctx.exception))
        self.assertIn("[redacted]", str(ctx.exception))

    def test_client_error_not_retried_and_key_scrubbed(self):
        calls = []
        with self.assertRaises(providers.ProviderError) as ctx:
            providers.generate(
                "openrouter", "m", "q",
                env={"OPENROUTER_API_KEY": FAKE_KEY},
                transport=fake_transport(
                    [(401, {"error": {"message": f"bad key {FAKE_KEY}"}})],
                    calls),
                sleep=lambda s: None)
        self.assertEqual(len(calls), 1)
        self.assertEqual(ctx.exception.status, 401)
        self.assertNotIn(FAKE_KEY, str(ctx.exception))


class TestRunTasksAndTransport(unittest.TestCase):
    def test_run_tasks_rows_and_error_recording(self):
        tasks = [{"id": "qa-001", "prompt": "a"},
                 {"id": "qa-002", "prompt": "b"}]
        rows = providers.run_tasks(tasks, "mock", "demo", env={})
        self.assertEqual([r["id"] for r in rows], ["qa-001", "qa-002"])
        self.assertTrue(all(r["prediction"] for r in rows))
        rows = providers.run_tasks(tasks, "groq", "m", env={})
        self.assertTrue(all("error" in r and r["prediction"] == ""
                            for r in rows))
        with self.assertRaises(providers.ProviderError):
            providers.run_tasks(tasks, "groq", "m", env={},
                                on_error="raise")

    def test_default_transport_uses_urllib(self):
        captured = {}

        class FakeResponse(io.BytesIO):
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(request, timeout=None):
            captured["url"] = request.full_url
            captured["auth"] = request.get_header("Authorization")
            captured["payload"] = json.loads(request.data.decode())
            return FakeResponse(json.dumps(OPENAI_OK).encode())

        with mock.patch.object(providers.urllib.request, "urlopen",
                               fake_urlopen):
            record = providers.generate(
                "groq", "m", "ሰላም?", env={"GROQ_API_KEY": FAKE_KEY},
                sleep=lambda s: None)
        self.assertEqual(record["raw_output"], "ሰላም")
        self.assertEqual(captured["auth"], f"Bearer {FAKE_KEY}")
        self.assertEqual(captured["payload"]["messages"][-1]["content"],
                         "ሰላም?")


if __name__ == "__main__":
    unittest.main()
