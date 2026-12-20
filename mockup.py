"""
Generates a simple "what your new website could look like" preview: inline
SVG for the HTML page, and a rendered PNG (via Pillow) for download, since
wa.me click-to-chat links can only pre-fill text - there's no way to attach
an image through a URL, so the PNG has to be downloaded and attached to the
WhatsApp chat by hand after the pre-filled text message opens. One mockup
per business category (not per lead) - every lead in a category shares the
same preview. Purely illustrative, not a real design.
"""

import hashlib
import re

from PIL import Image, ImageDraw, ImageFont

# A handful of hand-picked, readable palettes to rotate through so categories
# don't all look identical; chosen by hashing the category name, not random,
# so the same category always renders the same preview.
PALETTES = [
    {"primary": "#1a56db", "accent": "#e8f0fe", "text": "#1a1a1a"},
    {"primary": "#0a7a3b", "accent": "#e6f4ea", "text": "#1a1a1a"},
    {"primary": "#b45309", "accent": "#fef3e2", "text": "#1a1a1a"},
    {"primary": "#9d174d", "accent": "#fce7f3", "text": "#1a1a1a"},
    {"primary": "#4338ca", "accent": "#eef2ff", "text": "#1a1a1a"},
    {"primary": "#0e7490", "accent": "#e0f7fa", "text": "#1a1a1a"},
]

NICHE_TAGLINES = {
    "electricians": "Licensed & Insured Electrical Services",
    "plumbing services": "24/7 Emergency Plumbing",
    "roofing companies": "Quality Roofing, Built to Last",
    "hvac companies": "Heating & Cooling Experts",
    "handyman services": "Your Trusted Local Handyman",
    "beauty salons": "Book Your Next Appointment Online",
    "barbershops": "Walk-ins Welcome, Book Online",
    "med spas": "Look and Feel Your Best",
    "dental clinics": "Caring for Your Smile",
    "gyms and fitness studios": "Join. Train. Transform.",
    "car repair garages": "Fast, Honest Auto Repair",
    "auto detailing businesses": "Showroom Shine, Every Time",
    "cleaning companies": "Spotless Homes & Offices",
    "landscaping businesses": "Outdoor Spaces, Done Right",
    "construction companies": "Building Your Vision",
    "pest control companies": "Pest-Free Guarantee",
    "moving companies": "Stress-Free Moving Day",
    "flooring companies": "Floors That Make an Impression",
    "painting contractors": "A Fresh Coat, Done Right",
}


def _palette_for(category: str) -> dict:
    idx = int(hashlib.sha1(category.encode("utf-8")).hexdigest(), 16) % len(PALETTES)
    return PALETTES[idx]


def category_mockup_svg(category: str) -> str:
    """Return a standalone <svg> markup: a simple browser-framed homepage preview."""
    category_norm = category.strip().lower()
    palette = _palette_for(category_norm)
    tagline = NICHE_TAGLINES.get(category_norm, f"Professional {category.title()} Services")
    title = category.title() if category else "Your Business"

    return f"""<svg viewBox="0 0 400 260" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Example website preview for {title}">
  <rect x="0" y="0" width="400" height="260" rx="10" fill="#ffffff" stroke="#e0e0e0"/>
  <rect x="0" y="0" width="400" height="22" rx="10" fill="#f1f3f4"/>
  <circle cx="14" cy="11" r="4" fill="#ff5f57"/>
  <circle cx="28" cy="11" r="4" fill="#febc2e"/>
  <circle cx="42" cy="11" r="4" fill="#28c840"/>
  <rect x="0" y="22" width="400" height="48" fill="{palette['primary']}"/>
  <text x="16" y="52" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700" fill="#ffffff">{title}</text>
  <rect x="300" y="38" width="86" height="18" rx="4" fill="#ffffff" fill-opacity="0.25"/>
  <text x="313" y="51" font-family="Segoe UI, Arial, sans-serif" font-size="10" fill="#ffffff">Contact Us</text>
  <rect x="0" y="70" width="400" height="80" fill="{palette['accent']}"/>
  <text x="16" y="100" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="600" fill="{palette['text']}">{tagline}</text>
  <rect x="16" y="112" width="110" height="24" rx="5" fill="{palette['primary']}"/>
  <text x="34" y="128" font-family="Segoe UI, Arial, sans-serif" font-size="10" fill="#ffffff">Book Now / Call</text>
  <rect x="16" y="162" width="110" height="70" rx="6" fill="#f4f6f8" stroke="#e0e0e0"/>
  <rect x="145" y="162" width="110" height="70" rx="6" fill="#f4f6f8" stroke="#e0e0e0"/>
  <rect x="274" y="162" width="110" height="70" rx="6" fill="#f4f6f8" stroke="#e0e0e0"/>
  <text x="26" y="200" font-family="Segoe UI, Arial, sans-serif" font-size="9" fill="#888">Services</text>
  <text x="155" y="200" font-family="Segoe UI, Arial, sans-serif" font-size="9" fill="#888">Gallery</text>
  <text x="284" y="200" font-family="Segoe UI, Arial, sans-serif" font-size="9" fill="#888">Reviews</text>
</svg>"""


def category_slug(category: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", category.strip().lower()).strip("_")
    return slug or "general"


def _hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = ["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def category_mockup_image(category: str, scale: int = 2) -> Image.Image:
    """Render a simple browser-framed homepage preview as a real raster image
    (PNG), scaled up 2x from the HTML preview's 400x260 for a crisp download."""
    category_norm = category.strip().lower()
    palette = _palette_for(category_norm)
    tagline = NICHE_TAGLINES.get(category_norm, f"Professional {category.title()} Services")
    title = category.title() if category else "Your Business"

    w, h = 400 * scale, 260 * scale
    img = Image.new("RGB", (w, h), "#ffffff")
    draw = ImageDraw.Draw(img)

    primary = _hex_to_rgb(palette["primary"])
    accent = _hex_to_rgb(palette["accent"])

    draw.rectangle([0, 0, w, 22 * scale], fill="#f1f3f4")
    for i, dot_color in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        cx = (14 + i * 14) * scale
        r = 4 * scale
        draw.ellipse([cx - r, 11 * scale - r, cx + r, 11 * scale + r], fill=dot_color)

    draw.rectangle([0, 22 * scale, w, 70 * scale], fill=primary)
    draw.text((16 * scale, 32 * scale), title, font=_font(16 * scale, bold=True), fill="#ffffff")
    draw.rounded_rectangle(
        [300 * scale, 38 * scale, 386 * scale, 56 * scale], radius=4 * scale, fill="#5b84e0",
    )
    draw.text((313 * scale, 44 * scale), "Contact Us", font=_font(10 * scale), fill="#ffffff")

    draw.rectangle([0, 70 * scale, w, 150 * scale], fill=accent)
    draw.text((16 * scale, 92 * scale), tagline, font=_font(13 * scale, bold=True), fill="#1a1a1a")
    draw.rounded_rectangle([16 * scale, 112 * scale, 126 * scale, 136 * scale], radius=5 * scale, fill=primary)
    draw.text((34 * scale, 118 * scale), "Book Now / Call", font=_font(10 * scale), fill="#ffffff")

    for x in (16, 145, 274):
        draw.rounded_rectangle(
            [x * scale, 162 * scale, (x + 110) * scale, 232 * scale],
            radius=6 * scale, fill="#f4f6f8", outline="#e0e0e0", width=max(1, scale // 2),
        )
    for x, label in ((26, "Services"), (155, "Gallery"), (284, "Reviews")):
        draw.text((x * scale, 196 * scale), label, font=_font(9 * scale), fill="#888888")

    draw.rectangle([0, 0, w - 1, h - 1], outline="#e0e0e0", width=max(1, scale // 2))
    return img


def save_category_mockup(category: str, path: str) -> None:
    category_mockup_image(category).save(path, format="PNG")
