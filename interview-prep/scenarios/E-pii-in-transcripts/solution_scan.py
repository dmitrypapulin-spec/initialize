#!/usr/bin/env python3
"""
SPOILER — reference scan for Scenario E. Attempt the scenario first.

Standard library only.  Run:  python3 solution_scan.py
"""

import json
import re
from collections import Counter, defaultdict

SRC = "transcripts.jsonl"


def head(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)


# ------------------------------------------------------------- 1. detectors
# Deliberately conservative: structural patterns only, no name/address guessing.
# Every pattern is checkable and every false positive is inspectable.
PATTERNS = {
    "IBAN":        re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b"),
    "CARD_PAN":    re.compile(r"\b4\d{15}\b"),
    "BSN_NL":      re.compile(r"\b\d{9}\b"),
    "NATID_11":    re.compile(r"\b\d{11}\b"),
    "EMAIL":       re.compile(r"\b[\w.+-]+@[\w-]+\.[A-Za-z]{2,}\b"),
    "PHONE":       re.compile(r"\+\d{9,15}\b"),
    "DOB":         re.compile(r"\b(19|20)\d{2}-\d{2}-\d{2}\b"),
}

rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]

head("1. WHAT ARE WE LOOKING AT")
print(f"\nconversations : {len(rows)}")
print("markets       :", dict(Counter(r["market"] for r in rows)))
print("top-level keys seen:",
      dict(Counter(k for r in rows for k in r.keys())))
print("\n  ^ note that 'debug' is NOT present on every record. That asymmetry is a lead.")


def scan_text(t):
    return {name: p.findall(t) for name, p in PATTERNS.items() if p.search(t)}


# ------------------------------------- 2. classify by WHO put the data there
head("2. CLASSIFY BY ORIGIN — three different faults, three different fixes")

buckets = {
    "agent_solicited": defaultdict(int),   # agent ASKED for it
    "customer_volunteered": defaultdict(int),
    "system_leaked": defaultdict(int),     # debug payload
}
conv_hit = {k: set() for k in buckets}
by_market = defaultdict(lambda: defaultdict(int))

ASK_WORDS = re.compile(r"\b(IBAN|Kontonummer|rekeningnummer|numer konta)\b", re.I)

for r in rows:
    turns = r["turns"]

    # --- turns
    for i, t in enumerate(turns):
        found = scan_text(t["text"])
        if not found:
            continue
        if t["role"] != "customer":
            continue
        prev_agent = turns[i - 1]["text"] if i > 0 and turns[i-1]["role"] == "agent" else ""
        origin = "agent_solicited" if ASK_WORDS.search(prev_agent) else "customer_volunteered"
        for name, hits in found.items():
            buckets[origin][name] += len(hits)
            by_market[r["market"]][origin] += len(hits)
        conv_hit[origin].add(r["conversation_id"])

    # --- debug block
    if "debug" in r:
        blob = json.dumps(r["debug"], ensure_ascii=False)
        for name, hits in scan_text(blob).items():
            buckets["system_leaked"][name] += len(hits)
            by_market[r["market"]]["system_leaked"] += len(hits)
        conv_hit["system_leaked"].add(r["conversation_id"])

print(f"\n{'origin':<24}{'conversations':>15}{'  detections by type'}")
for origin in buckets:
    print(f"{origin:<24}{len(conv_hit[origin]):>15}   "
          f"{dict(sorted(buckets[origin].items()))}")

# ------------------------------------------------------------- 3. by market
head("3. BY MARKET — is this uniform, or is one market different?")
print(f"\n{'market':<10}{'agent_solicited':>18}{'volunteered':>14}{'system_leaked':>16}")
for m in sorted(by_market):
    b = by_market[m]
    print(f"{m:<10}{b['agent_solicited']:>18}{b['customer_volunteered']:>14}"
          f"{b['system_leaked']:>16}")

debug_by_market = Counter(r["market"] for r in rows if "debug" in r)
total_by_market = Counter(r["market"] for r in rows)
print("\nrecords carrying a 'debug' block:")
for m in sorted(total_by_market):
    n, t = debug_by_market.get(m, 0), total_by_market[m]
    print(f"  {m}   {n:>5} / {t:<5}  ({100*n/t:.1f}%)")

# --------------------------------------------------- 4. what is in the debug
head("4. THE DEBUG PAYLOAD — what exactly is being persisted?")
sample = next(r for r in rows if "debug" in r)
print("\n" + json.dumps(sample["debug"], ensure_ascii=False, indent=2)[:900])

# ------------------------------------------- 5. false positives, checked
head("5. VERIFY — are the detectors lying to us?")
nine = [t["text"] for r in rows for t in r["turns"]
        if PATTERNS["BSN_NL"].search(t["text"])]
eleven = [t["text"] for r in rows for t in r["turns"]
          if PATTERNS["NATID_11"].search(t["text"])]
print(f"\n  bare 9-digit matches in turns : {len(nine)}")
print(f"  bare 11-digit matches in turns: {len(eleven)}")
print("  samples:")
for s in (nine[:2] + eleven[:2]):
    print(f"    {s[:70]}")
print("\n  ^ a bare \\d{9} would also match an order number or a phone number without")
print("    a prefix. These happen to be real, but the detector cannot know that.")
print("    Report the pattern class, not a certainty.")

# ------------------------------------------------------ 6. exposure summary
head("6. EXPOSURE — the numbers you would put in front of a DPO")
affected = set().union(*conv_hit.values())
print(f"\n  conversations containing at least one prohibited-category item : {len(affected)}")
print(f"  as a share of all conversations                               : "
      f"{100*len(affected)/len(rows):.1f}%")
print("\n  by origin (a conversation can appear in more than one):")
for origin in buckets:
    print(f"    {origin:<24}{len(conv_hit[origin]):>6}")

sec3 = ("IBAN", "CARD_PAN", "BSN_NL", "NATID_11", "DOB")
strict = sum(v for o in buckets for k, v in buckets[o].items() if k in sec3)
print(f"\n  section-3 (must-never-persist) detections total: {strict}")
