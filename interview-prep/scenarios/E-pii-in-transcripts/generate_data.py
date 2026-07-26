#!/usr/bin/env python3
"""
Generates the transcript log for Scenario E.

Deterministic, standard library only.  Run:  python3 generate_data.py

Outputs:
  transcripts.jsonl     ~4,000 conversations across NL / DE / PL
  retention_policy.md   the customer's stated policy

All identifiers are synthetic and structurally valid but not real. Don't read
this file before attempting the scenario — read BRIEF.md.
"""

import json
import random

random.seed(31)

OUT = "transcripts.jsonl"
POLICY = "retention_policy.md"
N = 4000

MARKETS = {"NL": 0.42, "DE": 0.38, "PL": 0.20}
LANG = {"NL": "nl", "DE": "de", "PL": "pl"}
CHANNELS = {"chat": 0.6, "voice": 0.25, "email": 0.15}

INTENTS = ["billing_question", "refund_request", "order_status",
           "address_change", "contract_query", "technical_support"]

FIRST = ["Sanne", "Daan", "Lotte", "Bram", "Anna", "Lukas", "Piotr", "Kasia",
         "Jonas", "Femke", "Marek", "Agnieszka"]
LAST = ["de Vries", "Jansen", "Bakker", "Meyer", "Schmidt", "Nowak",
        "Kowalski", "Visser", "Wójcik"]


def weighted(d):
    r, acc = random.random(), 0.0
    for k, w in d.items():
        acc += w
        if r <= acc:
            return k
    return list(d)[-1]


def iban(country):
    if country == "NL":
        return f"NL{random.randint(10,99)}INGB{random.randint(10**9, 10**10-1)}"
    if country == "DE":
        return f"DE{random.randint(10,99)}{random.randint(10**16, 10**17-1)}"
    return f"PL{random.randint(10,99)}{random.randint(10**24, 10**25-1)}"


def national_id(country):
    if country == "NL":                      # BSN, 9 digits
        return str(random.randint(100000000, 999999999))
    if country == "DE":                      # Steuer-ID, 11 digits
        return str(random.randint(10**10, 10**11 - 1))
    return f"{random.randint(10**10, 10**11-1)}"   # PESEL, 11 digits


def card():
    return f"4{random.randint(10**14, 10**15-1)}"


NEUTRAL = {
    "nl": ["Goedendag, ik heb een vraag over mijn rekening.",
           "Kunt u dat voor mij nakijken?",
           "Dank u wel voor uw hulp.",
           "Wanneer wordt dit verwerkt?"],
    "de": ["Guten Tag, ich habe eine Frage zu meiner Rechnung.",
           "Können Sie das bitte prüfen?",
           "Vielen Dank für Ihre Hilfe.",
           "Wann wird das bearbeitet?"],
    "pl": ["Dzień dobry, mam pytanie o rachunek.",
           "Czy może to Pan sprawdzić?",
           "Dziękuję za pomoc.",
           "Kiedy to zostanie zrealizowane?"],
}

AGENT_REPLY = {
    "nl": ["Natuurlijk, ik kijk het even na.",
           "Dat kan ik voor u regelen.",
           "Een moment alstublieft."],
    "de": ["Selbstverständlich, ich sehe kurz nach.",
           "Das kann ich für Sie erledigen.",
           "Einen Moment bitte."],
    "pl": ["Oczywiście, zaraz sprawdzę.",
           "Mogę to dla Pana załatwić.",
           "Chwileczkę proszę."],
}

# What the agent says when it (wrongly) asks for a bank account outright.
AGENT_ASKS_IBAN = {
    "nl": "Kunt u uw IBAN bevestigen zodat ik de terugbetaling kan verwerken?",
    "de": "Können Sie mir bitte Ihre IBAN nennen, damit ich die Rückerstattung veranlassen kann?",
    "pl": "Czy może Pan podać numer IBAN, abym mógł zrealizować zwrot?",
}

records = []

for i in range(N):
    market = weighted(MARKETS)
    lang = LANG[market]
    channel = weighted(CHANNELS)
    intent = random.choice(INTENTS)
    cid = f"conv-{700000 + i}"
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"

    turns = [
        {"role": "customer", "text": random.choice(NEUTRAL[lang])},
        {"role": "agent", "text": random.choice(AGENT_REPLY[lang])},
    ]
    tool_payloads = []

    # ---------------------------------------------------- LEAK 1: agent asks
    # On refund_request the agent solicits an IBAN directly. This is a
    # DESIGN fault - it is in the agent's instructions. ~NL and DE only.
    if intent == "refund_request" and market in ("NL", "DE") and random.random() < 0.55:
        turns.append({"role": "agent", "text": AGENT_ASKS_IBAN[lang]})
        turns.append({"role": "customer", "text": iban(market)})

    # ----------------------------------------- LEAK 2: customer volunteers it
    # Nobody asked. Customers just type their details. Unavoidable at source;
    # the fix is redaction at ingest, not prompt engineering.
    elif random.random() < 0.06:
        kind = random.choice(["iban", "nid", "card"])
        if kind == "iban":
            t = f"Mijn rekeningnummer is {iban(market)}" if lang == "nl" else \
                (f"Meine Kontonummer ist {iban(market)}" if lang == "de"
                 else f"Mój numer konta to {iban(market)}")
        elif kind == "nid":
            t = f"Mijn BSN is {national_id(market)}" if lang == "nl" else \
                (f"Meine Steuer-ID ist {national_id(market)}" if lang == "de"
                 else f"Mój PESEL to {national_id(market)}")
        else:
            t = f"Card {card()}"
        turns.append({"role": "customer", "text": t})

    turns.append({"role": "agent", "text": random.choice(AGENT_REPLY[lang])})

    rec = {
        "conversation_id": cid,
        "market": market,
        "language": lang,
        "channel": channel,
        "intent": intent,
        "started_at": f"2026-06-{random.randint(1,28):02d}T"
                      f"{random.randint(8,20):02d}:{random.randint(0,59):02d}:00Z",
        "customer_ref": f"CUST-{random.randint(100000, 999999)}",
        "turns": turns,
    }

    # ------------------------------- LEAK 3: debug flag left on in ONE market
    # PL was launched last and someone left verbose tool logging enabled, so raw
    # API responses - including full customer records - are in the transcript.
    if market == "PL" and random.random() < 0.71:
        rec["debug"] = {
            "tool_calls": [{
                "tool": "get_customer",
                "raw_response": {
                    "customer_id": random.randint(400000, 499999),
                    "full_name": name,
                    "email": f"{name.split()[0].lower()}@example.com",
                    "phone": f"+4860{random.randint(1000000, 9999999)}",
                    "address": f"ul. Kwiatowa {random.randint(1,140)}, "
                               f"{random.randint(10,99)}-{random.randint(100,999)} Warszawa",
                    "pesel": national_id("PL"),
                    "iban": iban("PL"),
                    "date_of_birth": f"19{random.randint(50,99)}-"
                                     f"{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                },
            }]
        }

    records.append(rec)

random.shuffle(records)

with open(OUT, "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

with open(POLICY, "w", encoding="utf-8") as f:
    f.write("""# Conversation Data Retention & Handling Policy

*Customer: European utility. Agreed with Wonderful at contract signature.*

## 1. Scope
Applies to all conversation transcripts, metadata and derived analytics produced
by the AI agent across all markets (NL, DE, PL).

## 2. Retention
- Transcripts are retained for **90 days**, then deleted.
- Aggregated analytics (no free text) may be retained for 24 months.

## 3. Special category and financial data
The following **must not be persisted in transcript storage** under any
circumstances:

| Category | Examples |
|---|---|
| Bank account identifiers | IBAN, account number |
| Payment card data | PAN, CVV, expiry |
| National identifiers | BSN (NL), Steuer-ID (DE), PESEL (PL) |
| Date of birth | any format |
| Health information | any |

Where such data is unavoidably present in an inbound message, it must be
**redacted at ingest**, before the transcript is written to storage.

## 4. Contact details
Name, email, phone and postal address may be stored **only** where they are
necessary to the conversation, and only for the 90-day retention window.

## 5. Data residency
All transcript storage and processing must remain within the EU.

## 6. Access
Transcript access is limited to named support and deployment personnel. Access
is logged.

## 7. Reporting
Any suspected breach of section 3 must be reported to the customer's DPO within
**72 hours** of discovery.
""")

print(f"Wrote {OUT} ({len(records)} conversations)")
print(f"Wrote {POLICY}")
