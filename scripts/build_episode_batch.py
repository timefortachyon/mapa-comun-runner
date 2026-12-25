#!/usr/bin/env python3
"""Create the balanced, deterministic MAPA COMÚN episode batch for one local date."""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TIMEZONE = ZoneInfo("America/Chicago")
COUNTRIES = [
    {"code":"MX","name":"México","researchLanguage":"es-MX","scriptLanguage":"es"},
    {"code":"CO","name":"Colombia","researchLanguage":"es-CO","scriptLanguage":"es"},
    {"code":"AR","name":"Argentina","researchLanguage":"es-AR","scriptLanguage":"es"},
    {"code":"BR","name":"Brasil","researchLanguage":"pt-BR","scriptLanguage":"es"},
    {"code":"CL","name":"Chile","researchLanguage":"es-CL","scriptLanguage":"es"},
    {"code":"PE","name":"Perú","researchLanguage":"es-PE","scriptLanguage":"es"},
]


def make_batch(day: date) -> dict:
    slots = []
    include_deep = day.weekday() in (0, 4)  # Monday and Friday
    for country in COUNTRIES:
        for episode_type in (["brief", "deep"] if include_deep else ["brief"]):
            slots.append({
                "id": f"{country['code'].lower()}-{episode_type}-{day.isoformat()}",
                "countryCode": country["code"],
                "countryName": country["name"],
                "researchLanguage": country["researchLanguage"],
                "scriptLanguage": country["scriptLanguage"],
                "type": episode_type,
                "date": day.isoformat(),
                "targetMinutes": {"brief": [6, 8], "deep": [30, 40]}[episode_type],
                "minSources": 3 if episode_type == "brief" else 4,
                "maxSources": 4 if episode_type == "brief" else 6,
                "status": "queued",
            })
    return {
        "project": "MAPA COMÚN",
        "timezone": "America/Chicago",
        "publicationDate": day.isoformat(),
        "publicationDay": day.strftime("%A"),
        "createdAt": datetime.now(TIMEZONE).isoformat(),
        "countryCount": len(COUNTRIES),
        "expectedEpisodeCount": len(slots),
        "formats": ["brief", "deep"] if include_deep else ["brief"],
        "slots": slots,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="Publication date YYYY-MM-DD; defaults to Houston local date.")
    parser.add_argument("--output", default=str(ROOT / "episode-batch.json"))
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else datetime.now(TIMEZONE).date()
    batch = make_batch(day)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(batch, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{batch['publicationDate']} ({batch['publicationDay']}): {batch['expectedEpisodeCount']} episode slots")
    for slot in batch["slots"]:
        print(f"  {slot['id']} · {slot['countryName']} · {slot['type']}")


if __name__ == "__main__":
    main()
