import io
import json
import unittest
from unittest.mock import patch

from scripts import generate_episode_scripts as generator


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def response(content, finish_reason="stop", reasoning=None):
    return Response(json.dumps({"choices": [{"finish_reason": finish_reason,
        "message": {"content": content, "reasoning_content": reasoning}}]}).encode())


class ModelResponseTests(unittest.TestCase):
    def test_request_disables_thinking_and_uses_grammar(self):
        with patch.object(generator.urllib.request, "urlopen", return_value=response('{"title":"ok"}')) as send:
            self.assertEqual(generator.call_gemma("prompt", 100, "http://127.0.0.1:8080"), {"title": "ok"})
        body = json.loads(send.call_args.args[0].data)
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
        self.assertEqual(body["grammar"], generator.JSON_GBNF)
        self.assertNotIn("response_format", body)

    def test_truncated_response_is_retried_then_fails_closed(self):
        with patch.object(generator.urllib.request, "urlopen", side_effect=lambda *a, **k: response('{"title":"ok"}', "length")), patch.object(generator.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "output limit"):
                generator.call_gemma("prompt", 100, "http://127.0.0.1:8080")

    def test_empty_reasoning_response_reports_diagnostics(self):
        with patch.object(generator.urllib.request, "urlopen", side_effect=lambda *a, **k: response("", "stop", "analysis")), patch.object(generator.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "reasoning_chars=8"):
                generator.call_gemma("prompt", 100, "http://127.0.0.1:8080")

