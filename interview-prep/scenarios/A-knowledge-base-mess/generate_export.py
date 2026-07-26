#!/usr/bin/env python3
"""
Generates `kb_export.json` — a deliberately messy help-centre export, standing in
for what a real enterprise customer hands you on day one of a deployment.

Deterministic (seeded), standard library only. Run:  python3 generate_export.py

Planted problems, so you know what a correct solution should find:
  1. Exact duplicates      — same title, identical body. Noisy but harmless.
  2. Conflicting duplicates— same title, DIFFERENT body. These cause wrong answers.
  3. Price conflicts       — the same product quoted at two different prices.
  4. Stale articles        — not updated in years, some still quoting old prices.
  5. Missing language tags — ~15% have lang: null, in a multi-market deployment.
  6. HTML cruft            — raw markup, &nbsp;, tracking spans in the body text.
  7. Inconsistent dates    — ISO, ISO-with-time, and DD/MM/YYYY in one field.
  8. Missing dates         — can't use recency to pick a winner.
  9. Empty bodies          — a title and nothing else.
 10. Mixed-language bodies — a Dutch body under an English title.
"""

import json
import random

random.seed(42)

OUT = "kb_export.json"

# ---------------------------------------------------------------- topic seeds
# A Dutch telco. Topics carry a price where a price makes sense, so we can plant
# contradictions the agent would then quote at customers.
TOPICS = [
    ("retourbeleid",      "Retourbeleid",            "Rückgaberecht",           "Return policy",            None),
    ("sim_only_basis",    "Sim Only Basis",          "Sim Only Basis",          "Sim Only Basic",           12.99),
    ("sim_only_plus",     "Sim Only Plus",           "Sim Only Plus",           "Sim Only Plus",            19.99),
    ("sim_only_premium",  "Sim Only Premium",        "Sim Only Premium",        "Sim Only Premium",         29.99),
    ("databundel_5gb",    "Databundel 5GB",          "Datenpaket 5GB",          "Data bundle 5GB",           7.50),
    ("databundel_20gb",   "Databundel 20GB",         "Datenpaket 20GB",         "Data bundle 20GB",         14.00),
    ("roaming_eu",        "Roaming binnen de EU",    "Roaming in der EU",       "Roaming within the EU",     None),
    ("roaming_buiten_eu", "Roaming buiten de EU",    "Roaming außerhalb der EU","Roaming outside the EU",    3.50),
    ("factuur_begrijpen", "Uw factuur begrijpen",    "Ihre Rechnung verstehen", "Understanding your bill",   None),
    ("betalingsregeling", "Betalingsregeling",       "Ratenzahlung",            "Payment arrangement",       None),
    ("opzeggen",          "Abonnement opzeggen",     "Vertrag kündigen",        "Cancelling your contract",  None),
    ("verhuizen",         "Verhuizen met uw abonnement", "Umzug mit Ihrem Vertrag", "Moving home",           None),
    ("simkaart_vervangen","Simkaart vervangen",      "SIM-Karte ersetzen",      "Replacing your SIM",        9.95),
    ("esim_activeren",    "eSIM activeren",          "eSIM aktivieren",         "Activating your eSIM",      None),
    ("toestel_verzekering","Toestelverzekering",     "Geräteversicherung",      "Device insurance",          5.99),
    ("nummerbehoud",      "Nummerbehoud",            "Rufnummernmitnahme",      "Number portability",        None),
    ("storing_melden",    "Storing melden",          "Störung melden",          "Reporting an outage",       None),
    ("voicemail",         "Voicemail instellen",     "Mailbox einrichten",      "Setting up voicemail",      None),
    ("blokkeren",         "Nummer blokkeren",        "Nummer sperren",          "Blocking a number",         None),
    ("wifi_bellen",       "Wifi-bellen",             "WLAN-Anrufe",             "Wi-Fi calling",             None),
    ("glasvezel",         "Glasvezel aansluiting",   "Glasfaseranschluss",      "Fibre connection",         42.50),
    ("tv_pakket",         "TV Pakket",               "TV-Paket",                "TV package",               17.95),
    ("modem_installeren", "Modem installeren",       "Modem installieren",      "Installing your modem",     None),
    ("snelheid_meten",    "Internetsnelheid meten",  "Geschwindigkeit messen",  "Measuring your speed",      None),
    ("klachtenprocedure", "Klachtenprocedure",       "Beschwerdeverfahren",     "Complaints procedure",      None),
    ("privacy_gegevens",  "Privacy en uw gegevens",  "Datenschutz",             "Privacy and your data",     None),
    ("jongerenkorting",   "Jongerenkorting",         "Jugendrabatt",            "Youth discount",            None),
    ("zakelijk_abonnement","Zakelijk abonnement",    "Geschäftsvertrag",        "Business contract",        34.95),
    ("extra_simkaart",    "Extra simkaart",          "Zusätzliche SIM-Karte",   "Additional SIM",            4.50),
    ("buitenland_bellen", "Bellen naar het buitenland","Auslandsgespräche",     "International calling",     0.25),
]

BODIES = {
    "nl": ("U kunt dit regelen via Mijn Account. Ga naar het overzicht en kies de "
           "gewenste optie. De wijziging gaat in op de eerstvolgende factuurdatum."),
    "de": ("Sie können dies über Mein Konto verwalten. Gehen Sie zur Übersicht und "
           "wählen Sie die gewünschte Option. Die Änderung gilt ab der nächsten Rechnung."),
    "en": ("You can manage this from My Account. Go to the overview and select the "
           "option you need. The change takes effect on your next billing date."),
}

PRICE_SENTENCE = {
    "nl": "De prijs is € {p} per maand.",
    "de": "Der Preis beträgt {p} € pro Monat.",
    "en": "The price is €{p} per month.",
}

CATEGORIES = ["Abonnementen", "Facturatie", "Internet", "Mobiel", "Klantenservice", None]

HTML_WRAPPERS = [
    "<p>{t}</p>",
    "<div class=\"article-body\"><p>{t}</p></div>",
    "<p>{t}</p>\n<p>&nbsp;</p>",
    "<p>{t}</p><span class=\"tracking-pixel\" data-id=\"kb-legacy\"></span>",
    "<p><strong>{t}</strong></p>",
    "{t}",  # some are clean
]


def fmt_price(p):
    return f"{p:.2f}".replace(".", ",")


def make_body(lang, price, add_html=True):
    text = BODIES[lang]
    if price is not None:
        text += " " + PRICE_SENTENCE[lang].format(p=fmt_price(price))
    if add_html:
        text = random.choice(HTML_WRAPPERS).format(t=text)
    return text


def make_date(year_choices):
    """Three different formats in one field — the planted parsing trap."""
    y = random.choice(year_choices)
    m = random.randint(1, 12)
    d = random.randint(1, 28)
    style = random.random()
    if style < 0.55:
        return f"{y:04d}-{m:02d}-{d:02d}"
    if style < 0.80:
        return f"{y:04d}-{m:02d}-{d:02d}T{random.randint(0,23):02d}:{random.randint(0,59):02d}:00Z"
    return f"{d:02d}/{m:02d}/{y:04d}"


records = []
next_id = 1000


def add(title, body, lang, category, updated, extra=None):
    global next_id
    next_id += 1
    r = {
        "id": next_id,
        "title": title,
        "body": body,
        "lang": lang,
        "category": category,
        "updated": updated,
        "url": f"https://help.example-telco.nl/a/{next_id}",
    }
    if extra:
        r.update(extra)
    records.append(r)
    return r


LANG_INDEX = {"nl": 1, "de": 2, "en": 3}

# Real help centres have many articles per product, with distinct titles.
# These suffixes give the core corpus realistic title variety, so that the
# duplicates we plant later are a meaningful subset rather than the whole file.
SUFFIXES = {
    "nl": ["", " - voorwaarden", " aanvragen", " wijzigen", " opzeggen",
           " veelgestelde vragen", " kosten", " activeren", " - overzicht",
           " en korting", " bij storing", " voor zakelijk"],
    "de": ["", " - Bedingungen", " beantragen", " ändern", " kündigen",
           " FAQ", " Kosten", " aktivieren", " - Übersicht",
           " und Rabatt", " bei Störung", " für Geschäftskunden"],
    "en": ["", " - terms", " requesting", " changing", " cancelling",
           " FAQ", " costs", " activating", " - overview",
           " and discounts", " during outages", " for business"],
}

# --------------------------------------------------------- 1. the clean-ish core
# Each topic, each language, one article per suffix — mostly distinct titles.
priced_records = []
for topic in TOPICS:
    key, nl, de, en, price = topic
    for lang in ("nl", "de", "en"):
        base = topic[LANG_INDEX[lang]]
        for suffix in SUFFIXES[lang]:
            # ~15% lose their language tag entirely
            tag = None if random.random() < 0.15 else lang
            # ~12% lose their updated date
            upd = None if random.random() < 0.12 else make_date([2023, 2024, 2025, 2026])
            r = add(base + suffix, make_body(lang, price), tag,
                    random.choice(CATEGORIES), upd)
            if price is not None:
                priced_records.append((r, lang, price))

# ----------------------------------------------- 2. exact duplicates (harmless)
# The same article imported twice by a migration that wasn't idempotent.
# Noisy, but both copies say the same thing — so they don't cause wrong answers.
for _ in range(300):
    src = random.choice(records)
    add(src["title"], src["body"], src["lang"], src["category"], src["updated"])

# ------------------------------------ 3. conflicting duplicates (the real problem)
# Same title, DIFFERENT body, quoting the OLD price. This is what makes the agent
# contradict itself to customers — and it's the finding that matters.
for src, lang, price in random.sample(priced_records, 210):
    old_price = round(price * random.choice([0.75, 0.80, 0.85]), 2)
    add(
        src["title"],
        make_body(lang, old_price),
        lang if random.random() > 0.2 else None,
        random.choice(CATEGORIES),
        make_date([2021, 2022]),          # clearly stale
    )

# Non-priced articles also get conflicting rewrites (the process changed and
# somebody kept both versions).
non_priced = [r for r in list(records)
              if not any(r is p[0] for p in priced_records)]
for src in random.sample(non_priced, 90):
    body = (src["body"] or "").replace("Mijn Account", "het klantportaal") \
                              .replace("Mein Konto", "dem Kundenportal") \
                              .replace("My Account", "the customer portal")
    if body and body != src["body"]:
        add(src["title"], body, src["lang"], random.choice(CATEGORIES),
            make_date([2021, 2022]))

# ---------------------------------------------------- 4. mixed-language bodies
# English title, Dutch body. Breaks retrieval in a multi-market deployment.
for _ in range(40):
    topic = random.choice(TOPICS)
    add(topic[3], make_body("nl", topic[4]), "en", random.choice(CATEGORIES),
        make_date([2023, 2024]))

# --------------------------------------------------------- 5. empty / stub bodies
for _ in range(35):
    topic = random.choice(TOPICS)
    lang = random.choice(["nl", "de", "en"])
    body = random.choice(["", "   ", "<p></p>", "<p>&nbsp;</p>", None])
    add(topic[LANG_INDEX[lang]], body, lang, random.choice(CATEGORIES),
        make_date([2022, 2023, 2024]))

# ------------------------------------------------ 6. genuinely stale, low traffic
for _ in range(120):
    topic = random.choice(TOPICS)
    lang = random.choice(["nl", "de", "en"])
    add(topic[LANG_INDEX[lang]] + " (archief)", make_body(lang, topic[4]),
        lang, "Archief", make_date([2019, 2020, 2021]))

# ------------------------------------------- 7. a few records missing fields entirely
for _ in range(25):
    global_topic = random.choice(TOPICS)
    lang = random.choice(["nl", "de", "en"])
    next_id += 1
    records.append({
        "id": next_id,
        "title": global_topic[LANG_INDEX[lang]],
        "body": make_body(lang, global_topic[4]),
        # no 'lang', no 'category', no 'updated' keys at all — not even null
        "url": f"https://help.example-telco.nl/a/{next_id}",
    })

random.shuffle(records)

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"exported_at": "2026-07-20", "articles": records}, f,
              ensure_ascii=False, indent=1)

print(f"Wrote {OUT} with {len(records)} articles")
