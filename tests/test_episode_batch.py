#!/usr/bin/env python3
"""Small deterministic tests for the MAPA COMÚN batch planner."""
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_episode_batch import make_batch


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


if __name__ == "__main__":
    unittest.main()
