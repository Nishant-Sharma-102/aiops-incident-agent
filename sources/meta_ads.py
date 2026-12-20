"""
Meta Ad Library API integration — used to find businesses currently running
active Facebook/Instagram ads, which is a strong buying signal (they're
spending money to market online but have no website to send traffic to).

Requires: META_ACCESS_TOKEN belonging to an app/user with the Ad Library
API's "ads_read" permission, and ID-verification completed (Meta requires
verified identity for EU political/social ads, but commercial ad search
across all categories also requires an authenticated token).

Docs: https://www.facebook.com/ads/library/api
Note: the Ad Library API only covers ads in the "Housing, Employment or
Credit" and "Social Issues, Elections or Politics" categories for some
regions without extra verification; for general commercial ads use the
`ad_type=ALL` param with a verified token, coverage still varies by country.
"""

import time
import requests

from config import META_ACCESS_TOKEN, META_ADS_DELAY

GRAPH_URL = "https://graph.facebook.com/v19.0/ads_archive"


class MetaAdsError(RuntimeError):
    pass


def search_ads(search_terms: str, country_iso2: str, limit: int = 50) -> dict:
    """
    Search the Ad Library for ads matching `search_terms` currently
    reachable in `country_iso2`. Returns raw JSON; caller should check
    `ad_delivery_start_time` / absence of `ad_delivery_stop_time` to infer
    "currently active" status, and must not claim an ad is active without
    this evidence.
    """
    if not META_ACCESS_TOKEN:
        raise MetaAdsError("META_ACCESS_TOKEN is not set. Export it before running the pipeline.")

    params = {
        "access_token": META_ACCESS_TOKEN,
        "search_terms": search_terms,
        "ad_reached_countries": f'["{country_iso2}"]',
        "ad_active_status": "ACTIVE",
        "ad_type": "ALL",
        "limit": limit,
        "fields": ",".join([
            "id",
            "page_name",
            "page_id",
            "ad_delivery_start_time",
            "ad_delivery_stop_time",
            "ad_creative_link_captions",
            "ad_snapshot_url",
        ]),
    }

    resp = requests.get(GRAPH_URL, params=params, timeout=30)
    time.sleep(META_ADS_DELAY)
    if resp.status_code != 200:
        raise MetaAdsError(f"Meta Ad Library API error {resp.status_code}: {resp.text}")
    return resp.json()


def is_currently_active(ad: dict) -> bool:
    """An ad is currently active only if it has a start date and no stop date."""
    return bool(ad.get("ad_delivery_start_time")) and not ad.get("ad_delivery_stop_time")


def ad_library_link(ad_id: str) -> str:
    return f"https://www.facebook.com/ads/library/?id={ad_id}"
