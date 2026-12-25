#!/usr/bin/env python3
"""Build private, country-tagged RSS research input for MAPA COMÚN.

This file is an editorial discovery pipeline, not a public-facing news feed.
Headlines are leads only; scripts must use verified publisher reporting.
"""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import argparse
import json
import re
import sys

OUTPUT = "country-news.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MapaComunResearch/1.0)"}
BASE = "https://news.google.com/rss/search?q={query}&hl={hl}&gl={gl}&ceid={ceid}"
MAX_ITEMS_PER_COUNTRY = 24

COUNTRIES = [
    {
        "code": "MX", "name": "México", "language": "es-MX",
        "hl": "es-419", "gl": "MX", "ceid": "MX:es-419",
        "queries": [
            ("Nacional", "noticias México gobierno estados"),
            ("Política y economía", "México política economía Congreso finanzas"),
            ("Sociedad y cultura", "México sociedad educación cultura ciencia"),
        ],
    },
    {
        "code": "CO", "name": "Colombia", "language": "es-CO",
        "hl": "es-419", "gl": "CO", "ceid": "CO:es-419",
        "queries": [
            ("Nacional", "noticias Colombia gobierno regiones"),
            ("Política y economía", "Colombia política economía Congreso"),
            ("Sociedad y cultura", "Colombia sociedad educación cultura ciencia"),
        ],
    },
    {
        "code": "AR", "name": "Argentina", "language": "es-AR",
        "hl": "es-419", "gl": "AR", "ceid": "AR:es-419",
        "queries": [
            ("Nacional", "noticias Argentina gobierno provincias"),
            ("Política y economía", "Argentina política economía Congreso"),
            ("Sociedad y cultura", "Argentina sociedad educación cultura ciencia"),
        ],
    },
    {
        "code": "BR", "name": "Brasil", "language": "pt-BR",
        "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-BR",
        "queries": [
            ("Nacional", "notícias Brasil governo estados"),
            ("Política y economía", "Brasil política economia Congresso"),
            ("Sociedad y cultura", "Brasil sociedade educação cultura ciência"),
        ],
    },
    {
        "code": "CL", "name": "Chile", "language": "es-CL",
        "hl": "es-419", "gl": "CL", "ceid": "CL:es-419",
        "queries": [
            ("Nacional", "noticias Chile gobierno regiones"),
            ("Política y economía", "Chile política economía Congreso"),
            ("Sociedad y cultura", "Chile sociedad educación cultura ciencia"),
        ],
    },
    {
        "code": "PE", "name": "Perú", "language": "es-PE",
        "hl": "es-419", "gl": "PE", "ceid": "PE:es-419",
        "queries": [
            ("Nacional", "noticias Perú gobierno regiones"),
            ("Política y economía", "Perú política economía Congreso"),
            ("Sociedad y cultura", "Perú sociedad educación cultura ciencia"),
        ],
    },
]


def clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", unescape(value or "")).strip()


def parse_feed(country: dict, category: str, query: str) -> list[dict]:
    url = BASE.format(
        query=quote(query + " when:7d"),
        hl=country["hl"],
        gl=country["gl"],
        ceid=country["ceid"],
    )
    request = Request(url, headers=HEADERS)
    with urlopen(request, timeout=25) as response:
        root = ET.fromstring(response.read())

    rows = []
    for item in root.findall("./channel/item"):
        raw_title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        date_text = clean(item.findtext("pubDate"))
        description = clean(re.sub(r"<[^>]*>", " ", item.findtext("description") or ""))[:360]
        if not raw_title or not link:
            continue
        title, source = raw_title, ""
        if " - " in raw_title:
            title, source = raw_title.rsplit(" - ", 1)
        try:
            published = parsedate_to_datetime(date_text).astimezone(timezone.utc).isoformat()
        except Exception:
            published = ""
        rows.append({
            "countryCode": country["code"],
            "countryName": country["name"],
            "language": country["language"],
            "category": category,
            "title": title,
            "source": source,
            "url": link,
            "published": published,
            "snippet": description,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", help="Collect only one country code, e.g. MX.")
    parser.add_argument("--output", default=OUTPUT)
    args = parser.parse_args()
    selected = [c for c in COUNTRIES if not args.country or c["code"] == args.country.upper()]
    if not selected:
        raise SystemExit(f"Unknown country code: {args.country}")

    all_items: list[dict] = []
    coverage: dict[str, dict] = {}

    for country in selected:
        found: dict[str, dict] = {}
        for category, query in country["queries"]:
            try:
                for item in parse_feed(country, category, query):
                    found.setdefault(item["url"], item)
            except Exception as error:
                print(
                    f"Feed failed for {country['code']} / {category}: "
                    f"{type(error).__name__}: {error}",
                    file=sys.stderr,
                )
        items = sorted(
            found.values(),
            key=lambda row: row.get("published") or "",
            reverse=True,
        )[:MAX_ITEMS_PER_COUNTRY]
        all_items.extend(items)
        coverage[country["code"]] = {
            "countryName": country["name"],
            "language": country["language"],
            "headlineCount": len(items),
            "status": "discovery_ready" if items else "no_feed_results",
        }
        print(f"{country['code']}: discovered {len(items)} distinct RSS items")

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "countryCount": len(selected),
        "countries": coverage,
        "items": all_items,
        "editorialNote": (
            "Private research input only. RSS headlines are discovery leads, "
            "not verified facts or publishable episode copy."
        ),
    }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    print(f"Wrote {len(all_items)} private country-tagged research leads to {args.output}")


if __name__ == "__main__":
    main()
