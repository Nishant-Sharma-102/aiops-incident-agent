"""
Orchestrates the full pipeline, country by country, niche by niche:

  1. Google Places text search  -> primary website-absence signal
  2. Yelp Fusion search         -> corroboration (where Yelp has coverage)
  3. Meta Ad Library search     -> active-ads evidence
  4. Merge + dedupe
  5. Score
  6. Export to xlsx/csv/md

Run:
    python main.py

Requires GOOGLE_PLACES_API_KEY at minimum. YELP_API_KEY and META_ACCESS_TOKEN
are optional but recommended — without them, corroboration/ad evidence is
simply skipped for that stage (the pipeline degrades gracefully and logs it).

This script makes REAL network calls and costs API quota. Start with
`--countries "United States" --niches "Restaurants" --max-per-niche 5`
to do a small smoke test before running the full sweep.
"""

import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone

from config import TARGET_COUNTRIES, TARGET_NICHES, CACHE_DIR, OUTPUT_DIR
from sources import google_places, yelp, meta_ads
from merge import merge_leads, attach_ad_evidence
from export import export_all

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("leadgen")


class _IssueCounter(logging.Handler):
    """AIOps observability: counts warnings/errors raised anywhere in the run."""

    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.warnings = 0
        self.errors = 0

    def emit(self, record):
        if record.levelno >= logging.ERROR:
            self.errors += 1
        else:
            self.warnings += 1


def write_run_metrics(path: str, **metrics) -> None:
    """Write a machine-readable run summary that monitoring/alerting can consume."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)


def _cache_path(name: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, name)


def fetch_google_leads(country: dict, niche: dict, max_results: int) -> list[dict]:
    query = f"{niche['keywords'][0]} in {country['name']}"
    leads: list[dict] = []
    page_token = None
    try:
        while len(leads) < max_results:
            data = google_places.search_businesses(query, country["iso2"], page_token)
            places = data.get("places", [])
            for place in places:
                leads.append(google_places.normalize_place(place, country["name"], niche["label"]))
                if len(leads) >= max_results:
                    break
            page_token = data.get("nextPageToken")
            if not page_token:
                break
    except google_places.GooglePlacesError as e:
        log.warning("Google Places failed for %s / %s: %s", country["name"], niche["label"], e)
    return leads


def fetch_yelp_leads(country: dict, niche: dict, max_results: int) -> list[dict]:
    leads: list[dict] = []
    try:
        data = yelp.search_businesses(niche["keywords"][0], country["name"], limit=min(max_results, 50))
        for biz in data.get("businesses", []):
            leads.append(yelp.normalize_business(biz, country["name"], niche["label"]))
    except yelp.YelpError as e:
        log.warning("Yelp search skipped for %s / %s: %s", country["name"], niche["label"], e)
    return leads


def fetch_ad_evidence(country: dict, niche: dict) -> list[dict]:
    try:
        data = meta_ads.search_ads(niche["keywords"][0], country["iso2"])
        return data.get("data", [])
    except meta_ads.MetaAdsError as e:
        log.warning("Meta Ad Library search skipped for %s / %s: %s", country["name"], niche["label"], e)
        return []


def run(countries: list[dict], niches: list[dict], max_per_niche: int) -> list[dict]:
    all_merged: dict[str, dict] = {}

    for country in countries:
        log.info("=== Country: %s ===", country["name"])
        for niche in niches:
            log.info("-- Niche: %s", niche["label"])

            google_leads = fetch_google_leads(country, niche, max_per_niche)
            yelp_leads = fetch_yelp_leads(country, niche, max_per_niche)
            merged = merge_leads(google_leads, yelp_leads)

            ads = fetch_ad_evidence(country, niche)
            attach_ad_evidence(merged, {niche["label"]: ads})

            country_key = country["name"].replace(" ", "_").replace(",", "")
            for key, lead in merged.items():
                all_merged[f"{country_key}|{key}"] = lead

            cache_file = _cache_path(f"{country_key}_{niche['label'].replace(' ', '_')}.json")
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(list(merged.values()), f, indent=2)

    return list(all_merged.values())


def main():
    parser = argparse.ArgumentParser(description="International no-website lead generation pipeline")
    parser.add_argument("--countries", nargs="*", help="Subset of country names to run (default: all)")
    parser.add_argument("--niches", nargs="*", help="Subset of niche labels to run (default: all)")
    parser.add_argument("--max-per-niche", type=int, default=20, help="Max businesses per country/niche pair")
    args = parser.parse_args()

    countries = TARGET_COUNTRIES
    if args.countries:
        countries = [c for c in TARGET_COUNTRIES if c["name"] in args.countries]

    niches = TARGET_NICHES
    if args.niches:
        niches = [n for n in TARGET_NICHES if n["label"] in args.niches]

    counter = _IssueCounter()
    logging.getLogger().addHandler(counter)
    started = time.time()

    all_leads = run(countries, niches, args.max_per_niche)
    log.info("Collected %d merged leads total. Exporting...", len(all_leads))
    export_all(all_leads)

    write_run_metrics(
        os.path.join(OUTPUT_DIR, "run_metrics.json"),
        finished_at=datetime.now(timezone.utc).isoformat(),
        duration_seconds=round(time.time() - started, 1),
        countries=len(countries),
        niches=len(niches),
        leads_collected=len(all_leads),
        warnings=counter.warnings,
        errors=counter.errors,
        status="degraded" if counter.warnings or counter.errors else "ok",
    )
    log.info("Done. See the output/ directory (run_metrics.json has the run summary).")


if __name__ == "__main__":
    main()
