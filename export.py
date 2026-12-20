"""
Writes the final deliverables:
  - output/international_website_clients.xlsx  (all leads, one sheet per country)
  - output/verified_leads.csv
  - output/unverified_leads.csv
  - output/international_lead_report.md
"""

import csv
import os
import re
from collections import defaultdict
from urllib.parse import quote

import pandas as pd

from config import (
    OUTPUT_DIR,
    LEAD_SCORE_THRESHOLD,
    WHATSAPP_PITCH_TEMPLATES,
    WHATSAPP_PROS_TEXT,
    NICHE_PITCH_HOOKS,
    DEFAULT_PITCH_HOOK,
    PITCH_LANGUAGE_BY_COUNTRY,
    PITCH_PACKS,
)
from scoring import score_lead, verification_status
from sources.meta_ads import is_currently_active, ad_library_link
from mockup import category_mockup_svg, category_slug, save_category_mockup

COLUMNS = [
    "ID", "Business Name", "Country", "City", "Category", "Facebook", "Instagram",
    "Phone", "WhatsApp", "Email", "Active Ads", "Ad Library Link",
    "Website Status", "Verification Evidence", "Lead Score",
]


def _whatsapp_pitch_link(lead: dict) -> str:
    """
    Build a WhatsApp click-to-chat link (https://wa.me/<phone>?text=<pitch>)
    pre-filled with a pitch message, from the phone number we already have.
    Generated for every lead that has a phone number - the pitch message
    varies by website status (no website / unknown / already has one).
    Leads with no phone number can't get a link (nothing to build it from).
    """
    phone_digits = re.sub(r"\D", "", lead.get("phone", ""))
    if not phone_digits:
        return ""

    has_website = lead.get("has_official_website")
    if has_website is False:
        template_key = "no_website"
    elif has_website is True:
        template_key = "has_website"
    else:
        template_key = "unknown"

    category = lead.get("category", "your business").lower()
    lang = PITCH_LANGUAGE_BY_COUNTRY.get(lead.get("country", ""))
    if lang in PITCH_PACKS and template_key in PITCH_PACKS[lang][0]:
        templates, cats, hooks, def_cat, def_hook = PITCH_PACKS[lang]
        message = templates[template_key].format(
            business_name=lead.get("business_name", ""),
            category=cats.get(category, def_cat),
            hook=hooks.get(category, def_hook),
        )
        return f"https://wa.me/{phone_digits}?text={quote(message)}"
    hook = NICHE_PITCH_HOOKS.get(category, DEFAULT_PITCH_HOOK)
    message = WHATSAPP_PITCH_TEMPLATES[template_key].format(
        business_name=lead.get("business_name", "there"),
        category=category,
        hook=hook,
        pros=WHATSAPP_PROS_TEXT,
    )
    return f"https://wa.me/{phone_digits}?text={quote(message)}"


def _row_from_lead(idx: int, lead: dict) -> dict:
    ads = lead.get("ads", [])
    active_ads = [a for a in ads if is_currently_active(a)]

    if lead.get("has_official_website") is False:
        website_status = "No official website (verified)"
        evidence = lead.get("verification_evidence", "Google Places websiteUri field empty/absent")
    elif lead.get("has_official_website") is True:
        website_status = "Has official website"
        evidence = f"Website found: {lead.get('google_website_uri', '')}"
    else:
        website_status = "Unknown / needs manual check"
        evidence = "No Google Places corroboration; website presence not confirmed"

    return {
        "ID": idx,
        "Business Name": lead.get("business_name", ""),
        "Country": lead.get("country", ""),
        "City": lead.get("city", ""),
        "Category": lead.get("category", ""),
        "Facebook": lead.get("facebook_page", ""),
        "Instagram": lead.get("instagram_profile", ""),
        "Phone": lead.get("phone", ""),
        "WhatsApp": _whatsapp_pitch_link(lead),
        "Email": lead.get("email", ""),
        "Active Ads": "Yes" if active_ads else "No",
        "Ad Library Link": ad_library_link(active_ads[0]["id"]) if active_ads else "",
        "Website Status": website_status,
        "Verification Evidence": evidence,
        "Lead Score": score_lead(lead),
    }


def build_rows(all_leads: list[dict]) -> list[dict]:
    rows = []
    for i, lead in enumerate(all_leads, start=1):
        rows.append(_row_from_lead(i, lead))
    return rows


def write_excel(rows: list[dict], path: str) -> None:
    df = pd.DataFrame(rows, columns=COLUMNS)
    by_country = defaultdict(list)
    for row in rows:
        by_country[row["Country"]].append(row)

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="All Leads", index=False)
        for country, country_rows in sorted(by_country.items()):
            sheet_name = country[:31]  # Excel sheet name limit
            pd.DataFrame(country_rows, columns=COLUMNS).to_excel(
                writer, sheet_name=sheet_name, index=False
            )


def write_csvs(rows: list[dict], verified_path: str, unverified_path: str) -> None:
    verified = [r for r in rows if r["Website Status"] == "No official website (verified)"]
    unverified = [r for r in rows if r["Website Status"] != "No official website (verified)"]

    for path, data in [(verified_path, verified), (unverified_path, unverified)]:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(data)


def write_report(rows: list[dict], path: str) -> None:
    verified = [r for r in rows if r["Website Status"] == "No official website (verified)"]
    high_quality = [r for r in verified if r["Lead Score"] >= LEAD_SCORE_THRESHOLD]
    by_country = defaultdict(list)
    for r in verified:
        by_country[r["Country"]].append(r)

    lines = [
        "# International Website Clients — Lead Report",
        "",
        f"- Total leads processed: {len(rows)}",
        f"- Verified (confirmed no official website): {len(verified)}",
        f"- High-quality leads (score >= {LEAD_SCORE_THRESHOLD}): {len(high_quality)}",
        "",
        "## Leads by country",
        "",
    ]
    for country in sorted(by_country):
        country_rows = by_country[country]
        lines.append(f"### {country} ({len(country_rows)} verified leads)")
        lines.append("")
        lines.append("| Business Name | City | Category | Score | Active Ads |")
        lines.append("|---|---|---|---|---|")
        for r in sorted(country_rows, key=lambda x: -x["Lead Score"]):
            lines.append(
                f"| {r['Business Name']} | {r['City']} | {r['Category']} | "
                f"{r['Lead Score']} | {r['Active Ads']} |"
            )
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _html_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def write_whatsapp_outreach_html(rows: list[dict], path: str) -> None:
    """
    One clickable card per lead that has a WhatsApp pitch link (i.e. every
    lead without a confirmed official website). Click the button -> WhatsApp
    opens with that lead's pitch message pre-filled, ready to send.

    wa.me links can only pre-fill text - there is no way to attach an image
    through a URL, so each card also gets a "Download preview image" button
    (a real PNG next to the HTML file, one per category) to drag into the
    opened chat by hand before sending.
    """
    pitchable = [r for r in rows if r["WhatsApp"]]
    pitchable.sort(key=lambda r: -r["Lead Score"])

    mockups_dir = os.path.join(os.path.dirname(path) or ".", "mockups")
    os.makedirs(mockups_dir, exist_ok=True)
    for category in {r["Category"] for r in pitchable}:
        slug = category_slug(category)
        png_path = os.path.join(mockups_dir, f"{slug}.png")
        if not os.path.exists(png_path):
            save_category_mockup(category, png_path)

    cards = []
    for r in pitchable:
        mockup_svg = category_mockup_svg(r['Category'])
        mockup_png = f"mockups/{category_slug(r['Category'])}.png"
        cards.append(f"""
      <div class="card">
        <div class="card-header">
          <h3>{_html_escape(r['Business Name'])}</h3>
          <span class="score">{r['Lead Score']}</span>
        </div>
        <div class="meta">{_html_escape(r['Category'])} &middot; {_html_escape(r['City'])}, {_html_escape(r['Country'])}</div>
        <div class="meta">{_html_escape(r['Phone'])}</div>
        <div class="status">{_html_escape(r['Website Status'])}</div>
        <div class="mockup">
          <div class="mockup-label">Preview: what their new site could look like</div>
          {mockup_svg}
        </div>
        <a class="wa-button" href="{r['WhatsApp']}" target="_blank" rel="noopener">1. Message on WhatsApp</a>
        <a class="download-button" href="{mockup_png}" download>2. Download preview image to attach</a>
      </div>""")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>WhatsApp Outreach - {len(pitchable)} leads</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 32px; color: #1a1a1a; }}
  h1 {{ font-size: 20px; margin-bottom: 4px; }}
  .subtitle {{ color: #555; margin-bottom: 24px; font-size: 14px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }}
  .card {{ background: #fff; border: 1px solid #e0e0e0; border-radius: 10px; padding: 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }}
  .card-header {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
  .card-header h3 {{ font-size: 15px; margin: 0; line-height: 1.3; }}
  .score {{ background: #e8f0fe; color: #1a56db; font-weight: 600; font-size: 12px; padding: 2px 8px; border-radius: 999px; flex-shrink: 0; }}
  .meta {{ font-size: 13px; color: #555; margin-top: 4px; }}
  .status {{ font-size: 12px; color: #0a7a3b; margin-top: 8px; }}
  .mockup {{ margin-top: 12px; }}
  .mockup-label {{ font-size: 11px; color: #888; margin-bottom: 6px; }}
  .mockup svg {{ width: 100%; height: auto; display: block; border-radius: 6px; }}
  .wa-button {{ display: block; text-align: center; margin-top: 12px; background: #25D366; color: #fff; text-decoration: none; font-weight: 600; font-size: 13px; padding: 10px; border-radius: 8px; }}
  .wa-button:hover {{ background: #1ebe57; }}
  .download-button {{ display: block; text-align: center; margin-top: 8px; background: #eef2f6; color: #1a1a1a; text-decoration: none; font-weight: 600; font-size: 12px; padding: 8px; border-radius: 8px; border: 1px solid #d8dee4; }}
  .download-button:hover {{ background: #e2e8ee; }}
</style>
</head>
<body>
  <h1>WhatsApp Outreach</h1>
  <div class="subtitle">{len(pitchable)} leads without a confirmed website &middot; WhatsApp links can't attach images automatically, so: click "Message on WhatsApp" (pitch text pre-fills), then click "Download preview image" and drag it into that same chat before hitting send</div>
  <div class="grid">{''.join(cards)}
  </div>
</body>
</html>"""

    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def export_all(all_leads: list[dict]) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    rows = build_rows(all_leads)
    write_excel(rows, os.path.join(OUTPUT_DIR, "international_website_clients.xlsx"))
    write_csvs(
        rows,
        os.path.join(OUTPUT_DIR, "verified_leads.csv"),
        os.path.join(OUTPUT_DIR, "unverified_leads.csv"),
    )
    write_report(rows, os.path.join(OUTPUT_DIR, "international_lead_report.md"))
    write_whatsapp_outreach_html(rows, os.path.join(OUTPUT_DIR, "whatsapp_outreach.html"))
