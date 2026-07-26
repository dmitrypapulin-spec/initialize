#!/usr/bin/env python3
"""
STEP 1 — Look at what the API actually returns, before designing anything.

The equivalent of Scenario A's profiling step. The documentation describes the
happy path; this samples reality. Standard library only.

Run the API first:  python3 mock_order_api.py &
Then:               python3 step1_explore.py
"""

import json
import time
import urllib.error
import urllib.request
from collections import Counter

BASE = "http://127.0.0.1:8077"


def get_token():
    req = urllib.request.Request(
        f"{BASE}/oauth/token",
        data=json.dumps({"client_id": "wonderful", "client_secret": "demo"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def fetch(order_id, token):
    """Return (http_status, payload, elapsed_seconds). Never raises."""
    req = urllib.request.Request(
        f"{BASE}/v2/orders/{order_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r), time.time() - start
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), time.time() - start
    except Exception as e:                                  # noqa: BLE001
        return None, {"error": type(e).__name__, "detail": str(e)}, time.time() - start


print("=" * 70)
print("ORDER API — EXPLORATION")
print("=" * 70)

tok = get_token()
print(f"\nAuth: got token, expires_in = {tok['expires_in']}s")
print("  ^ note the TTL. Anything long-running has to refresh.")
token = tok["access_token"]

# --------------------------------------------------------- sample 25 orders
print("\nSampling 25 orders (pausing to stay under the rate limit)...\n")

statuses = Counter()
shapes = Counter()
codes = Counter()
latencies = []
samples = []

started = time.time()
first_401_at = None

for i in range(1, 26):
    code, payload, elapsed = fetch(f"NL-{100000 + i}", token)
    codes[code] += 1
    if code == 200:
        # Only time successful reads. 401s and 429s short-circuit before the
        # server simulates latency, so including them would flatter the numbers.
        latencies.append(elapsed)
    if code == 401 and first_401_at is None:
        first_401_at = time.time() - started

    if code == 429:
        # Respect the rate limit rather than hammering it.
        time.sleep(6)
        continue
    if code != 200:
        continue

    order = payload["data"]["order"]
    ful = order.get("fulfilment")
    if ful is None:
        shapes["fulfilment missing"] += 1
    elif not ful.get("shipments"):
        shapes["shipments empty"] += 1
    elif len(ful["shipments"]) > 1:
        shapes[f"{len(ful['shipments'])} shipments (split)"] += 1
        for s in ful["shipments"]:
            statuses[repr(s.get("status"))] += 1
    else:
        shapes["1 shipment"] += 1
        statuses[repr(ful["shipments"][0].get("status"))] += 1

    if len(samples) < 3:
        samples.append(order)

    time.sleep(2.2)     # stay under 10 req / 20s

# ------------------------------------------------------------------- report
print("--- HTTP status codes seen ---")
for code, n in codes.most_common():
    label = {200: "OK", 429: "rate limited", 500: "server error",
             401: "auth", None: "client-side failure"}.get(code, "")
    print(f"  {str(code):<6} {n:>3}   {label}")

if first_401_at:
    print(f"\n  !! First 401 after {first_401_at:.0f}s — the token TTL was 45s and")
    print(f"     this script never refreshed it. That is the bug, not the API's.")

print("\n--- Latency (successful reads only) ---")
if latencies:
    ordered = sorted(latencies)
    print(f"  min    {ordered[0]:.2f}s")
    print(f"  median {ordered[len(ordered)//2]:.2f}s")
    print(f"  p90    {ordered[int(len(ordered)*0.9)-1]:.2f}s")
    print(f"  max    {ordered[-1]:.2f}s")
    over_2s = sum(1 for x in latencies if x > 2.0)
    print(f"  over 2s: {over_2s}/{len(latencies)}   <-- the tail, not the average")

print("\n--- Response shapes ---")
for shape, n in shapes.most_common():
    print(f"  {shape:<26} {n:>3}")

print("\n--- Raw `status` values ---")
for st, n in statuses.most_common():
    print(f"  {st:<20} {n:>3}")

print("\n--- One full response, unedited ---")
if samples:
    print(json.dumps(samples[0], ensure_ascii=False, indent=2))

# ---------------------------------------------- deliberately trip the rate limit
# Worth doing on purpose: you want to know the ceiling BEFORE launch day, not
# when the customer moves you from 5% of traffic to 100%.
print("\n--- Rate limit probe: 14 requests back to back ---")
fresh = get_token()["access_token"]
burst = Counter()
retry_after = None
for i in range(14):
    code, payload, _ = fetch(f"NL-{100000 + i + 1}", fresh)
    burst[code] += 1
    if code == 429 and retry_after is None:
        retry_after = payload.get("message")
for code, n in burst.most_common():
    print(f"  {str(code):<6} {n:>3}")
if retry_after:
    print(f"  429 body says: {retry_after}")
    print("  ^ so the ceiling is real. At full volume this is the binding constraint.")

print("\n" + "=" * 70)
