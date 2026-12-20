"""
Central configuration for the lead-generation pipeline.

All API keys are read from environment variables so no secrets are ever
committed to disk. Set them in your shell before running, e.g. (PowerShell):

    $env:GOOGLE_PLACES_API_KEY = "..."
    $env:YELP_API_KEY = "..."
    $env:META_ACCESS_TOKEN = "..."

Or put them in a local `.env` file (NOT committed) and load with a tool
like python-dotenv before running main.py.
"""

import os

# --- API credentials (none are hardcoded; fill via environment) ---
GOOGLE_PLACES_API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "")
YELP_API_KEY = os.environ.get("YELP_API_KEY", "")
META_ACCESS_TOKEN = os.environ.get("META_ACCESS_TOKEN", "")  # needs ads_read permission

# --- Target countries (ISO 3166-1 alpha-2 for Places/Yelp, country name for Meta Ad Library) ---
TARGET_COUNTRIES = [
    {"name": "United States", "iso2": "US"},
    {"name": "Canada", "iso2": "CA"},
    {"name": "United Kingdom", "iso2": "GB"},
    {"name": "Germany", "iso2": "DE"},
    {"name": "France", "iso2": "FR"},
    {"name": "Netherlands", "iso2": "NL"},
    {"name": "Belgium", "iso2": "BE"},
    {"name": "Switzerland", "iso2": "CH"},
    {"name": "Austria", "iso2": "AT"},
    {"name": "Sweden", "iso2": "SE"},
    {"name": "Norway", "iso2": "NO"},
    {"name": "Denmark", "iso2": "DK"},
    {"name": "Finland", "iso2": "FI"},
    {"name": "Ireland", "iso2": "IE"},
    {"name": "Spain", "iso2": "ES"},
    {"name": "Italy", "iso2": "IT"},
    {"name": "Portugal", "iso2": "PT"},
    {"name": "Poland", "iso2": "PL"},
    {"name": "Australia", "iso2": "AU"},
    {"name": "New Zealand", "iso2": "NZ"},
    {"name": "United Arab Emirates", "iso2": "AE"},
    {"name": "Sharjah, United Arab Emirates", "iso2": "AE"},
]

# --- Target business niches, mapped to Google Places "included types" / search keywords ---
TARGET_NICHES = [
    {"label": "Restaurants", "google_type": "restaurant", "keywords": ["restaurant"]},
    {"label": "Cafes", "google_type": "cafe", "keywords": ["cafe", "coffee shop"]},
    {"label": "General stores", "google_type": "convenience_store", "keywords": ["general store", "convenience store"]},
    {"label": "Roofing companies", "google_type": None, "keywords": ["roofing company", "roofer"]},
    {"label": "Plumbing services", "google_type": "plumber", "keywords": ["plumber", "plumbing service"]},
    {"label": "HVAC companies", "google_type": None, "keywords": ["hvac company", "heating and air conditioning"]},
    {"label": "Cleaning companies", "google_type": None, "keywords": ["cleaning company", "house cleaning service"]},
    {"label": "Landscaping businesses", "google_type": None, "keywords": ["landscaping company", "lawn care service"]},
    {"label": "Construction companies", "google_type": "general_contractor", "keywords": ["construction company"]},
    {"label": "Electricians", "google_type": "electrician", "keywords": ["electrician"]},
    {"label": "Car repair garages", "google_type": "car_repair", "keywords": ["car repair garage", "auto repair shop"]},
    {"label": "Auto detailing businesses", "google_type": None, "keywords": ["auto detailing"]},
    {"label": "Beauty salons", "google_type": "beauty_salon", "keywords": ["beauty salon"]},
    {"label": "Barbershops", "google_type": "hair_care", "keywords": ["barbershop"]},
    {"label": "Med spas", "google_type": None, "keywords": ["med spa", "medical spa"]},
    {"label": "Dental clinics", "google_type": "dentist", "keywords": ["dental clinic"]},
    {"label": "Gyms and fitness studios", "google_type": "gym", "keywords": ["gym", "fitness studio"]},
    {"label": "Pest control companies", "google_type": None, "keywords": ["pest control company"]},
    {"label": "Moving companies", "google_type": "moving_company", "keywords": ["moving company"]},
    {"label": "Flooring companies", "google_type": None, "keywords": ["flooring company"]},
    {"label": "Painting contractors", "google_type": None, "keywords": ["painting contractor"]},
    {"label": "Handyman services", "google_type": None, "keywords": ["handyman service"]},
]

# --- Scoring weights (must sum to 100 when all criteria are met) ---
SCORE_WEIGHTS = {
    "no_website_verified": 30,
    "active_meta_ads": 25,
    "verified_phone": 15,
    "active_social_profile": 10,
    "genuine_operating_business": 10,
    "strong_website_need": 10,
}
LEAD_SCORE_THRESHOLD = 75

# --- Paths ---
CACHE_DIR = "cache"
OUTPUT_DIR = "output"

# --- Rate limiting (seconds between calls, be polite to free/paid tiers) ---
GOOGLE_PLACES_DELAY = 2.0
YELP_DELAY = 1.0
META_ADS_DELAY = 2.0

# --- Per-niche pitch hooks: the one specific website feature/benefit each
# business type cares about most, dropped into the WhatsApp templates below
# so the pitch reads as written for that business, not a generic mail-merge.
# Keyed by TARGET_NICHES "label" (matched case-insensitively against the
# lead's category at send time; falls back to a generic hook if no match).
NICHE_PITCH_HOOKS = {
    "restaurants": "an online menu with photos, your hours, and a way for people to find and book a table",
    "cafes": "a simple online menu and an easy way for regulars and new customers to find your hours and location",
    "general stores": "your hours, location, and product highlights so customers can find you faster online",
    "roofing companies": "a project gallery and a quote-request form to win more jobs from people searching online",
    "plumbing services": "an emergency-call button and service-area page so people can reach you fast",
    "hvac companies": "an emergency-call button and a clear list of services to get more calls",
    "cleaning companies": "an online quote-request form and service list so leads can book without calling first",
    "landscaping businesses": "a project gallery and quote-request form to show off your work and win more jobs",
    "construction companies": "a project portfolio and quote-request form to win more clients online",
    "electricians": "an emergency-call button and service list to get more calls from people searching online",
    "car repair garages": "an online booking/quote-request form so customers can book a repair without calling",
    "auto detailing businesses": "an online booking system and a clear price list",
    "beauty salons": "online appointment booking and a gallery of your work",
    "barbershops": "online appointment booking and your hours/location in one place",
    "med spas": "online appointment booking and a gallery of your treatments",
    "dental clinics": "online appointment booking and clear info for new patients",
    "gyms and fitness studios": "class schedules and online membership/trial sign-up",
    "pest control companies": "an online quote-request form and service-area page",
    "moving companies": "an online quote-request form and service-area page",
    "flooring companies": "a project gallery and quote-request form",
    "painting contractors": "a before/after gallery and quote-request form",
    "handyman services": "an online booking/quote-request form so jobs come in without phone tag",
}
DEFAULT_PITCH_HOOK = "a professional, mobile-friendly website"

# --- Standard pros block, dropped into the WhatsApp pre-pitch between the
# per-niche hook and the closing question, so the message reads as a short
# value pitch rather than just an opener. Kept short on purpose - WhatsApp
# pre-filled messages get truncated/awkward past a few lines.
WHATSAPP_PROS_TEXT = (
    "Here's what's included: ✅ mobile-friendly design ✅ fast loading speed "
    "✅ shows up when people search you or find you on Google Maps "
    "✅ professional, modern look ✅ live in just a few days "
    "- and it's risk-free: you only pay once you've seen and approved the design."
)

# --- WhatsApp click-to-chat pitch templates (https://wa.me/<phone>?text=<msg>) ---
# Built only from data we already hold (business name, category, phone) - no
# scraping of FB/Instagram/WhatsApp contact details, consistent with the
# ToS-respecting approach described in the README. {hook} is the per-niche
# benefit from NICHE_PITCH_HOOKS, so the same template still reads as a
# business-specific pitch rather than a one-size-fits-all mail-merge.
WHATSAPP_PITCH_TEMPLATES = {
    # Confirmed no official website (has_official_website is False).
    # Short, pros-only: no negatives, just what the owner gets.
    "no_website": (
        "Hi {business_name}! \U0001F44B I design websites for {category} - and I'd love "
        "to build yours. Here's what you'd get:\n"
        "\u2705 {hook}\n"
        "\u2705 Mobile-friendly and fast loading\n"
        "\u2705 Found on Google and Google Maps\n"
        "\u2705 Professional design, live in just a few days\n\n"
        "I'll prepare a free mockup so you can see it first - no obligation, "
        "and you only pay if you love it. Shall I send it over? \U0001F680"
    ),
    # Unknown website status (has_official_website is None)
    "unknown": (
        "Hi {business_name}! 👋 I came across your {category} business online and "
        "wanted to reach out - a lot of {category} are losing potential "
        "customers to competitors who show up first on Google simply because "
        "they have a website. I build websites for {category} like yours with "
        "{hook}. {pros} Happy to put together a free mockup first so you can "
        "see it before deciding anything - open to a quick chat?"
    ),
    # Confirmed has an official website already (has_official_website is True)
    "has_website": (
        "Hi {business_name}! I came across your {category} business and your "
        "website - nice work. I help {category} like yours refresh and "
        "modernize their site (faster load times, mobile-friendly design, and "
        "{hook}) - would you be open to a quick chat about a free review of "
        "what's there now?"
    ),
}


# --- French pitch (used for leads whose country is in PITCH_LANGUAGE_BY_COUNTRY).
# Same short, pros-only structure as the English "no_website" template.
PITCH_LANGUAGE_BY_COUNTRY = {"France": "fr", "Portugal": "pt"}

FR_CATEGORY = {
    "restaurants": "les restaurants",
    "cafes": "les caf\u00e9s",
    "general stores": "les commerces de proximit\u00e9",
    "roofing companies": "les couvreurs",
    "plumbing services": "les plombiers",
    "hvac companies": "les entreprises de chauffage et climatisation",
    "cleaning companies": "les entreprises de nettoyage",
    "landscaping businesses": "les paysagistes",
    "construction companies": "les entreprises de construction",
    "electricians": "les \u00e9lectriciens",
    "car repair garages": "les garages automobiles",
    "auto detailing businesses": "les centres de d\u00e9tailing automobile",
    "beauty salons": "les salons de beaut\u00e9",
    "barbershops": "les barbiers",
    "med spas": "les centres de m\u00e9decine esth\u00e9tique",
    "dental clinics": "les cabinets dentaires",
    "gyms and fitness studios": "les salles de sport",
    "pest control companies": "les entreprises de d\u00e9ratisation",
    "moving companies": "les entreprises de d\u00e9m\u00e9nagement",
    "flooring companies": "les poseurs de rev\u00eatement de sol",
    "painting contractors": "les peintres en b\u00e2timent",
    "handyman services": "les services de bricolage",
}
FR_PITCH_HOOKS = {
    "restaurants": "un menu en ligne avec photos et la r\u00e9servation de table",
    "cafes": "un menu en ligne simple, vos horaires et votre adresse",
    "general stores": "vos horaires, votre adresse et vos produits phares",
    "roofing companies": "une galerie de chantiers et un formulaire de demande de devis",
    "plumbing services": "un bouton d'appel d'urgence et votre zone d'intervention",
    "hvac companies": "un bouton d'appel d'urgence et la liste claire de vos services",
    "cleaning companies": "un formulaire de devis en ligne et la liste de vos prestations",
    "landscaping businesses": "une galerie de r\u00e9alisations et un formulaire de devis",
    "construction companies": "un portfolio de projets et un formulaire de devis",
    "electricians": "un bouton d'appel d'urgence et la liste de vos services",
    "car repair garages": "une prise de rendez-vous en ligne et un formulaire de devis",
    "auto detailing businesses": "une r\u00e9servation en ligne et une grille tarifaire claire",
    "beauty salons": "la prise de rendez-vous en ligne et une galerie de vos r\u00e9alisations",
    "barbershops": "la prise de rendez-vous en ligne, vos horaires et votre adresse",
    "med spas": "la prise de rendez-vous en ligne et une galerie de vos soins",
    "dental clinics": "la prise de rendez-vous en ligne et les infos pour nouveaux patients",
    "gyms and fitness studios": "le planning des cours et l'inscription en ligne",
    "pest control companies": "un formulaire de devis en ligne et votre zone d'intervention",
    "moving companies": "un formulaire de devis en ligne et votre zone d'intervention",
    "flooring companies": "une galerie de chantiers et un formulaire de devis",
    "painting contractors": "une galerie avant/apr\u00e8s et un formulaire de devis",
    "handyman services": "un formulaire de demande en ligne pour recevoir des missions facilement",
}
FR_DEFAULT_HOOK = "un site professionnel adapt\u00e9 aux mobiles"
FR_DEFAULT_CATEGORY = "les professionnels comme vous"

WHATSAPP_PITCH_TEMPLATES_FR = {
    "no_website": (
        "Bonjour {business_name} ! \U0001F44B Je cr\u00e9e des sites web pour {category} "
        "- et j'adorerais cr\u00e9er le v\u00f4tre. Voici ce que vous obtenez :\n"
        "\u2705 {hook}\n"
        "\u2705 Design adapt\u00e9 aux mobiles et chargement rapide\n"
        "\u2705 Visible sur Google et Google Maps\n"
        "\u2705 Look professionnel, en ligne en quelques jours\n\n"
        "Je vous pr\u00e9pare une maquette gratuite pour la voir avant de d\u00e9cider - "
        "sans engagement, vous ne payez que si elle vous pla\u00eet. "
        "Je vous l'envoie ? \U0001F680"
    ),
}


# --- Portuguese (Portugal) pitch: same short, pros-only structure ---
PT_CATEGORY = {
    "restaurants": "os restaurantes",
    "cafes": "os caf\u00e9s",
    "general stores": "as lojas de bairro",
    "roofing companies": "as empresas de telhados",
    "plumbing services": "os canalizadores",
    "hvac companies": "as empresas de climatiza\u00e7\u00e3o",
    "cleaning companies": "as empresas de limpeza",
    "landscaping businesses": "as empresas de jardinagem",
    "construction companies": "as empresas de constru\u00e7\u00e3o",
    "electricians": "os eletricistas",
    "car repair garages": "as oficinas auto",
    "auto detailing businesses": "os centros de est\u00e9tica autom\u00f3vel",
    "beauty salons": "os sal\u00f5es de beleza",
    "barbershops": "as barbearias",
    "med spas": "as cl\u00ednicas de medicina est\u00e9tica",
    "dental clinics": "as cl\u00ednicas dent\u00e1rias",
    "gyms and fitness studios": "os gin\u00e1sios",
    "pest control companies": "as empresas de controlo de pragas",
    "moving companies": "as empresas de mudan\u00e7as",
    "flooring companies": "as empresas de pavimentos",
    "painting contractors": "os pintores",
    "handyman services": "os profissionais de pequenas repara\u00e7\u00f5es",
}
PT_PITCH_HOOKS = {
    "restaurants": "um menu online com fotos e reserva de mesa",
    "cafes": "um menu online simples, o seu hor\u00e1rio e a sua morada",
    "general stores": "o seu hor\u00e1rio, morada e os produtos em destaque",
    "roofing companies": "uma galeria de obras e um formul\u00e1rio de pedido de or\u00e7amento",
    "plumbing services": "um bot\u00e3o de chamada de urg\u00eancia e a sua zona de atua\u00e7\u00e3o",
    "hvac companies": "um bot\u00e3o de chamada de urg\u00eancia e a lista clara dos seus servi\u00e7os",
    "cleaning companies": "um formul\u00e1rio de or\u00e7amento online e a lista dos seus servi\u00e7os",
    "landscaping businesses": "uma galeria de trabalhos e um formul\u00e1rio de or\u00e7amento",
    "construction companies": "um portf\u00f3lio de projetos e um formul\u00e1rio de or\u00e7amento",
    "electricians": "um bot\u00e3o de chamada de urg\u00eancia e a lista dos seus servi\u00e7os",
    "car repair garages": "marca\u00e7\u00e3o online e um formul\u00e1rio de pedido de or\u00e7amento",
    "auto detailing businesses": "reserva online e uma tabela de pre\u00e7os clara",
    "beauty salons": "marca\u00e7\u00e3o online e uma galeria dos seus trabalhos",
    "barbershops": "marca\u00e7\u00e3o online, hor\u00e1rio e morada",
    "med spas": "marca\u00e7\u00e3o online e uma galeria dos seus tratamentos",
    "dental clinics": "marca\u00e7\u00e3o de consultas online e informa\u00e7\u00e3o para novos pacientes",
    "gyms and fitness studios": "hor\u00e1rio das aulas e inscri\u00e7\u00e3o online",
    "pest control companies": "um formul\u00e1rio de or\u00e7amento online e a sua zona de atua\u00e7\u00e3o",
    "moving companies": "um formul\u00e1rio de or\u00e7amento online e a sua zona de atua\u00e7\u00e3o",
    "flooring companies": "uma galeria de obras e um formul\u00e1rio de or\u00e7amento",
    "painting contractors": "uma galeria antes/depois e um formul\u00e1rio de or\u00e7amento",
    "handyman services": "um formul\u00e1rio de pedido online para receber trabalhos facilmente",
}
PT_DEFAULT_HOOK = "um site profissional adaptado a telem\u00f3vel"
PT_DEFAULT_CATEGORY = "os profissionais como o senhor"
WHATSAPP_PITCH_TEMPLATES_PT = {
    "no_website": (
        "Ol\u00e1 {business_name}! \U0001F44B Crio sites para {category} - e adorava "
        "criar o seu. Eis o que recebe:\n"
        "\u2705 {hook}\n"
        "\u2705 Design adaptado a telem\u00f3vel e carregamento r\u00e1pido\n"
        "\u2705 Vis\u00edvel no Google e no Google Maps\n"
        "\u2705 Aspeto profissional, online em poucos dias\n\n"
        "Preparo-lhe uma maquete gratuita para ver antes de decidir - sem "
        "compromisso, s\u00f3 paga se gostar. Posso enviar? \U0001F680"
    ),
}

PITCH_PACKS = {
    "fr": (WHATSAPP_PITCH_TEMPLATES_FR, FR_CATEGORY, FR_PITCH_HOOKS, FR_DEFAULT_CATEGORY, FR_DEFAULT_HOOK),
    "pt": (WHATSAPP_PITCH_TEMPLATES_PT, PT_CATEGORY, PT_PITCH_HOOKS, PT_DEFAULT_CATEGORY, PT_DEFAULT_HOOK),
}
