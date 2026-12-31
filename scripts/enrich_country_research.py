#!/usr/bin/env python3
"""Extract balanced private source research for the MAPA COMÚN country slate."""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from googlenewsdecoder import gnewsdecoder
from trafilatura import extract

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "country-news.json"
OUTPUT = ROOT / "country-podcast-research.json"
MAX_CANDIDATES_PER_COUNTRY = 12
MAX_ARTICLES_PER_COUNTRY = 6
MAX_HTML_BYTES = 3_000_000
MAX_TEXT_CHARS = 7_000
MIN_TEXT_CHARS = 1_400
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MapaComunPrivateResearch/1.0)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "es-419,es;q=0.9,pt-BR;q=0.8,en;q=0.5",
}
BLOCKED_DOMAINS = {
    "facebook.com", "instagram.com", "x.com", "twitter.com", "tiktok.com",
    "youtube.com", "youtu.be", "reddit.com", "whatsapp.com", "telegram.org",
}


def blocked(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    return any(host == domain or host.endswith("." + domain) for domain in BLOCKED_DOMAINS)


def resolve_url(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    if host not in {"news.google.com", "www.news.google.com"}:
        return url
    result = gnewsdecoder(url, interval=0.8, timeout=20)
    if not isinstance(result, dict) or not result.get("success"):
        return None
    destination = result.get("decoded_url")
    if not isinstance(destination, str) or not destination.startswith(("https://", "http://")):
        return None
    return destination


def fetch_article(item: dict) -> dict | None:
    source_url = item.get("url", "")
    if not source_url.startswith(("https://", "http://")) or blocked(source_url):
        return None
    try:
        destination = resolve_url(source_url)
        if not destination or blocked(destination):
            return None
        request = Request(destination, headers=HEADERS)
        with urlopen(request, timeout=18) as response:
            if response.status != 200 or "html" not in response.headers.get("Content-Type", "").lower():
                return None
            final_url = response.geturl()
            if blocked(final_url):
                return None
            html = response.read(MAX_HTML_BYTES + 1)
        if len(html) > MAX_HTML_BYTES:
            html = html[:MAX_HTML_BYTES]
        text = extract(
            html.decode("utf-8", errors="replace"),
            url=final_url,
            output_format="txt",
            include_comments=False,
            include_tables=False,
            favor_precision=True,
            fast=True,
        )
        if not text:
            return None
        text = re.sub(r"\s+", " ", text).strip()
        words = len(re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñãõç]+", text, flags=re.UNICODE))
        if len(text) < MIN_TEXT_CHARS or words < 220:
            return None
        return {
            **item,
            "url": final_url,
            "articleText": text[:MAX_TEXT_CHARS],
            "articleWords": words,
            "extractedAt": datetime.now(timezone.utc).isoformat(),
        }
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        print(f"Skip {source_url}: {type(error).__name__}: {error}", file=sys.stderr)
        return None
    except Exception as error:
        print(f"Extraction failed for {source_url}: {type(error).__name__}: {error}", file=sys.stderr)
        return None


# Publisher links avoid depending on Google News redirect resolution.
FEEDS = {
    "MX": ["aristeguinoticias.com/feed/", "www.jornada.com.mx/rss/edicion.xml",
           "www.sinembargo.mx/feed", "www.elfinanciero.com.mx/arc/outboundfeeds/rss/?outputType=xml",
           "elpais.com/rss/elpais/mexico.xml", "www.eleconomista.com.mx/rss/ultimas-noticias",
           "www.informador.mx/rss/ultimas-noticias.xml", "www.24-horas.mx/feed/",
           "vanguardia.com.mx/rss.xml", "www.yucatan.com.mx/feed", "www.sdpnoticias.com/arc/outboundfeeds/rss/",
           "www.animalpolitico.com/feed", "lopezdoriga.com/feed/", "www.proceso.com.mx/rss/feed.html?r=1"],
    "CO": ["www.elespectador.com/arc/outboundfeeds/rss/", "www.eltiempo.com/rss/colombia.xml", "www.lasillavacia.com/feed/", "www.pulzo.com/rss"],
    "AR": ["www.lanacion.com.ar/arc/outboundfeeds/rss/", "www.clarin.com/rss/politica/", "www.pagina12.com.ar/rss/portada", "www.ambito.com/rss/pages/politica.xml"],
    "BR": ["g1.globo.com/rss/g1/", "agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml", "www.cnnbrasil.com.br/feed/", "www.poder360.com.br/feed/"],
    "CL": ["www.biobiochile.cl/lista/categorias/nacional/feed", "www.latercera.com/arc/outboundfeeds/rss/", "www.elmostrador.cl/feed/", "www.adnradio.cl/arc/outboundfeeds/rss/"],
    "PE": ["elcomercio.pe/arc/outboundfeeds/rss/", "gestion.pe/arc/outboundfeeds/rss/", "peru21.pe/arc/outboundfeeds/rss/", "rpp.pe/feed"]
}


def direct_feed(feed, code, name):
    from email.utils import parsedate_to_datetime
    from xml.etree import ElementTree as ET
    host = feed.split("/")[0].removeprefix("www.")
    rows = []
    try:
        with urlopen(Request("https://" + feed, headers=HEADERS), timeout=10) as response:
            root = ET.fromstring(response.read(2500000))
        for item in root.findall("./channel/item"):
            url = (item.findtext("link") or "").strip()
            domain = (urlparse(url).hostname or "").lower()
            if not url.startswith("https://") or not (domain == host or domain.endswith("." + host)):
                continue
            try:
                date = parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                continue
            if not 0 <= (datetime.now(timezone.utc) - date).total_seconds() <= 7*86400:
                continue
            title = (item.findtext("title") or "").strip()
            if title:
                rows.append(dict(countryCode=code, countryName=name, title=title, source=host,
                                 published=date.isoformat(), url=url, language="pt" if code=="BR" else "es"))
    except Exception as error:
        print(f"{host}: feed unavailable ({type(error).__name__})")
    return sorted(rows, key=lambda x: x["published"], reverse=True)[:4]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", help="Extract only one country code, e.g. MX.")
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    all_items = data.get("items", [])
    accepted: list[dict] = []
    country_results: dict[str, dict] = {}
    codes = [args.country.upper()] if args.country else ["MX", "CO", "AR", "BR", "CL", "PE"]
    if any(code not in {"MX", "CO", "AR", "BR", "CL", "PE"} for code in codes):
        raise SystemExit(f"Unknown country code: {args.country}")

    for code in codes:
        candidates = [x for x in all_items if x.get("countryCode") == code]
        candidates = candidates[:MAX_CANDIDATES_PER_COUNTRY]
        country_name = next((x.get("countryName") for x in candidates), code)
        unique_domains: set[str] = set()
        country_accepted: list[dict] = []

        with ThreadPoolExecutor(max_workers=6) as pool:
            groups = list(pool.map(lambda feed: direct_feed(feed, code, country_name), FEEDS[code]))
        direct = [group[i] for i in range(4) for group in groups if len(group)>i]
        print(f"{code}: {len(direct)} direct publisher leads across {sum(bool(g) for g in groups)} feeds")
        candidates = direct + candidates
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = [pool.submit(fetch_article, item) for item in candidates]
            for future in as_completed(futures):
                result = future.result()
                if not result:
                    continue
                domain = (urlparse(result["url"]).hostname or "").lower().removeprefix("www.")
                if domain in unique_domains:
                    continue
                unique_domains.add(domain)
                country_accepted.append(result)
                if len(country_accepted) >= MAX_ARTICLES_PER_COUNTRY:
                    for pending in futures:
                        pending.cancel()
                    break

        country_accepted.sort(key=lambda row: row.get("published") or "", reverse=True)
        accepted.extend(country_accepted)
        count = len(country_accepted)
        country_results[code] = {
            "countryName": country_name,
            "headlineCandidates": len(candidates),
            "fullTextArticles": count,
            "status": "research_ready" if count >= 3 else "insufficient_research",
        }
        print(f"{code}: extracted {count} full-text sources")

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "countries": country_results,
        "items": accepted,
        "editorialNote": (
            "Private source research. Claims must be checked against each publisher. "
            "An insufficient_research country must be held rather than padded."
        ),
    }
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(accepted)} extracted publisher articles to {args.output}")


if __name__ == "__main__":
    main()


