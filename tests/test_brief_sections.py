import unittest
from unittest.mock import patch
from scripts import generate_episode_scripts as g


def section(number):
    lines = []
    for i in range(8):
        content = " ".join(f"word{number}_{i}_{n}" for n in range(37))
        lines.append(f"{'Marina' if i % 2 == 0 else 'Diego'}: {content}")
    return {"title": "Título", "description": "Descripción", "editorial_status": "ready",
            "script": "\n".join(lines), "story_ids": [f"S{number}"], "editorial_notes": []}


class BriefSectionsTests(unittest.TestCase):
    def test_sections_join_and_pass_full_validation(self):
        slot = {"type": "brief", "countryCode": "MX", "countryName": "México", "date": "2026-12-30", "researchLanguage": "es"}
        sources = [{"url": f"https://p{i}.example", "articleText": "Evidence"} for i in range(1, 4)]
        with patch.object(g, "call_gemma", side_effect=[section(i) for i in range(1, 4)]):
            result = g.draft_brief_sections(slot, sources, "http://localhost")
        self.assertEqual(result["story_ids"], ["S1", "S2", "S3"])
        self.assertEqual(g.validate_script(slot, result, sources), [])

    def test_hold_is_not_published(self):
        slot = {"type": "brief", "countryCode": "MX", "countryName": "México", "date": "2026-12-30", "researchLanguage": "es"}
        with patch.object(g, "call_gemma", return_value={"editorial_status": "hold"}):
            self.assertEqual(g.draft_brief_sections(slot, [{"url": "https://x"}] * 3, "http://localhost")["editorial_status"], "hold")

    def test_previous_dialogue_is_not_given_as_a_copyable_example(self):
        slot = {"type": "brief", "countryCode": "MX", "countryName": "México", "date": "2026-12-30", "researchLanguage": "es"}
        sources = [{"url": f"https://p{i}.example", "articleText": "Evidence"} for i in range(1, 4)]
        prompts = []
        def generate(prompt, *args):
            prompts.append(prompt)
            return section(len(prompts))
        with patch.object(g, "call_gemma", side_effect=generate):
            g.draft_brief_sections(slot, sources, "http://localhost")
        self.assertNotIn('word1_7_36', prompts[1])
        self.assertIn('Temas ya tratados', prompts[1])
