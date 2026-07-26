#!/usr/bin/env python3
"""
Generates the production analytics for Scenario C.

Deterministic, standard library only.  Run:  python3 generate_data.py

Outputs:
  agent_analytics.db   SQLite: conversations, tool_calls, guardrail_events
  transcripts.jsonl    one JSON object per conversation, with turns

There are three independent things wrong in here, starting on three different
dates. That staggering is deliberate — it is what makes them separable.
Do not read the generator before attempting the scenario; read BRIEF.md.
"""

import json
import random
import sqlite3
from datetime import date, datetime, timedelta

random.seed(11)

DB = "agent_analytics.db"
JSONL = "transcripts.jsonl"

START = date(2026, 5, 4)          # Monday
DAYS = 56                         # 8 weeks

MARKETS = {"NL": 0.45, "DE": 0.40, "AT": 0.15}
CHANNELS = {"chat": 0.55, "voice": 0.30, "email": 0.15}

# Baseline intent mix and how well each is handled when nothing is broken.
INTENTS = {
    "order_status":        (0.22, 0.86),
    "billing_question":    (0.20, 0.74),
    "technical_support":   (0.16, 0.62),
    "tariff_change":       (0.12, 0.78),
    "roaming":             (0.10, 0.83),
    "cancel_subscription": (0.09, 0.55),
    "returns":             (0.11, 0.71),
}

ESCALATION_REASONS = [
    "no_answer_found", "tool_failure", "guardrail",
    "customer_requested", "low_confidence",
]

# ----------------------------------------------------------------- the faults
FIBER_LAUNCH_DAY = 27       # new product line, no knowledge written for it
API_BREAK_DAY = 34          # their order API starts 500ing
GUARDRAIL_DAY = 41          # a guardrail rule starts over-firing


def weighted(d):
    r, acc = random.random(), 0.0
    for k, w in d.items():
        acc += w
        if r <= acc:
            return k
    return list(d)[-1]


def pick_intent(day_index):
    """After launch, fiber_bundle takes a growing share of volume."""
    if day_index >= FIBER_LAUNCH_DAY:
        ramp = min(1.0, (day_index - FIBER_LAUNCH_DAY) / 10.0)
        if random.random() < 0.16 * ramp:
            return "fiber_bundle"
    return weighted({k: v[0] for k, v in INTENTS.items()})


conn = sqlite3.connect(DB)
conn.executescript("""
DROP TABLE IF EXISTS conversations;
DROP TABLE IF EXISTS tool_calls;
DROP TABLE IF EXISTS guardrail_events;

CREATE TABLE conversations (
    conversation_id   TEXT PRIMARY KEY,
    started_at        TEXT NOT NULL,
    market            TEXT NOT NULL,
    channel           TEXT NOT NULL,
    language          TEXT NOT NULL,
    intent            TEXT NOT NULL,
    contained         INTEGER NOT NULL,
    escalation_reason TEXT,
    csat              INTEGER,
    duration_seconds  INTEGER,
    turns             INTEGER
);

CREATE TABLE tool_calls (
    call_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    tool_name       TEXT NOT NULL,
    http_status     INTEGER,
    latency_ms      INTEGER,
    error_code      TEXT
);

CREATE TABLE guardrail_events (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    rule_name       TEXT NOT NULL,
    action          TEXT NOT NULL
);
""")

LANG_BY_MARKET = {"NL": "nl", "DE": "de", "AT": "de"}

TOOL_BY_INTENT = {
    "order_status": "get_order_status",
    "billing_question": "get_invoice",
    "tariff_change": "get_subscription",
    "roaming": "get_subscription",
    "cancel_subscription": "get_subscription",
    "returns": "get_order_status",
    "fiber_bundle": "get_availability",
}

conversations, tool_rows, guard_rows, transcripts = [], [], [], []
counter = 0

for day_index in range(DAYS):
    day = START + timedelta(days=day_index)
    weekday = day.weekday()
    base_volume = 260 if weekday < 5 else 110
    volume = int(base_volume * random.uniform(0.9, 1.1))

    for _ in range(volume):
        counter += 1
        cid = f"conv-{counter:06d}"
        market = weighted(MARKETS)
        channel = weighted(CHANNELS)
        intent = pick_intent(day_index)

        hour = random.choices(range(7, 22), weights=[2,4,7,9,10,10,9,8,8,7,6,5,4,3,2])[0]
        started = datetime(day.year, day.month, day.day, hour,
                           random.randint(0, 59), random.randint(0, 59))

        # ---- baseline probability of self-service success
        if intent == "fiber_bundle":
            # FAULT 1: launched with no knowledge base coverage
            p_contained = 0.24
        else:
            p_contained = INTENTS[intent][1]

        reason = None
        tool = TOOL_BY_INTENT.get(intent)
        tool_status, tool_error = None, None

        # ---- FAULT 2: their order API starts failing
        api_broken = (day_index >= API_BREAK_DAY and tool == "get_order_status")
        if api_broken and random.random() < 0.62:
            tool_status, tool_error = 500, "upstream_error"
            p_contained = 0.05
            reason = "tool_failure"

        # ---- FAULT 3: a guardrail begins over-firing on billing intents
        guard_fired = False
        if day_index >= GUARDRAIL_DAY and intent in ("billing_question", "tariff_change"):
            if random.random() < 0.34:
                guard_fired = True
                p_contained = 0.08
                reason = "guardrail"

        contained = 1 if random.random() < p_contained else 0

        if contained:
            reason = None
        elif reason is None:
            if intent == "fiber_bundle":
                reason = random.choices(
                    ["no_answer_found", "low_confidence", "customer_requested"],
                    weights=[0.72, 0.20, 0.08])[0]
            else:
                reason = random.choices(
                    ESCALATION_REASONS, weights=[0.30, 0.06, 0.06, 0.34, 0.24])[0]

        # ---- csat: only ~30% respond; escalations skew low
        csat = None
        if random.random() < 0.30:
            csat = random.choices([1,2,3,4,5],
                                  weights=[0.04,0.06,0.14,0.34,0.42])[0] if contained \
                   else random.choices([1,2,3,4,5],
                                  weights=[0.30,0.28,0.22,0.14,0.06])[0]

        turns = random.randint(3, 9) if contained else random.randint(4, 14)
        duration = turns * random.randint(18, 55)

        conversations.append((
            cid, started.isoformat(sep=" "), market, channel,
            LANG_BY_MARKET[market], intent, contained, reason, csat, duration, turns,
        ))

        # ---- tool calls
        if tool:
            if tool_status is None:
                tool_status = 200
                latency = random.randint(180, 1400)
            else:
                latency = random.randint(2000, 9000)
            tool_rows.append((cid, tool, tool_status, latency, tool_error))
            # a second lookup sometimes
            if random.random() < 0.18:
                s = 500 if (api_broken and random.random() < 0.62) else 200
                tool_rows.append((cid, tool, s,
                                  random.randint(180, 1400),
                                  "upstream_error" if s == 500 else None))

        # ---- guardrail events
        if guard_fired:
            guard_rows.append((cid, "payment_commitment", "block_and_escalate"))
        elif random.random() < 0.04:
            guard_rows.append((cid, random.choice(
                ["competitor_mention", "medical_advice", "legal_advice"]), "soft_warn"))

        # ---- transcript
        if intent == "fiber_bundle" and not contained:
            last = ("agent", "Daar kan ik helaas geen informatie over vinden. "
                             "Ik verbind u door met een collega.")
        elif reason == "tool_failure":
            last = ("agent", "Het systeem reageert op dit moment niet. "
                             "Ik zet u door naar een medewerker.")
        elif reason == "guardrail":
            last = ("agent", "Hier kan ik geen uitspraak over doen. "
                             "Een collega neemt dit met u op.")
        elif contained:
            last = ("agent", "Fijn dat ik u kon helpen. Nog iets anders?")
        else:
            last = ("agent", "Ik verbind u door met een collega.")

        transcripts.append({
            "conversation_id": cid,
            "started_at": started.isoformat(sep=" "),
            "market": market,
            "intent": intent,
            "contained": bool(contained),
            "escalation_reason": reason,
            "turns": [
                {"role": "customer", "text": "Goedendag, ik heb een vraag."},
                {"role": "agent", "text": "Natuurlijk, waar kan ik u mee helpen?"},
                {"role": last[0], "text": last[1]},
            ],
        })

conn.executemany(
    "INSERT INTO conversations VALUES (?,?,?,?,?,?,?,?,?,?,?)", conversations)
conn.executemany(
    "INSERT INTO tool_calls (conversation_id, tool_name, http_status, latency_ms, error_code)"
    " VALUES (?,?,?,?,?)", tool_rows)
conn.executemany(
    "INSERT INTO guardrail_events (conversation_id, rule_name, action) VALUES (?,?,?)",
    guard_rows)
conn.commit()

with open(JSONL, "w", encoding="utf-8") as f:
    for t in transcripts:
        f.write(json.dumps(t, ensure_ascii=False) + "\n")

total = len(conversations)
contained_n = sum(c[6] for c in conversations)
first_28 = [c for c in conversations if c[1] < (START + timedelta(days=28)).isoformat()]
last_14 = [c for c in conversations if c[1] >= (START + timedelta(days=42)).isoformat()]

print(f"Wrote {DB} and {JSONL}")
print(f"  conversations   : {total}")
print(f"  tool_calls      : {len(tool_rows)}")
print(f"  guardrail_events: {len(guard_rows)}")
print(f"  overall containment    : {100*contained_n/total:.1f}%")
print(f"  first 4 weeks          : {100*sum(c[6] for c in first_28)/len(first_28):.1f}%")
print(f"  last 2 weeks           : {100*sum(c[6] for c in last_14)/len(last_14):.1f}%")
conn.close()
