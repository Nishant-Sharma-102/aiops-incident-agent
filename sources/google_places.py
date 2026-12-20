"""
Google Places API (New) integration.

Used as the PRIMARY source of truth for "does this business have an
official website" because Places returns a structured `websiteUri` field
populated by the business owner (via Google Business Profile), which is
far more reliable than guessing from a Google search.

Requires: GOOGLE_PLACES_API_KEY with the "Places API (New)" enabled.
Docs: https://developers.google.com/maps/documentation/places/web-service/text-search
"""

import time
import requests

from config import GOOGLE_PLACES_API_KEY, GOOGLE_PLACES_DELAY

TEXT_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"

FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.addressComponents",
    "places.websiteUri",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.businessStatus",
    "places.types",
])


class GooglePlacesError(RuntimeError):
    pass


def search_businesses(query: str, country_iso2: str, page_token: str | None = None) -> dict:
    """
    Run a Places Text Search restricted to a country.

    `query` should be something like "roofing company in Austin, Texas".
    Returns the raw JSON response (caller handles pagination via nextPageToken).
    """
    if not GOOGLE_PLACES_API_KEY:
        raise GooglePlacesError(
            "GOOGLE_PLACES_API_KEY is not set. Export it before running the pipeline."
        )

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_PLACES_API_KEY,
        "X-Goog-FieldMask": FIELD_MASK,
    }
    body = {
        "textQuery": query,
        "regionCode": country_iso2,
    }
    if page_token:
        body["pageToken"] = page_token

    resp = requests.post(TEXT_SEARCH_URL, headers=headers, json=body, timeout=30)
    time.sleep(GOOGLE_PLACES_DELAY)
    if resp.status_code != 200:
        raise GooglePlacesError(f"Places API error {resp.status_code}: {resp.text}")
    return resp.json()


def has_official_website(place: dict) -> bool:
    """
    A place has a verified official website only if Google's structured
    `websiteUri` field is present AND is not itself a social media / directory
    domain (owners sometimes paste their Facebook/Instagram link into this field).
    """
    uri = place.get("websiteUri", "")
    if not uri:
        return False
    lowered = uri.lower()
    non_website_domains = [
        "facebook.com", "instagram.com", "fb.com", "linktr.ee",
        "yelp.com", "tripadvisor.com", "foursquare.com", "wa.me",
        "whatsapp.com", "g.page", "goo.gl/maps", "maps.google.com",
    ]
    return not any(domain in lowered for domain in non_website_domains)


def normalize_place(place: dict, country_name: str, niche_label: str) -> dict:
    """Convert a raw Places result into our common lead schema (partial)."""
    display_name = place.get("displayName", {}).get("text", "")
    address = place.get("formattedAddress", "")
    city = ""
    for comp in place.get("addressComponents", []):
        if "locality" in comp.get("types", []):
            city = comp.get("longText", "")
            break

    return {
        "business_name": display_name,
        "country": country_name,
        "city": city,
        "category": niche_label,
        "address": address,
        "phone": place.get("internationalPhoneNumber") or place.get("nationalPhoneNumber", ""),
        "google_place_id": place.get("id", ""),
        "google_website_uri": place.get("websiteUri", ""),
        "has_official_website": has_official_website(place),
        "business_status": place.get("businessStatus", ""),
    }
