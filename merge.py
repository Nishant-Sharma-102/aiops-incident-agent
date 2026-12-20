"""
Merges records from Google Places, Yelp, and Meta Ad Library into a single
lead per business, and deduplicates across sources/categories.

Matching key: normalized business name + city (phone number as tiebreaker
when available). This is a heuristic, not a guarantee — fuzzy near-duplicates
should be spot-checked manually before final send.
"""

import re


def _normalize(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9 ]", "", name)
    name = re.sub(r"\s+", " ", name)
    return name


def dedupe_key(business_name: str, city: str) -> str:
    return f"{_normalize(business_name)}|{_normalize(city)}"


def merge_leads(google_leads: list[dict], yelp_leads: list[dict]) -> dict[str, dict]:
    """
    Combine Google Places leads (primary) with Yelp leads (corroboration).
    Returns a dict keyed by dedupe_key -> merged lead record.
    """
    merged: dict[str, dict] = {}

    for lead in google_leads:
        key = dedupe_key(lead["business_name"], lead["city"])
        if key not in merged:
            merged[key] = dict(lead)
        else:
            merged[key].setdefault("phone", lead.get("phone", ""))

    for lead in yelp_leads:
        key = dedupe_key(lead["business_name"], lead["city"])
        if key in merged:
            existing = merged[key]
            existing["yelp_id"] = lead.get("yelp_id", "")
            existing["yelp_url"] = lead.get("yelp_url", "")
            existing["yelp_is_closed"] = lead.get("is_closed", False)
            if not existing.get("phone"):
                existing["phone"] = lead.get("phone", "")
        else:
            # Yelp-only lead: no Google Places corroboration yet, mark for
            # manual website verification since we lack the websiteUri signal.
            new_lead = dict(lead)
            new_lead["has_official_website"] = None  # unknown, needs manual check
            new_lead["google_website_uri"] = ""
            merged[key] = new_lead

    return merged


def attach_ad_evidence(merged: dict[str, dict], ads_by_search_term: dict[str, list[dict]]) -> None:
    """
    Mutates `merged` in place, attaching Meta Ad Library evidence to any
    lead whose business name matches an ad's page_name (normalized match).
    Leads with no matching ad simply keep active_ads=False.
    """
    name_index: dict[str, str] = {}
    for key, lead in merged.items():
        name_index[_normalize(lead["business_name"])] = key

    for ads in ads_by_search_term.values():
        for ad in ads:
            page_name_norm = _normalize(ad.get("page_name", ""))
            key = name_index.get(page_name_norm)
            if key:
                lead = merged[key]
                lead.setdefault("ads", []).append(ad)
