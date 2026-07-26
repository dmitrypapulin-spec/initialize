#!/usr/bin/env python3
"""
SPOILER — reference reconciliation for Scenario D. Attempt the scenario first.

Standard library only.  Run:  python3 solution_reconcile.py
"""

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

CSV_IN = "appointments_export.csv"
JSON_IN = "agent_bookings.json"

DST_END = datetime(2026, 10, 25, 3, 0)     # Europe/Amsterdam, 2026


def head(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)


# ------------------------------------------------------------------ 1. load
head("1. LOAD AND PROFILE — what shape is each side?")

with open(CSV_IN, encoding="utf-8") as f:
    field = list(csv.DictReader(f, delimiter=";"))
with open(JSON_IN, encoding="utf-8") as f:
    agent = json.load(f)["bookings"]

print(f"\nfield-service export : {len(field)} rows   {list(field[0].keys())}")
print(f"agent bookings       : {len(agent)} rows   {list(agent[0].keys())}")
print(f"difference           : {len(agent) - len(field):+d}")

print("\nfield 'status' values:", dict(Counter(r["status"] for r in field)))
print("agent 'confirmed_to_customer':",
      dict(Counter(b["confirmed_to_customer"] for b in agent)))

print("\nThe join key is named differently on each side:")
print("  field: appointment_ref     agent: booking_ref")
print("  field: cust_no (string)    agent: customer_id (int)")

# ------------------------------------------------------------ 2. duplicates
head("2. DUPLICATES — check each side against itself BEFORE joining")

a_refs = Counter(b["booking_ref"] for b in agent)
f_refs = Counter(r["appointment_ref"] for r in field)
print(f"\nagent: duplicate refs = {sum(1 for v in a_refs.values() if v > 1)}")
print(f"field: duplicate refs = {sum(1 for v in f_refs.values() if v > 1)}")

# same customer + same slot, different ref -> a retry, not a real second job
by_slot = defaultdict(list)
for b in agent:
    by_slot[(b["customer_id"], b["scheduled_utc"], b["job_type"])].append(b["booking_ref"])
retries = {k: v for k, v in by_slot.items() if len(v) > 1}
print(f"\nSame customer + same UTC slot + same job type, >1 booking: {len(retries)}")
print("  -> that is a retry without an idempotency key, not a double booking")
for k, v in list(retries.items())[:3]:
    print(f"     cust {k[0]}  {k[1]}  {k[2]:<14} refs={v}")

r_prefixed = sum(1 for b in agent if b["booking_ref"].startswith("APT-R"))
print(f"\n  refs with an 'R' prefix (the retry clones): {r_prefixed}")

# --------------------------------------------------------- 3. the time join
head("3. TIME — the two sides express it completely differently")

print("\nagent : scheduled_utc  '2026-10-18T08:30:00Z'   (UTC, ISO 8601)")
print("field : date + start_local  '18/10/2026' + '08:30'  (LOCAL, DD/MM/YYYY, no tz)")
print("\nSo you cannot compare them without converting. Naive string compare = 100% mismatch.")

field_by_ref = {r["appointment_ref"]: r for r in field}
offsets = Counter()
examples = {}

for b in agent:
    r = field_by_ref.get(b["booking_ref"])
    if not r or r["status"] != "scheduled":
        continue
    utc = datetime.strptime(b["scheduled_utc"], "%Y-%m-%dT%H:%M:%SZ")
    loc = datetime.strptime(f"{r['date']} {r['start_local']}", "%d/%m/%Y %H:%M")
    delta_h = (loc - utc).total_seconds() / 3600
    offsets[delta_h] += 1
    examples.setdefault(delta_h, (b["booking_ref"], b["scheduled_utc"],
                                  r["date"], r["start_local"]))

print("\nobserved (local - utc) offset, in hours:")
for off, n in sorted(offsets.items()):
    ex = examples[off]
    print(f"  {off:+.0f}h   {n:>5} appointments   e.g. {ex[0]}  "
          f"utc={ex[1]}  local={ex[2]} {ex[3]}")

print("\n  -> TWO offsets, not one. Europe/Amsterdam is UTC+2 (CEST) until")
print("     25 Oct 2026, then UTC+1 (CET). The data spans the DST change.")

before = sum(n for o, n in offsets.items() if o == 2)
after = sum(n for o, n in offsets.items() if o == 1)
print(f"\n  +2h (CEST, before 25 Oct): {before}")
print(f"  +1h (CET,  after  25 Oct): {after}")
print("  A fixed +2 offset would put every post-25-Oct appointment an hour wrong.")

# ------------------------------------------------------- 4. reconcile properly
head("4. RECONCILE — with the key and the timezone handled")

agent_by_ref = {b["booking_ref"]: b for b in agent}
a_keys, f_keys = set(agent_by_ref), set(field_by_ref)

only_agent = a_keys - f_keys
only_field = f_keys - a_keys
both = a_keys & f_keys

print(f"\nin BOTH systems            : {len(both)}")
print(f"only in AGENT (we think it exists, field system doesn't): {len(only_agent)}")
print(f"only in FIELD (field has it, we never booked it)        : {len(only_field)}")

print("\n-- what are the agent-only ones? --")
pref = Counter("R-clone" if k.startswith("APT-R") else "plain" for k in only_agent)
print(f"   {dict(pref)}")
plain_only = sorted(k for k in only_agent if not k.startswith("APT-R"))
print(f"   plain refs missing from the field export: {len(plain_only)}")
print(f"   ref range: {plain_only[0]} .. {plain_only[-1]}"
      if plain_only else "   none")
nums = sorted(int(k.split("-")[1]) for k in plain_only)
contiguous = (nums[-1] - nums[0] + 1) == len(nums) if nums else False
print(f"   numeric range: {nums[0]} .. {nums[-1]}  "
      f"({len(nums)} refs spanning {nums[-1]-nums[0]+1} numbers)")
print(f"   contiguous, with no gaps? {contiguous}")
print("   -> an unbroken block at the END of the ref order is the signature of a")
print("      TRUNCATED export, not of records being individually lost.")

print("\n-- what are the field-only ones? --")
mpref = Counter("M-prefix (booked by a human advisor)" if k.startswith("APT-M")
                else "other" for k in only_field)
for k, v in mpref.items():
    print(f"   {v:>4}  {k}")

# ---------------------------------------------- 5. disagreements within 'both'
head("5. DISAGREEMENTS — of the ones in both, what doesn't match?")


def expected_local(utc_str):
    utc = datetime.strptime(utc_str, "%Y-%m-%dT%H:%M:%SZ")
    # convert UTC -> Amsterdam local, honouring the DST switch
    guess = utc + timedelta(hours=2)
    return utc + timedelta(hours=2 if guess < DST_END else 1)


mismatch_time, cancelled, rescheduled, ok = 0, 0, 0, 0
mismatch_examples = []

for ref in both:
    b, r = agent_by_ref[ref], field_by_ref[ref]
    if r["status"] == "cancelled":
        cancelled += 1
        continue
    if r["status"] == "rescheduled":
        rescheduled += 1
        continue
    exp = expected_local(b["scheduled_utc"])
    act = datetime.strptime(f"{r['date']} {r['start_local']}", "%d/%m/%Y %H:%M")
    if exp == act:
        ok += 1
    else:
        mismatch_time += 1
        if len(mismatch_examples) < 3:
            mismatch_examples.append((ref, exp, act))

print(f"\n  times agree after tz conversion : {ok}")
print(f"  field says RESCHEDULED           : {rescheduled}   <- we have a stale time")
print(f"  field says CANCELLED             : {cancelled}   <- we told the customer it's on")
print(f"  still mismatched                 : {mismatch_time}")
for ref, e, a in mismatch_examples:
    print(f"     {ref}  expected {e}  actual {a}")

# -------------------------------------------------- 6. customer impact triage
head("6. CUSTOMER IMPACT — who is actually going to be let down?")

confirmed_missing = [k for k in plain_only
                     if agent_by_ref[k]["confirmed_to_customer"]]
print(f"\nA. Confirmed to customer, ABSENT from field system : {len(confirmed_missing)}")
print("   No engineer will arrive. Highest severity.")
print(f"B. Cancelled in field, still confirmed by us       : {cancelled}")
print("   Customer expects someone; nobody is coming.")
print(f"C. Rescheduled in field, we hold the old time      : {rescheduled}")
print("   Customer may be told the wrong day.")
print(f"D. Duplicate bookings from retries                 : {r_prefixed}")
print("   Two engineers dispatched, or a wasted slot. Costs them money.")
print(f"E. Field-only, booked by human advisors            : {len(only_field)}")
print("   Not our bug. Do NOT let it be counted against us.")

total_at_risk = len(confirmed_missing) + cancelled + rescheduled
print(f"\n  customers at real risk (A+B+C): {total_at_risk}")
print(f"  of {len(agent)} bookings = {100*total_at_risk/len(agent):.1f}%")
