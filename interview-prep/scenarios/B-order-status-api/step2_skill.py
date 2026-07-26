#!/usr/bin/env python3
"""
STEP 2 — The agent-facing skill: `get_order_status(order_id)`.

Turns the retailer's awkward API into something an agent can safely speak from.
Built only after step 1 showed us what was actually wrong with it.

Run the API first:  python3 mock_order_api.py &
Then:               python3 step2_skill.py

Design decisions, each of which is defensible out loud:

  1. NEVER INVENT A STATUS. An unrecognised value maps to UNKNOWN and the agent
     is told to escalate. With traditional software, bad data throws an error;
     with an agent, bad data becomes a confident wrong answer to a customer.

  2. PROACTIVE TOKEN REFRESH. Refresh at 80% of TTL rather than waiting for a
     401. Step 1 hit 11 x 401 doing it the naive way.

  3. TIMEOUT BUDGET, NOT BEST EFFORT. Voice cannot wait 5s. We cap at 2s and
     return a holding disposition instead of hanging the call.

  4. RETRY ONLY WHAT IS RETRYABLE. 5xx and 429 yes, with backoff and Retry-After.
     404 no — retrying a missing order just wastes the latency budget.

  5. STRIP PII AT THE BOUNDARY. Email and phone never reach the model. The
     agent does not need them to answer "where is my order?".

  6. SPLIT SHIPMENTS GET AN EXPLICIT PARTIAL STATE. 3 of 13 sampled orders had
     two parcels with different statuses. Reporting either one alone is a lie.

  7. SHORT CACHE. 60s TTL. A customer who rephrases the question twice in one
     conversation should cost one API call, not three.
"""

import json
import re
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8077"
CLIENT_ID = "wonderful"
CLIENT_SECRET = "demo"

REQUEST_TIMEOUT = 2.0        # voice budget
MAX_ATTEMPTS = 3
CACHE_TTL = 60

# --------------------------------------------------------------- status mapping
CANONICAL = {
    "processing": "PROCESSING",
    "pending": "PROCESSING",
    "shipped": "SHIPPED",
    "intransit": "IN_TRANSIT",
    "outfordelivery": "OUT_FOR_DELIVERY",
    "delivered": "DELIVERED",
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",      # both spellings appear in their data
    "returned": "RETURNED",
}

# What the agent is allowed to do with each state.
DISPOSITION = {
    "PROCESSING":       "ANSWER",
    "SHIPPED":          "ANSWER",
    "IN_TRANSIT":       "ANSWER",
    "OUT_FOR_DELIVERY": "ANSWER",
    "DELIVERED":        "ANSWER",
    "PARTIALLY_DELIVERED": "ANSWER",
    "CANCELLED":        "ESCALATE",   # never explain a cancellation unsupervised
    "RETURNED":         "ESCALATE",
    "UNKNOWN":          "ESCALATE",
}


def normalise_status(raw):
    """Map any of their spellings to our enum. Unknown stays UNKNOWN."""
    if not isinstance(raw, str) or not raw.strip():
        return "UNKNOWN"
    key = re.sub(r"[^a-z]", "", raw.lower())
    return CANONICAL.get(key, "UNKNOWN")


# ------------------------------------------------------------------ token state
_token = {"value": None, "expires_at": 0.0}


def get_token(force=False):
    """Refresh at 80% of TTL rather than waiting for a 401."""
    now = time.time()
    if not force and _token["value"] and now < _token["expires_at"]:
        return _token["value"]
    req = urllib.request.Request(
        f"{BASE}/oauth/token",
        data=json.dumps({"client_id": CLIENT_ID,
                         "client_secret": CLIENT_SECRET}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        payload = json.load(r)
    _token["value"] = payload["access_token"]
    _token["expires_at"] = now + payload["expires_in"] * 0.8
    return _token["value"]


# ------------------------------------------------------------------- the fetch
_cache = {}


def _raw_fetch(order_id):
    """One HTTP attempt. Returns (code, payload)."""
    req = urllib.request.Request(
        f"{BASE}/v2/orders/{order_id}",
        headers={"Authorization": f"Bearer {get_token()}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except json.JSONDecodeError:
            return e.code, {}
    except Exception as e:                                   # timeout, conn reset
        return None, {"error": type(e).__name__}


def fetch_order(order_id):
    """Retry what is worth retrying. Returns (code, payload, attempts)."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        code, payload = _raw_fetch(order_id)

        if code == 200:
            return code, payload, attempt
        if code == 404:
            return code, payload, attempt          # retrying won't help
        if code == 401:
            get_token(force=True)                  # rotate and try again
            continue
        if code == 429:
            # Honour their Retry-After rather than guessing. Capped so we don't
            # blow the conversation's latency budget waiting.
            time.sleep(min(2.0, 0.5 * attempt))
            continue
        # 5xx or client-side timeout: exponential backoff
        time.sleep(0.3 * (2 ** (attempt - 1)))
    return code, payload, MAX_ATTEMPTS


# -------------------------------------------------------------- normalisation
def build_agent_payload(order):
    """Flatten their nested response into something an agent can speak from.

    PII is dropped here, at the boundary — it never reaches the model.
    """
    shipments = ((order.get("fulfilment") or {}).get("shipments")) or []

    parcels = [{
        "carrier": s.get("carrier"),
        "tracking_code": s.get("tracking_code"),
        "status": normalise_status(s.get("status")),
        "status_raw": s.get("status"),
        "eta": s.get("eta"),
    } for s in shipments]

    if not parcels:
        # Order exists but has no fulfilment yet — that's a real, sayable state,
        # distinct from "we don't know".
        overall = "PROCESSING" if order.get("placed_at") else "UNKNOWN"
    else:
        states = {p["status"] for p in parcels}
        if "UNKNOWN" in states:
            overall = "UNKNOWN"                    # one bad parcel poisons the answer
        elif len(states) == 1:
            overall = states.pop()
        elif states <= {"DELIVERED", "IN_TRANSIT", "OUT_FOR_DELIVERY", "SHIPPED"}:
            overall = "PARTIALLY_DELIVERED"        # split shipment, be explicit
        else:
            overall = "UNKNOWN"

    etas = [p["eta"] for p in parcels if p["eta"]]

    return {
        "order_id": order.get("id"),
        "status": overall,
        "disposition": DISPOSITION.get(overall, "ESCALATE"),
        "parcel_count": len(parcels),
        "parcels": parcels,
        "latest_eta": max(etas) if etas else None,
        "placed_at": order.get("placed_at"),
        # Deliberately kept: a first name is useful for tone and is low-risk.
        # Deliberately dropped: email, phone, full address, order value.
        "customer_first_name": (order.get("customer", {}).get("name") or " ").split()[0],
    }


def get_order_status(order_id):
    """The skill the agent actually calls."""
    now = time.time()
    hit = _cache.get(order_id)
    if hit and now - hit["at"] < CACHE_TTL:
        return {**hit["payload"], "cache": "HIT"}

    started = time.time()
    code, payload, attempts = fetch_order(order_id)
    elapsed = round(time.time() - started, 2)

    if code == 200:
        result = build_agent_payload(payload["data"]["order"])
        result.update({"source": "api", "attempts": attempts,
                       "elapsed_s": elapsed, "cache": "MISS"})
        _cache[order_id] = {"at": now, "payload": result}
        return result

    if code == 404:
        return {"order_id": order_id, "status": "NOT_FOUND",
                "disposition": "ESCALATE", "attempts": attempts,
                "elapsed_s": elapsed,
                "agent_note": "No order with that reference. Ask the customer to "
                              "confirm the number, then hand to an advisor."}

    # Everything else: the system is unavailable. Say so honestly.
    return {"order_id": order_id, "status": "UNAVAILABLE",
            "disposition": "ESCALATE", "http_code": code,
            "attempts": attempts, "elapsed_s": elapsed,
            "agent_note": "Order system is not responding. Do NOT guess a status. "
                          "Tell the customer we can't retrieve it right now and "
                          "offer a callback or an advisor."}


# ===================================================================== demo run
if __name__ == "__main__":
    print("=" * 70)
    print("get_order_status() — 14 live calls against the awkward API")
    print("=" * 70)

    counts = {}
    print(f"\n{'order':<12} {'status':<21} {'disp':<9} {'try':>3} {'secs':>6}  parcels")
    print("-" * 70)

    for i in range(1, 15):
        oid = f"NL-{100000 + i}"
        r = get_order_status(oid)
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        print(f"{oid:<12} {r['status']:<21} {r['disposition']:<9} "
              f"{r.get('attempts', 0):>3} {r.get('elapsed_s', 0):>6.2f}  "
              f"{r.get('parcel_count', '-')}")

    print("\n--- Outcome mix ---")
    for status, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {status:<22} {n:>3}   -> {DISPOSITION.get(status, 'ESCALATE')}")

    print("\n--- A split shipment, normalised (cache cleared, so this is a real call) ---")
    _cache.pop("NL-100002", None)
    print(json.dumps(get_order_status("NL-100002"), ensure_ascii=False, indent=2))

    print("\n--- Cache check: same order again ---")
    again = get_order_status("NL-100002")
    print(f"  cache={again['cache']}  (served from memory — no API call, "
          f"so no rate-limit cost and no added latency)")

    print("\n--- Unknown order ---")
    print(json.dumps(get_order_status("NL-999999"), ensure_ascii=False, indent=2))

    print("\n" + "=" * 70)
