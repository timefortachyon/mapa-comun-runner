#!/usr/bin/env python3
"""Combine one-country Gemma draft files into a balanced six-country batch."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_COUNTRIES = {"MX", "CO", "AR", "BR", "CL", "PE"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=Path("country-drafts"))
    parser.add_argument("--output", type=Path, default=Path("generated-episodes.json"))
    args = parser.parse_args()

    by_id: dict[str, dict] = {}
    found_countries: set[str] = set()
    files = sorted(args.input_dir.glob("episodes-*.json"))
    if len(files) != len(EXPECTED_COUNTRIES):
        raise SystemExit(
            f"Expected exactly six country files; found {len(files)} in {args.input_dir}."
        )

    for path in files:
        expected_code = path.stem.removeprefix("episodes-").upper()
        if expected_code not in EXPECTED_COUNTRIES:
            raise SystemExit(f"Unexpected country file name: {path.name}")
        if expected_code in found_countries:
            raise SystemExit(f"Duplicate country draft file: {expected_code}")

        payload = json.loads(path.read_text(encoding="utf-8"))
        episodes = payload.get("episodes", [])
        if not episodes:
            raise SystemExit(f"{path.name} contains no episodes.")

        for episode in episodes:
            ident = str(episode.get("id") or "")
            country = str(episode.get("countryCode") or "").upper()
            if not ident or country != expected_code:
                raise SystemExit(
                    f"{path.name}: every episode must have a stable ID and "
                    f"countryCode={expected_code}."
                )
            if ident in by_id:
                raise SystemExit(f"Duplicate episode ID: {ident}")
            by_id[ident] = episode

        found_countries.add(expected_code)

    missing = sorted(EXPECTED_COUNTRIES - found_countries)
    if missing:
        raise SystemExit("Missing country outputs: " + ", ".join(missing))

    episodes = sorted(
        by_id.values(),
        key=lambda ep: (
            str(ep.get("date", "")),
            str(ep.get("countryCode", "")),
            str(ep.get("type", "")),
        ),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "generatedAt": datetime.now(timezone.utc).isoformat(),
                "episodes": episodes,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"Combined {len(episodes)} episode drafts from {len(found_countries)} countries.")


if __name__ == "__main__":
    main()
