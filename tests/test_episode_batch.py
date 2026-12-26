#!/usr/bin/env python3
"""Small deterministic tests for the MAPA COMÚN batch planner."""
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_episode_batch import make_batch
from generate_episode_scripts import validate_script


class EpisodeBatchTests(unittest.TestCase):
    def test_monday_and_friday_create_twelve_slots(self):
        for day in (date(2026, 12, 28), date(2027, 1, 1)):
            batch = make_batch(day)
            self.assertEqual(batch["expectedEpisodeCount"], 12)
            self.assertEqual(len(batch["slots"]), 12)
            self.assertEqual(batch["formats"], ["brief", "deep"])

    def test_other_days_create_six_briefs(self):
        for day in (date(2026, 12, 24), date(2026, 12, 29), date(2026, 12, 30)):
            batch = make_batch(day)
            self.assertEqual(batch["expectedEpisodeCount"], 6)
            self.assertEqual(batch["formats"], ["brief"])
            self.assertTrue(all(slot["type"] == "brief" for slot in batch["slots"]))

    def test_every_country_has_equal_slots_and_unique_ids(self):
        for day in (date(2026, 12, 28), date(2026, 12, 29)):
            batch = make_batch(day)
            ids = [slot["id"] for slot in batch["slots"]]
            self.assertEqual(len(ids), len(set(ids)))
            counts = {}
            for slot in batch["slots"]:
                counts[slot["countryCode"]] = counts.get(slot["countryCode"], 0) + 1
            self.assertEqual(len(counts), 6)
            self.assertEqual(len(set(counts.values())), 1)

    def test_brazil_research_is_portuguese_but_script_is_spanish(self):
        batch = make_batch(date(2026, 12, 29))
        brazil = next(slot for slot in batch["slots"] if slot["countryCode"] == "BR")
        self.assertEqual(brazil["researchLanguage"], "pt-BR")
        self.assertEqual(brazil["scriptLanguage"], "es")


class DialogueValidationTests(unittest.TestCase):
    @staticmethod
    def make_script(turns: int, body_words: int) -> str:
        tokens = [f"term{index:04d}" for index in range(body_words)]
        chunks = [tokens[index::turns] for index in range(turns)]
        return "\\n".join(
            f"{'Marina' if index % 2 == 0 else 'Diego'}: " + " ".join(chunk)
            for index, chunk in enumerate(chunks)
        )

    @staticmethod
    def result(turns: int, body_words: int) -> dict:
        return {
            "title": "Prueba editorial",
            "description": "Descripción de prueba.",
            "editorial_status": "ready",
            "script": DialogueValidationTests.make_script(turns, body_words),
            "story_ids": ["S1", "S2", "S3"],
        }

    @staticmethod
    def sources() -> list[dict]:
        return [{"url": f"https://publisher{index}.example"} for index in range(1, 4)]

    def test_six_to_eight_minute_script_with_sixteen_turns_passes(self):
        slot = {"type": "brief"}
        problems = validate_script(slot, self.result(16, 850), self.sources())
        self.assertEqual(problems, [])

    def test_brief_script_with_thirteen_turns_is_held(self):
        slot = {"type": "brief"}
        problems = validate_script(slot, self.result(13, 850), self.sources())
        self.assertTrue(any("se requieren al menos 14" in problem for problem in problems))

    def test_deep_script_requires_twenty_four_turns(self):
        slot = {"type": "deep"}
        problems = validate_script(slot, self.result(23, 3900), self.sources())
        self.assertTrue(any("se requieren al menos 24" in problem for problem in problems))


if __name__ == "__main__":
    unittest.main()
