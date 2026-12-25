#!/usr/bin/env python3
"""Fail a release batch unless every planned country/format slot is present and valid."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=Path, default=ROOT / "episode-batch.json")
    parser.add_argument("--input", type=Path, default=ROOT / "generated-episodes.json")
    args = parser.parse_args()

    batch = json.loads(args.batch.read_text(encoding="utf-8"))
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    slots = {slot["id"]: slot for slot in batch.get("slots", [])}
    episodes = payload.get("episodes", [])
    by_id = {str(ep.get("id")): ep for ep in episodes}

    errors = []
    if len(episodes) != batch.get("expectedEpisodeCount"):
        errors.append(
            f"Expected {batch.get('expectedEpisodeCount')} episodes; received {len(episodes)}."
        )
    if len(by_id) != len(episodes):
        errors.append("Duplicate episode IDs were found.")
    if set(by_id) != set(slots):
        missing = sorted(set(slots) - set(by_id))
        extra = sorted(set(by_id) - set(slots))
        if missing:
            errors.append("Missing planned slots: " + ", ".join(missing))
        if extra:
            errors.append("Unexpected slots: " + ", ".join(extra))

    for ident, ep in by_id.items():
        slot = slots.get(ident)
        if not slot:
            continue
        if ep.get("countryCode") != slot.get("countryCode"):
            errors.append(f"{ident}: countryCode does not match the batch manifest.")
        if ep.get("type") != slot.get("type") or ep.get("date") != slot.get("date"):
            errors.append(f"{ident}: format or date does not match the batch manifest.")
        if ep.get("editorialStatus") != "draft_passed_automated_checks":
            errors.append(f"{ident}: episode is not marked as passing automated checks.")
        if len(ep.get("sources", [])) < slot.get("minSources", 1):
            errors.append(f"{ident}: source list is below the minimum.")
        if not ep.get("title") or not ep.get("description") or not ep.get("script"):
            errors.append(f"{ident}: title, description, and script are required.")

    for code in {slot["countryCode"] for slot in slots.values()}:
        country_slots = [slot for slot in slots.values() if slot["countryCode"] == code]
        country_episodes = [ep for ep in episodes if ep.get("countryCode") == code]
        if len(country_episodes) != len(country_slots):
            errors.append(f"{code}: country has a different episode count from the plan.")

    if errors:
        print("BATCH HELD:")
        for error in errors:
            print(" - " + error)
        raise SystemExit(1)

    print(
        f"Balanced batch passed: {len(episodes)} episodes across "
        f"{batch['countryCount']} countries for {batch['publicationDate']}."
    )


if __name__ == "__main__":
    main()
