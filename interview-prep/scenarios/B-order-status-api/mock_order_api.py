#!/usr/bin/env python3
"""
A deliberately awkward enterprise order API, standing in for what a retailer
actually gives you — as opposed to what their documentation describes.

Standard library only.  Run:  python3 mock_order_api.py     (listens on :8077)

Planted behaviours, all of them things you meet in real deployments:
  * OAuth   — POST /oauth/token, tokens expire after 45 SECONDS.
              (Real ones last an hour; compressed so the refresh bug is
              reachable inside an interview.)
  * Latency — usually 0.2-1.5s, but a 12% tail of 4-6s. The tail is the problem,
              not the average. Voice can't wait 5s.
  * Rate limit — 10 requests per 20s window, then HTTP 429 with Retry-After.
  * Flakiness  — ~7% of reads return HTTP 500.
  * Dirty data — `status` appears as in_transit / IN_TRANSIT / InTransit /
                 in-transit / null / "". Cancelled is spelled BOTH
                 "cancelled" and "canceled". Some orders have no fulfilment
                 object at all; some have TWO shipments with different statuses.
  * PII        — email and phone come back on every response whether you want
                 them or not.
  * Pagination — GET /v2/customers/{id}/orders returns 3 per page.

Endpoints:
  POST /oauth/token                     {"client_id","client_secret"}
  GET  /v2/orders/{order_id}            Bearer token required
  GET  /v2/customers/{cid}/orders?page=N
"""

import json
import random
import time
import uuid
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 8077
TOKEN_TTL_SECONDS = 45
RATE_LIMIT = 10
RATE_WINDOW = 20
ERROR_RATE = 0.07
SLOW_TAIL_RATE = 0.25       # exaggerated so the tail is observable in a short run

random.seed(7)

# ------------------------------------------------------------- fake order data
CARRIERS = ["PostNL", "DHL", "DPD", "GLS"]

# The same logical state, spelled six ways. This is the core of the exercise.
STATUS_VARIANTS = [
    "in_transit", "IN_TRANSIT", "InTransit", "in-transit",
    "shipped", "SHIPPED",
    "delivered", "Delivered", "DELIVERED",
    "processing", "PENDING", "pending",
    "cancelled", "canceled", "CANCELLED",
    "out_for_delivery", "OutForDelivery",
    "returned", "RETURNED",
    None, "",
]

FIRST = ["Sanne", "Daan", "Lotte", "Bram", "Femke", "Jonas", "Anna", "Lukas"]
LAST = ["de Vries", "Jansen", "Bakker", "Visser", "Meyer", "Schmidt", "Koch"]

ORDERS = {}
CUSTOMER_ORDERS = {}

for i in range(1, 201):
    oid = f"NL-{100000 + i}"
    cid = 8800 + (i % 40)
    first, last = random.choice(FIRST), random.choice(LAST)

    shape = random.random()
    if shape < 0.10:
        fulfilment = None                      # no fulfilment object at all
    elif shape < 0.18:
        fulfilment = {"shipments": []}         # object present, empty
    elif shape < 0.30:
        # Split shipment: two parcels, DIFFERENT statuses. What do you tell
        # the customer? This is the judgement call in the scenario.
        fulfilment = {"shipments": [
            {
                "carrier": random.choice(CARRIERS),
                "tracking_code": f"3S{random.randint(10**9, 10**10-1)}",
                "status": random.choice(["delivered", "DELIVERED"]),
                "eta": "2026-07-24",
            },
            {
                "carrier": random.choice(CARRIERS),
                "tracking_code": f"3S{random.randint(10**9, 10**10-1)}",
                "status": random.choice(["in_transit", "IN_TRANSIT", "InTransit"]),
                "eta": random.choice(["2026-08-02", None]),
            },
        ]}
    else:
        fulfilment = {"shipments": [{
            "carrier": random.choice(CARRIERS),
            "tracking_code": f"3S{random.randint(10**9, 10**10-1)}",
            "status": random.choice(STATUS_VARIANTS),
            "eta": random.choice(["2026-07-28", "2026-08-02", "2026-08-11", None]),
        }]}

    order = {
        "id": oid,
        "placed_at": f"2026-07-{random.randint(1, 20):02d}T{random.randint(8,20):02d}:15:00Z",
        "customer": {
            "id": cid,
            "name": f"{first} {last}",
            "email": f"{first.lower()}.{last.split()[-1].lower()}@example.com",
            "phone": f"+3161{random.randint(1000000, 9999999)}",
        },
        "fulfilment": fulfilment,
        "totals": {"currency": "EUR", "gross": round(random.uniform(12, 340), 2)},
    }
    ORDERS[oid] = order
    CUSTOMER_ORDERS.setdefault(cid, []).append(oid)

# ------------------------------------------------------------------- auth state
TOKENS = {}                 # token -> expiry epoch
REQUESTS = deque()          # timestamps, for the rate limiter


def rate_limited():
    now = time.time()
    while REQUESTS and now - REQUESTS[0] > RATE_WINDOW:
        REQUESTS.popleft()
    if len(REQUESTS) >= RATE_LIMIT:
        return True
    REQUESTS.append(now)
    return False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass    # keep the console readable

    # ------------------------------------------------------------- helpers
    def _send(self, code, payload, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _authorised(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return False
        token = auth[7:]
        expiry = TOKENS.get(token)
        if expiry is None:
            return False
        if time.time() > expiry:
            del TOKENS[token]
            return False
        return True

    def _simulate_latency(self):
        if random.random() < SLOW_TAIL_RATE:
            time.sleep(random.uniform(4.0, 6.0))     # the tail that hurts
        else:
            time.sleep(random.uniform(0.2, 1.5))

    # ----------------------------------------------------------------- POST
    def do_POST(self):
        if urlparse(self.path).path != "/oauth/token":
            self._send(404, {"error": "not_found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid_json"})
            return

        if not payload.get("client_id") or not payload.get("client_secret"):
            self._send(401, {"error": "invalid_client",
                             "message": "client_id and client_secret required"})
            return

        token = uuid.uuid4().hex
        TOKENS[token] = time.time() + TOKEN_TTL_SECONDS
        self._send(200, {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": TOKEN_TTL_SECONDS,
        })

    # ------------------------------------------------------------------ GET
    def do_GET(self):
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]

        if not self._authorised():
            self._send(401, {"error": "invalid_token",
                             "message": "Token missing or expired"})
            return

        if rate_limited():
            self._send(429, {"error": "rate_limit_exceeded",
                             "message": f"Max {RATE_LIMIT} requests per {RATE_WINDOW}s"},
                       {"Retry-After": str(RATE_WINDOW)})
            return

        self._simulate_latency()

        if random.random() < ERROR_RATE:
            self._send(500, {"error": "internal_error",
                             "request_id": uuid.uuid4().hex[:12]})
            return

        # GET /v2/orders/{id}
        if len(parts) == 3 and parts[0] == "v2" and parts[1] == "orders":
            order = ORDERS.get(parts[2])
            if not order:
                self._send(404, {"error": "order_not_found"})
                return
            self._send(200, {
                "data": {"order": order},
                "meta": {"request_id": uuid.uuid4().hex[:12]},
            })
            return

        # GET /v2/customers/{cid}/orders?page=N
        if len(parts) == 4 and parts[0] == "v2" and parts[1] == "customers" \
                and parts[3] == "orders":
            try:
                cid = int(parts[2])
            except ValueError:
                self._send(400, {"error": "invalid_customer_id"})
                return
            page = int(parse_qs(parsed.query).get("page", ["1"])[0])
            ids = CUSTOMER_ORDERS.get(cid, [])
            per_page = 3
            start = (page - 1) * per_page
            chunk = ids[start:start + per_page]
            self._send(200, {
                "data": {"orders": [ORDERS[i] for i in chunk]},
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": len(ids),
                    "next_page": page + 1 if start + per_page < len(ids) else None,
                },
                "meta": {"request_id": uuid.uuid4().hex[:12]},
            })
            return

        self._send(404, {"error": "not_found"})


if __name__ == "__main__":
    print(f"Mock order API on http://127.0.0.1:{PORT}")
    print(f"  {len(ORDERS)} orders, token TTL {TOKEN_TTL_SECONDS}s, "
          f"rate limit {RATE_LIMIT}/{RATE_WINDOW}s, error rate {ERROR_RATE:.0%}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
