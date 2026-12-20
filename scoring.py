"""
Lead quality scoring, per the spec:

  - No official website, verified:        30 points
  - Currently running Meta ads:            25 points
  - Verified public phone number:          15 points
  - Active Instagram or Facebook page:     10 points
  - Genuine and operating business:        10 points
  - Strong potential need for a website:   10 points

A lead is only written to verified_leads.csv if website absence has been
positively confirmed (has_official_website is False, not None/unknown).
Anything with has_official_website is None/unknown goes to unverified_leads.csv
regardless of score.
"""

from config import SCORE_WEIGHTS
from sources.meta_ads import is_currently_active

NEEDS_WEBSITE_NICHES = {
    "Restaurants", "Cafes", "General stores", "Roofing companies",
    "Plumbing services", "HVAC companies", "Cleaning companies",
    "Landscaping businesses", "Construction companies", "Electricians",
    "Car repair garages", "Auto detailing businesses", "Beauty salons",
    "Barbershops", "Med spas", "Dental clinics", "Gyms and fitness studios",
    "Pest control companies", "Moving companies", "Flooring companies",
    "Painting contractors", "Handyman services",
}


def score_lead(lead: dict) -> int:
    score = 0

    if lead.get("has_official_website") is False:
        score += SCORE_WEIGHTS["no_website_verified"]

    ads = lead.get("ads", [])
    if any(is_currently_active(ad) for ad in ads):
        score += SCORE_WEIGHTS["active_meta_ads"]

    if lead.get("phone"):
        score += SCORE_WEIGHTS["verified_phone"]

    if lead.get("facebook_page") or lead.get("instagram_profile"):
        score += SCORE_WEIGHTS["active_social_profile"]

    # "Genuine and operating business" — corroborated by Google business_status
    # ACTIVE/OPERATIONAL and/or Yelp not marked closed.
    status = lead.get("business_status", "")
    yelp_closed = lead.get("yelp_is_closed", False)
    if status in ("OPERATIONAL",) or (lead.get("yelp_id") and not yelp_closed):
        score += SCORE_WEIGHTS["genuine_operating_business"]

    if lead.get("category") in NEEDS_WEBSITE_NICHES:
        score += SCORE_WEIGHTS["strong_website_need"]

    return score


def verification_status(lead: dict) -> str:
    """Returns 'verified' or 'unverified' based on website-absence confidence."""
    if lead.get("has_official_website") is False:
        return "verified"
    return "unverified"
