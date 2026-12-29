import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from scripts import generate_episode_scripts as g
from scripts.build_episode_batch import make_batch
from test_episode_batch import DialogueValidationTests


class BriefRetryTests(unittest.TestCase):
    def test_short_drafts_are_retried_and_accepted_only_after_validation(self):
        slot = next(s for s in make_batch(date(2026, 12, 29))["slots"] if s["countryCode"] == "MX")
        sources = [{"countryCode": "MX", "url": f"https://p{i}.example/a", "articleText": "text"} for i in range(3)]
        drafts = [DialogueValidationTests.result(16, n) for n in (600, 790, 900)]
        prompts = []
        def generate(prompt, *args):
            prompts.append(prompt)
            return drafts[len(prompts)-1]
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory)
            (d / "batch.json").write_text(json.dumps({"slots": [slot]}))
            (d / "research.json").write_text(json.dumps({"items": sources}))
            with patch.object(sys, "argv", ["generate", "--batch", str(d / "batch.json"), "--research", str(d / "research.json"), "--output", str(d / "out.json")]), patch.object(g, "call_gemma", side_effect=generate):
                g.main()
            self.assertEqual(len(prompts), 3)
            self.assertIn("950 y 1100", prompts[2])
            self.assertTrue((d / "out.json").exists())
