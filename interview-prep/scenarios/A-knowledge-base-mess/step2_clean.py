#!/usr/bin/env python3
"""
STEP 2 — Clean the export and produce a QA report.

Built only after step 1 told us what was actually wrong. Emits:
  kb_clean.jsonl   — ready to load into knowledge management
  qa_report.json   — machine-readable findings
  ...plus a human-readable summary to stdout.

Design decision worth defending out loud in the interview:
  Where two articles CONFLICT on price, this pipeline does NOT pick a winner.
  It flags them for the customer's content owner. We can detect a contradiction;
  we cannot know which price is correct. Auto-picking would mean silently
  choosing what the agent tells customers to pay — that's the customer's call.

Standard library only.  Run:  python3 step2_clean.py
"""

import json
import re
from collections import defaultdict, Counter
from datetime import datetime, date

SRC = "kb_export.json"
OUT_JSONL = "kb_clean.jsonl"
OUT_REPORT = "qa_report.json"

EXPORT_DATE = date(2026, 7, 20)
STALE_AFTER_DAYS = 548          # ~18 months

# ---------------------------------------------------------------- date parsing
DATE_FORMATS = ["%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ", "%d/%m/%Y"]


def parse_date(value):
    """Return a date, or None. Never guess — an unparseable date is unknown."""
    if not value or not isinstance(value, str):
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


# ------------------------------------------------------------------ HTML strip
TAG_RE = re.compile(r"<[^>]+>")
ENTITY_RE = re.compile(r"&nbsp;|&amp;|&lt;|&gt;|&quot;")
WS_RE = re.compile(r"\s+")


def strip_html(value):
    if not isinstance(value, str):
        return ""
    text = TAG_RE.sub(" ", value)
    text = ENTITY_RE.sub(" ", text)
    return WS_RE.sub(" ", text).strip()


# ------------------------------------------------------- language detection
# Stopword frequency. Crude, and deliberately so — it's cheap, explainable, and
# good enough for three known languages. Its limits are stated in the report.
STOPWORDS = {
    "nl": {"de", "het", "een", "en", "van", "u", "kunt", "uw", "via", "naar",
           "gaat", "kies", "wijziging", "maand", "prijs", "dit", "op"},
    "de": {"der", "die", "das", "und", "sie", "können", "über", "wählen",
           "änderung", "preis", "monat", "gehen", "zur", "ab", "dies"},
    "en": {"the", "you", "can", "from", "and", "select", "change", "price",
           "month", "your", "this", "need", "takes", "effect", "on"},
}


def detect_language(text):
    """Return (lang, confidence). confidence None means we could not tell."""
    words = re.findall(r"[a-zà-ÿäöüß]+", text.lower())
    if len(words) < 5:
        return None, None
    scores = {lang: sum(1 for w in words if w in sw)
              for lang, sw in STOPWORDS.items()}
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    if total == 0 or scores[best] == 0:
        return None, None
    confidence = scores[best] / total
    # A near-tie means mixed or ambiguous content — say unknown rather than guess.
    if confidence < 0.5:
        return None, round(confidence, 2)
    return best, round(confidence, 2)


# ----------------------------------------------------------------- price parse
PRICE_RE = re.compile(r"€\s?(\d+[.,]\d{2})|(\d+[.,]\d{2})\s?€")


def extract_prices(text):
    out = []
    for m in PRICE_RE.finditer(text):
        raw = m.group(1) or m.group(2)
        out.append(float(raw.replace(",", ".")))
    return sorted(set(out))


# ==================================================================== pipeline
with open(SRC, encoding="utf-8") as f:
    articles = json.load(f)["articles"]

report = {
    "source_records": len(articles),
    "dropped": {},
    "language": {},
    "dates": {},
    "duplicates": {},
    "price_conflicts": [],
    "stale": {},
}

# --- 1. normalise every record -------------------------------------------------
normalised = []
dropped_empty = 0
lang_backfilled = 0
lang_unknown = 0
lang_mismatch = 0
dates_unparseable = 0

for r in articles:
    body = strip_html(r.get("body"))
    if not body:
        dropped_empty += 1
        continue

    declared = r.get("lang")
    detected, confidence = detect_language(body)

    if declared is None:
        lang = detected
        if lang:
            lang_backfilled += 1
        else:
            lang_unknown += 1
        lang_source = "detected" if lang else "unknown"
    else:
        lang = declared
        lang_source = "declared"
        # An English title with a Dutch body is a real retrieval hazard.
        if detected and detected != declared:
            lang_mismatch += 1
            lang_source = "declared_but_body_mismatch"

    raw_date = r.get("updated")
    parsed = parse_date(raw_date)
    if raw_date and parsed is None:
        dates_unparseable += 1

    normalised.append({
        "id": r["id"],
        "title": r["title"].strip(),
        "body": body,
        "lang": lang,
        "lang_source": lang_source,
        "detected_lang": detected,
        "category": r.get("category"),
        "updated": parsed.isoformat() if parsed else None,
        "updated_raw": raw_date,
        "url": r.get("url"),
        "prices": extract_prices(body),
    })

report["dropped"]["empty_body"] = dropped_empty
report["language"] = {
    "backfilled_by_detection": lang_backfilled,
    "still_unknown": lang_unknown,
    "declared_but_body_mismatch": lang_mismatch,
}
report["dates"] = {
    "missing": sum(1 for r in normalised if r["updated"] is None),
    "unparseable": dates_unparseable,
}

# --- 2. group by title and classify duplicates ---------------------------------
groups = defaultdict(list)
for r in normalised:
    groups[(r["title"], r["lang"])].append(r)

exact_groups = 0
conflicting_groups = 0
exact_records_removed = 0
conflicting_records = 0

kept = []
flagged = []

for (title, lang), members in groups.items():
    if len(members) == 1:
        kept.append(members[0])
        continue

    bodies = {m["body"] for m in members}

    if len(bodies) == 1:
        # Identical copies. Safe to collapse — keep the one with the best date.
        exact_groups += 1
        exact_records_removed += len(members) - 1
        winner = sorted(members,
                        key=lambda m: (m["updated"] is not None, m["updated"] or ""),
                        reverse=True)[0]
        winner["duplicate_of"] = [m["id"] for m in members if m["id"] != winner["id"]]
        kept.append(winner)
        continue

    # Bodies differ — this group can make the agent contradict itself.
    conflicting_groups += 1
    conflicting_records += len(members)

    all_prices = sorted({p for m in members for p in m["prices"]})
    if len(all_prices) > 1:
        # Price contradiction: detect, do not resolve. Customer decides.
        report["price_conflicts"].append({
            "title": title,
            "lang": lang,
            "prices_found": all_prices,
            "versions": [
                {"id": m["id"], "updated": m["updated"], "prices": m["prices"]}
                for m in sorted(members, key=lambda m: m["updated"] or "")
            ],
        })
        for m in members:
            m["qa_flag"] = "PRICE_CONFLICT_NEEDS_OWNER_DECISION"
            flagged.append(m)
        continue

    # Text differs but no price contradiction — recency is a defensible tiebreak.
    dated = [m for m in members if m["updated"]]
    if dated:
        winner = max(dated, key=lambda m: m["updated"])
        winner["superseded"] = [m["id"] for m in members if m["id"] != winner["id"]]
        kept.append(winner)
    else:
        for m in members:
            m["qa_flag"] = "CONFLICTING_VERSIONS_NO_DATE"
            flagged.append(m)

report["duplicates"] = {
    "title_lang_groups": len(groups),
    "exact_duplicate_groups": exact_groups,
    "exact_records_collapsed": exact_records_removed,
    "conflicting_groups": conflicting_groups,
    "conflicting_records": conflicting_records,
    "price_conflict_groups": len(report["price_conflicts"]),
}

# --- 3. staleness --------------------------------------------------------------
stale = []
for r in kept:
    if r["updated"]:
        age = (EXPORT_DATE - date.fromisoformat(r["updated"])).days
        r["age_days"] = age
        if age > STALE_AFTER_DAYS:
            r["qa_flag"] = "STALE"
            stale.append(r)
    else:
        r["age_days"] = None

report["stale"] = {
    "threshold_days": STALE_AFTER_DAYS,
    "stale_articles": len(stale),
    "stale_with_price": sum(1 for r in stale if r["prices"]),
}

# --- 4. write outputs ----------------------------------------------------------
publishable = [r for r in kept if r.get("qa_flag") != "STALE"]

with open(OUT_JSONL, "w", encoding="utf-8") as f:
    for r in publishable:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

report["output"] = {
    "publishable_records": len(publishable),
    "held_back_stale": len(stale),
    "held_back_for_owner_review": len(flagged),
}

with open(OUT_REPORT, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

# --- 5. human summary ----------------------------------------------------------
print("=" * 68)
print("KNOWLEDGE BASE CLEAN — QA REPORT")
print("=" * 68)
print(f"\nSource records:              {report['source_records']}")
print(f"Dropped (empty body):        {dropped_empty}")

print("\n--- Language ---")
print(f"  Backfilled by detection:   {lang_backfilled}")
print(f"  Still unknown:             {lang_unknown}")
print(f"  Tag contradicts body:      {lang_mismatch}   <-- retrieval hazard")

print("\n--- Dates ---")
print(f"  Missing:                   {report['dates']['missing']}")
print(f"  Unparseable after 3 fmts:  {report['dates']['unparseable']}")

print("\n--- Duplicates ---")
print(f"  Title+lang groups:         {report['duplicates']['title_lang_groups']}")
print(f"  Exact-duplicate groups:    {exact_groups}  "
      f"({exact_records_removed} records collapsed, harmless)")
print(f"  CONFLICTING groups:        {conflicting_groups}  "
      f"({conflicting_records} records)   <-- these cause wrong answers")
print(f"  ...of which price clashes: {len(report['price_conflicts'])}")

print("\n--- Stale (>18 months) ---")
print(f"  Stale articles:            {len(stale)}")
print(f"  ...quoting a price:        {report['stale']['stale_with_price']}   <-- worst category")

print("\n--- Output ---")
print(f"  Publishable now:           {len(publishable)}  -> {OUT_JSONL}")
print(f"  Held back, stale:          {len(stale)}")
print(f"  Held back, owner review:   {len(flagged)}")

print("\n--- Sample price conflicts (customer must arbitrate) ---")
for c in report["price_conflicts"][:5]:
    prices = ", ".join(f"€{p:.2f}" for p in c["prices_found"])
    print(f"\n  \"{c['title']}\" [{c['lang']}] -> {prices}")
    for v in c["versions"][:3]:
        vp = ", ".join(f"€{p:.2f}" for p in v["prices"]) or "-"
        print(f"      id={v['id']}  updated={v['updated'] or 'UNKNOWN':<12}  {vp}")

print("\n" + "=" * 68)
print(f"Full report: {OUT_REPORT}")
print("=" * 68)
