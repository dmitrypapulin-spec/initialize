#!/usr/bin/env python3
"""
Generates the two datasets for Scenario D.

Deterministic, standard library only.  Run:  python3 generate_data.py

Outputs:
  appointments_export.csv   the customer's field-service system (source of record)
  agent_bookings.json       what our agent believes it booked

They should reconcile. They don't. Don't read this file before attempting the
scenario — read BRIEF.md.
"""

import csv
import json
import random
from datetime import datetime, timedelta

random.seed(23)

CSV_OUT = "appointments_export.csv"
JSON_OUT = "agent_bookings.json"

START = datetime(2026, 10, 12, 8, 0)     # DST in NL ends Sun 25 Oct 2026
N = 3000

CITIES = ["Amsterdam", "Rotterdam", "Utrecht", "Eindhoven", "Groningen",
          "Den Haag", "Tilburg", "Almere", "Breda", "Nijmegen"]
SLOTS = ["08:00-10:00", "10:00-12:00", "13:00-15:00", "15:00-17:00", "17:00-19:00"]
TYPES = ["installation", "repair", "survey", "upgrade"]

FIRST = ["Sanne", "Daan", "Lotte", "Bram", "Femke", "Jonas", "Anna", "Lukas",
         "Noor", "Tim", "Eva", "Ruben"]
LAST = ["de Vries", "Jansen", "Bakker", "Visser", "Meyer", "Smit", "Mulder"]


def amsterdam_offset(dt):
    """CEST (+2) until 25 Oct 2026 03:00, CET (+1) after. DST ends that Sunday."""
    return 2 if dt < datetime(2026, 10, 25, 3, 0) else 1


bookings = []      # what the agent recorded
rows = []          # what the field-service system holds

for i in range(N):
    ref = f"APT-{200000 + i}"
    local = START + timedelta(
        days=random.randint(0, 27),
        hours=random.choice([0, 2, 5, 7, 9]),
        minutes=random.choice([0, 30]),
    )
    city = random.choice(CITIES)
    kind = random.choice(TYPES)
    cust_id = 40000 + random.randint(0, 2400)
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"

    offset = amsterdam_offset(local)
    utc = local - timedelta(hours=offset)

    # ---- the agent records everything in UTC, with an ISO timestamp
    agent_record = {
        "booking_ref": ref,
        "customer_id": cust_id,
        "customer_name": name,
        "scheduled_utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "job_type": kind,
        "city": city,
        "booked_via": random.choice(["chat", "voice"]),
        "confirmed_to_customer": True,
    }

    # ---- the field system exports LOCAL time, in a different format, no timezone
    slot = next((s for s in SLOTS
                 if int(s[:2]) <= local.hour < int(s.split("-")[1][:2])), SLOTS[-1])
    field_row = {
        "appointment_ref": ref,
        "cust_no": str(cust_id),
        "date": local.strftime("%d/%m/%Y"),
        "time_slot": slot,
        "start_local": local.strftime("%H:%M"),
        "type": kind,
        "region": city,
        "status": "scheduled",
    }
    bookings.append(agent_record)
    rows.append(field_row)

# =============================================================== the faults

# FAULT 1 — retry without idempotency. ~impacts a burst on one afternoon.
# The agent booked the same slot twice; the field system has both.
dupes = random.sample(range(N), 84)
for idx in dupes:
    src = bookings[idx]
    clone = dict(src)
    clone["booking_ref"] = src["booking_ref"].replace("APT-", "APT-R")
    bookings.append(clone)
    r = dict(rows[idx])
    r["appointment_ref"] = clone["booking_ref"]
    rows.append(r)

# FAULT 2 — silent pagination truncation. The export stopped at a page boundary,
# so the LAST chunk of the field-service export is simply missing.
# The agent still thinks these are booked and told the customer so.
rows.sort(key=lambda r: r["appointment_ref"])
TRUNCATED = 137
missing_from_field = rows[-TRUNCATED:]
rows = rows[:-TRUNCATED]

# FAULT 3 — appointments in the field system the agent never made
# (human advisors booked them directly). Not our bug, but they show up
# as unreconciled and will be blamed on us.
for i in range(96):
    local = START + timedelta(days=random.randint(0, 27),
                              hours=random.choice([0, 2, 5, 7]))
    rows.append({
        "appointment_ref": f"APT-M{300000 + i}",
        "cust_no": str(40000 + random.randint(0, 2400)),
        "date": local.strftime("%d/%m/%Y"),
        "time_slot": random.choice(SLOTS),
        "start_local": local.strftime("%H:%M"),
        "type": random.choice(TYPES),
        "region": random.choice(CITIES),
        "status": "scheduled",
    })

# FAULT 4 — genuine reschedules the agent doesn't know about.
# The field system moved the appointment; our record is stale.
for r in random.sample(rows, 61):
    if r["appointment_ref"].startswith("APT-M"):
        continue
    d = datetime.strptime(r["date"], "%d/%m/%Y")
    r["date"] = (d + timedelta(days=random.choice([1, 2, 3, 7]))).strftime("%d/%m/%Y")
    r["status"] = "rescheduled"

# FAULT 5 — a handful cancelled in the field system, still 'confirmed' with us
for r in random.sample([x for x in rows if x["status"] == "scheduled"], 43):
    r["status"] = "cancelled"

random.shuffle(rows)
random.shuffle(bookings)

with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
    w.writeheader()
    w.writerows(rows)

with open(JSON_OUT, "w", encoding="utf-8") as f:
    json.dump({"exported_at": "2026-11-09T06:00:00Z",
               "source": "wonderful-agent",
               "bookings": bookings}, f, ensure_ascii=False, indent=1)

print(f"Wrote {CSV_OUT}  ({len(rows)} rows, semicolon-delimited)")
print(f"Wrote {JSON_OUT} ({len(bookings)} bookings)")
print(f"  difference: {len(bookings) - len(rows):+d}")
