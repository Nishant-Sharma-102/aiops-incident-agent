"""
Yelp Fusion API integration (secondary cross-check source, US/CA/EU coverage
varies by Yelp's market presence — not all target countries have Yelp data).

Used to:
  1. Corroborate that a business is genuine/operating.
  2. Pick up a phone number and category if Google Places missed it.
  3. Double-check website absence (Yelp business pages sometimes list a
     "Business website" field separately from Yelp's own page URL).

Requires: YELP_API_KEY (Fusion API).
Docs: https://docs.developer.yelp.com/reference/v3_business_search
"""

import time
import requests

from config import YELP_API_KEY, YELP_DELAY

SEARCH_URL = "https://api.yelp.com/v3/businesses/search"


class YelpError(RuntimeError):
    pass


def search_businesses(term: str, location: str, limit: int = 50, offset: int = 0) -> dict:
    if not YELP_API_KEY:
        raise YelpError("YELP_API_KEY is not set. Export it before running the pipeline.")

    headers = {"Authorization": f"Bearer {YELP_API_KEY}"}
    params = {"term": term, "location": location, "limit": limit, "offset": offset}

    resp = requests.get(SEARCH_URL, headers=headers, params=params, timeout=30)
    time.sleep(YELP_DELAY)
    if resp.status_code != 200:
        raise YelpError(f"Yelp API error {resp.status_code}: {resp.text}")
    return resp.json()


def normalize_business(biz: dict, country_name: str, niche_label: str) -> dict:
    location = biz.get("location", {})
    return {
        "business_name": biz.get("name", ""),
        "country": country_name,
        "city": location.get("city", ""),
        "category": niche_label,
        "address": ", ".join(filter(None, location.get("display_address", []))),
        "phone": biz.get("phone", ""),
        "yelp_id": biz.get("id", ""),
        "yelp_url": biz.get("url", ""),
        "is_closed": biz.get("is_closed", False),
    }
