#!/usr/bin/env python3
"""
STEP 1 — Profile only. Do not clean anything yet.

This is the first thing you build in the interview, and the reason is in the
playbook: look at the data before you theorise about the fix. It reliably
surfaces something surprising, and noticing that out loud is high signal.

Standard library only.  Run:  python3 step1_profile.py
"""

import json
import re
from collections import Counter

SRC = "kb_export.json"

with open(SRC, encoding="utf-8") as f:
    data = json.load(f)

articles = data["articles"]

print("=" * 68)
print("KNOWLEDGE BASE EXPORT — PROFILE")
print("=" * 68)
print(f"\nTotal articles: {len(articles)}")

# ------------------------------------------------------------------ 1. fields
# Note we count *missing keys* separately from *null values*. They are different
# failure modes: a missing key crashes naive code, a null slips through it.
all_keys = Counter()
for r in articles:
    all_keys.update(r.keys())

print("\n--- Field presence ---")
print(f"{'field':<12} {'present':>8} {'missing':>8} {'null':>8} {'empty':>8}")
for key in ["id", "title", "body", "lang", "category", "updated", "url"]:
    present = all_keys[key]
    missing = len(articles) - present
    nulls = sum(1 for r in articles if key in r and r[key] is None)
    empty = sum(1 for r in articles
                if key in r and isinstance(r[key], str) and not r[key].strip())
    print(f"{key:<12} {present:>8} {missing:>8} {nulls:>8} {empty:>8}")

# --------------------------------------------------------------- 2. languages
print("\n--- Language tags ---")
langs = Counter(r.get("lang") for r in articles)
for lang, n in langs.most_common():
    label = "<MISSING/NULL>" if lang is None else lang
    print(f"  {label:<16} {n:>5}  ({100*n/len(articles):.1f}%)")

# -------------------------------------------------------------- 3. categories
print("\n--- Categories ---")
cats = Counter(r.get("category") for r in articles)
for cat, n in cats.most_common():
    label = "<MISSING/NULL>" if cat is None else cat
    print(f"  {label:<16} {n:>5}")

# ------------------------------------------------------- 4. the date situation
# Three formats in one field. Naive date parsing silently drops or misreads rows.
print("\n--- 'updated' field formats ---")
patterns = {
    "YYYY-MM-DD":            re.compile(r"^\d{4}-\d{2}-\d{2}$"),
    "YYYY-MM-DDThh:mm:ssZ":  re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"),
    "DD/MM/YYYY":            re.compile(r"^\d{2}/\d{2}/\d{4}$"),
}
fmt_counts = Counter()
for r in articles:
    v = r.get("updated")
    if v is None:
        fmt_counts["<MISSING/NULL>"] += 1
        continue
    for name, pat in patterns.items():
        if pat.match(v):
            fmt_counts[name] += 1
            break
    else:
        fmt_counts["<UNRECOGNISED>"] += 1

for fmt, n in fmt_counts.most_common():
    print(f"  {fmt:<24} {n:>5}  ({100*n/len(articles):.1f}%)")

# --------------------------------------------------------------- 5. duplicates
print("\n--- Duplicate titles ---")
title_counts = Counter(r["title"] for r in articles)
dupe_titles = {t: n for t, n in title_counts.items() if n > 1}
records_in_dupe_groups = sum(dupe_titles.values())

print(f"  Distinct titles:                 {len(title_counts)}")
print(f"  Titles appearing more than once: {len(dupe_titles)}")
print(f"  Records inside those groups:     {records_in_dupe_groups} "
      f"({100*records_in_dupe_groups/len(articles):.1f}% of export)")

print("\n  Top 10 most repeated titles:")
for title, n in sorted(dupe_titles.items(), key=lambda x: -x[1])[:10]:
    print(f"    {n:>3}x  {title}")

# ------------------------------------------------------------------- 6. bodies
print("\n--- Body content ---")
html_re = re.compile(r"<[^>]+>")
has_html = sum(1 for r in articles
               if isinstance(r.get("body"), str) and html_re.search(r["body"]))
blank = sum(1 for r in articles
            if not r.get("body") or not html_re.sub("", r["body"]).replace("&nbsp;", "").strip())
print(f"  Contains HTML markup:  {has_html:>5}  ({100*has_html/len(articles):.1f}%)")
print(f"  Effectively empty:     {blank:>5}  ({100*blank/len(articles):.1f}%)")

# -------------------------------------------------------------------- 7. prices
# The customer's actual complaint was wrong prices, so look at prices directly.
price_re = re.compile(r"€\s?(\d+[.,]\d{2})|(\d+[.,]\d{2})\s?€")
with_price = [r for r in articles
              if isinstance(r.get("body"), str) and price_re.search(r["body"])]
print(f"\n--- Prices ---")
print(f"  Articles quoting a price: {len(with_price)} "
      f"({100*len(with_price)/len(articles):.1f}%)")

print("\n" + "=" * 68)
print("Profile complete. Nothing cleaned yet.")
print("=" * 68)
