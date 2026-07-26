# 01 — Technical Primer

The invite names the checklist explicitly: **APIs, databases, JSON data, ETLs**. This file covers those
plus the AI-agent layer and the CX metrics language, because a Wonderful deployment sits on all four.

**Every entry follows the same three-part shape:**

1. **What it is** — plain explanation, no prior knowledge assumed
2. **Where it shows up** — the concrete Wonderful deployment situation
3. **🗣 Say this** — a sentence you can actually deliver in the room

Don't memorise the sentences word for word — you'll sound like you're reciting. Read them until the
*shape* of the thinking is yours. The goal is that when someone says "the order API is rate-limited,"
you feel something specific, not a blank.

---

# Part 1 — APIs

## 1.1 What an API is

**What it is.** An API is how one piece of software asks another for something, in a format both
agreed on in advance. Think of a restaurant: the menu is the API. You don't go into the kitchen, you
don't need to know how the dish is made — you order item #14, and item #14 arrives. The menu is a
contract. If the kitchen renames item #14 without telling you, your order breaks.

That last sentence is the whole reason APIs matter in your job. **Integrations don't break because
software is fragile; they break because one side changed the contract.**

**Where it shows up.** A Wonderful agent that answers "where is my order?" doesn't have the order
data. It asks the retailer's order-management system through an API. Every meaningful agent capability
is an API call to a customer system: CRM, ticketing, OMS, billing.

**🗣 Say this:** *"So the agent doesn't hold that data itself — it's calling out to their system at
conversation time. Which means the agent's reliability is capped by that system's reliability."*

> That second sentence is the insight. Most candidates describe the API. Few point out that **you have
> just inherited someone else's uptime as your own quality metric.** That's a deployment-strategist
> observation, and it's the kind of thing that gets remembered.

---

## 1.2 REST, endpoints, methods

**What it is.** REST is the most common convention for web APIs. Two ideas:

- **Endpoint** — a URL identifying a thing: `https://api.retailer.com/v2/orders/12345`
- **Method** — the verb, what you want done to it:

| Method | Meaning | Risk level |
|---|---|---|
| `GET` | Read it | Safe — repeating does no harm |
| `POST` | Create it | Dangerous to repeat — two refunds |
| `PUT` / `PATCH` | Update it | Medium |
| `DELETE` | Remove it | Obvious |

Notice `/v2/` in that URL. That's a **version**. Providers version their APIs so they can change the
contract without breaking existing callers. When someone says "they're deprecating v2 in March,"
that's a migration on your project plan.

**Where it shows up.** Read-only versus write access is the single biggest scoping lever you have.
`GET /orders/{id}` (read) is easy to approve, low risk, fast to launch. `POST /refunds` (write) needs
security review, legal sign-off, and error handling for "what if it fires twice."

**🗣 Say this:** *"For phase one, can we scope the agent to read-only endpoints? Order lookup, status,
tracking. That gets us live and proving value while the write path — refunds, cancellations — goes
through their security review in parallel, instead of blocking on it."*

> **This is the highest-leverage sentence in this entire document.** It shows technical understanding
> (read vs write), delivery instinct (unblock the critical path), and risk awareness — in one breath.
> There is almost always a place to use it. Have it loaded.

---

## 1.3 Authentication: API keys vs OAuth

**What it is.** The API needs to know who's calling.

- **API key** — one long secret string sent with each request. Simple. Like a building key card.
- **OAuth** — you exchange credentials for a short-lived **access token** (say, 1 hour), and refresh it
  when it expires. More secure, more moving parts. Like a visitor badge that must be re-issued hourly.

**Where it shows up.** Two things reliably bite deployments. First, **the token-refresh bug**: it works
all afternoon, then everything 401s at hour boundaries because refresh wasn't implemented. Second,
**credentials are a schedule risk** — the customer's security team can take three weeks to issue
production credentials, and no amount of engineering speed compresses that.

**🗣 Say this:** *"What's the auth model, and — more importantly — who on the customer side issues
production credentials, and how long does that take? I've seen that be the actual critical path more
often than the build."*

> Asking *who issues them and how long* rather than just *what's the auth* is the difference between
> a technical question and a **delivery** question. You're interviewing for the delivery role.

---

## 1.4 Status codes

**What it is.** Every API response carries a number saying how it went. Learn the families and four
specifics — this is genuinely enough:

| Code | Meaning | What you do |
|---|---|---|
| `2xx` | Success | Nothing |
| `4xx` | **You** did something wrong | Fix the request — retrying won't help |
| `401` | Not authenticated | Token expired or bad credentials |
| `403` | Authenticated, not allowed | Permissions/scope problem |
| `404` | Not found | Wrong ID, or the record genuinely isn't there |
| `429` | **Too many requests** | Rate limited — back off and retry |
| `5xx` | **They** did something wrong | Their server broke — retry, then fall back |

**The distinction that matters: 4xx is your fault, 5xx is theirs.** It tells you who to talk to. And it
tells you whether retrying is sensible — retrying a `404` is pointless, retrying a `503` is correct.

**Where it shows up.** In production monitoring, a spike in one code is a diagnosis. `429`s mean you
outgrew your rate limit — likely a volume increase. `401`s mean credentials rotated. `500`s mean the
customer changed something and didn't tell you.

**🗣 Say this:** *"Before I theorise — can we look at the error codes by type? If it's 429s we have a
volume problem, if it's 401s something rotated, if it's 500s it's on their side. Those are three
completely different conversations."*

---

## 1.5 Rate limits

**What it is.** A cap on how often you may call: "1,000 requests per minute." Exceed it and you get
`429`s. It exists to protect their infrastructure from you.

**The response is exponential backoff:** wait 1s, retry; wait 2s, retry; wait 4s, retry. Backing off
progressively rather than hammering, which makes congestion worse. If you say "exponential backoff"
correctly and naturally, you sound experienced.

**Where it shows up.** This is a **launch-day** failure mode, and a nasty one. Pilot with 5% of traffic
sits under the limit comfortably. Go to 100% and you hit the ceiling — at exactly the moment everyone
is watching. Worse: rate limits are usually per-account, so your agent may be competing with the
customer's *own* internal systems for the same budget.

**🗣 Say this:** *"What's the rate limit on that endpoint, and is it per-account or per-integration? If
we're sharing a quota with their internal systems, our headroom at full volume is smaller than the
pilot suggests — and I'd rather find that in week two than on launch day."*

---

## 1.6 Timeouts, retries, idempotency

**What it is.** Three linked ideas.

- **Timeout** — how long you wait before giving up. Critical in voice: on a phone call, six seconds of
  silence is unacceptable. The agent needs an answer in ~2s or it must say something holding.
- **Retry** — trying again after failure. Sensible for `5xx` and `429`, pointless for `404`.
- **Idempotency** — an operation safe to repeat. Reading an order twice is harmless. **Issuing a refund
  twice is not.** So write operations carry an *idempotency key* — a unique ID per intended action, so
  if the same request arrives twice the server processes it once.

**Where it shows up.** The classic production incident: the refund API is slow, the call times out, the
system retries, and the customer gets refunded twice. The refund actually succeeded — the *response*
was lost. This is one of the most common real integration bugs in existence.

**🗣 Say this:** *"For any write operation we need idempotency keys. Otherwise a timeout plus a retry
means a double refund — and the failure mode is silent, because from our side it just looked like the
first call failed."*

> The "silent" clause is what makes this sound lived-in rather than recited.

---

## 1.7 Pagination

**What it is.** An endpoint won't return 50,000 records at once. It returns 100 plus a pointer to the
next batch. You loop until there's no pointer left.

**Where it shows up.** The bug is always the same: someone tests with a small customer, gets one page,
ships it. A large customer arrives and the agent silently sees only the first 100 records. **It doesn't
error — it just quietly answers from partial data**, which is far worse than crashing.

**🗣 Say this:** *"Is that endpoint paginated? I want to be sure we're pulling all of it, not the first
page — that failure is silent, and it looks like a hallucination rather than an integration bug, so
it burns a lot of trust before anyone diagnoses it."*

---

## 1.8 Webhooks: push vs pull

**What it is.** The direction of information matters.

- **Pull (polling)** — you ask repeatedly: "any updates? any updates?" Simple, wasteful, laggy.
- **Push (webhook)** — they call *you* when something changes. Efficient, real-time, but you must
  expose an endpoint, handle duplicates, and cope with missed deliveries.

**Where it shows up.** "How does the agent know an order shipped?" If polling every 15 minutes, the
agent can be 15 minutes stale — and confidently tell a customer their parcel hasn't shipped when it
has. Freshness requirements should be driven by the *conversation*, not by engineering convenience.

**🗣 Say this:** *"Is that push or pull? If we're polling on a schedule, I want to know the staleness
window, because the agent will state stale data as fact — and a confidently wrong answer damages trust
more than saying 'let me check.'"*

> **"Push or pull?"** is possibly the highest signal-per-word question available to you. It's short,
> it's technical, it's correct, and it opens a real design conversation.

---

# Part 2 — Databases

## 2.1 Relational vs document

**What it is.**

- **Relational (SQL)** — tables with fixed columns, like linked spreadsheets. Postgres, MySQL,
  SQLite. Strong structure; every row has the same shape.
- **Document (NoSQL)** — collections of flexible JSON-ish records. MongoDB, DynamoDB. Records can
  differ from each other.

**The tradeoff:** relational guarantees consistent shape, which makes it queryable and safe. Document
tolerates messy, evolving shapes, which makes it flexible and dangerous. Enterprises typically hold
core records (customers, orders) relationally, and logs/events as documents.

**Where it shows up.** Conversation logs and transcripts are usually document/JSON. Customer and order
records are usually relational. You'll frequently need to join across both to answer "which customers
escalated, and what were they trying to do?"

**🗣 Say this:** *"Is the conversation data in the same store as the order data, or do we need to join
across systems? That changes how quickly I can answer the question you're actually asking."*

---

## 2.2 Schema, keys, joins

**What it is.**

- **Schema** — the shape: what tables, what columns, what types. "The schema changed" means the shape
  changed, which means things that read it may break.
- **Primary key** — the unique ID for a row. `order_id` in the orders table.
- **Foreign key** — a column pointing at another table's primary key. `customer_id` in orders points
  at the customers table. **This is how tables link.**
- **Join** — combining tables using those links. "Show me each order *with* the customer's country."

**Where it shows up.** The most common request you'll get: *"Which conversations escalated, and what
were those customers asking about?"* That's escalations joined to conversations joined to transcripts.
Being able to describe that as a join — even without writing perfect SQL — is real fluency.

**🗣 Say this:** *"So conversations link to customers by customer_id, and escalations link to
conversations by conversation_id. I'd join those three and segment by intent to see whether the
escalations cluster anywhere."*

---

## 2.3 Enough SQL

You will not be asked to write elaborate SQL. You may well be asked to *look* at data. This is enough
to be genuinely useful — and honestly, it covers most real analysis:

```sql
-- The workhorse: count by category, biggest first.
-- "Where are the escalations concentrated?"
SELECT intent, COUNT(*) AS n
FROM conversations
WHERE escalated = 1
GROUP BY intent
ORDER BY n DESC;

-- A rate, not a count. Rates are almost always the right question.
-- 100 escalations out of 10,000 is fine; out of 150 is a fire.
SELECT intent,
       COUNT(*) AS total,
       SUM(escalated) AS escalations,
       ROUND(100.0 * SUM(escalated) / COUNT(*), 1) AS escalation_pct
FROM conversations
GROUP BY intent
HAVING total > 50            -- ignore tiny samples; they're noise
ORDER BY escalation_pct DESC;

-- Change over time. "When did this start?" is usually the fastest route to why.
SELECT DATE(started_at) AS day,
       ROUND(100.0 * SUM(escalated) / COUNT(*), 1) AS escalation_pct
FROM conversations
GROUP BY day
ORDER BY day;
```

**The three moves that solve most problems: count by category, convert to a rate, then split by time.**
"When did it start?" almost always leads straight to "what changed then?"

**🗣 Say this:** *"Let me segment before I theorise. I want escalation *rate* by intent, not raw counts —
and then the same thing by day, because if there's a step change on a specific date, something shipped
that day and that's my answer."*

---

## 2.4 Indexes

**What it is.** A lookup structure that makes searching a column fast — like a book's index versus
reading every page. Without one, the database scans every row.

You need exactly one insight: **it's the difference between a query taking 5ms and 30 seconds.** When
someone says "that query is slow," "is that column indexed?" is a legitimate first question.

**Where it shows up.** Rarely your problem directly — but it explains why the customer's API is slow,
and it's a real answer to "can they make it faster?"

**🗣 Say this:** *"If lookup latency is the blocker, is it an indexing issue on their side or genuine
compute? One's a quick fix for their DBA, the other means we design around the latency with caching."*

---

# Part 3 — JSON

## 3.1 JSON and nesting

**What it is.** The standard format for passing structured data between systems. Two building blocks:
**objects** `{key: value}` and **arrays** `[a, b, c]`, nested arbitrarily.

```json
{
  "order_id": "A-1029",
  "customer": { "id": 55, "country": "NL" },
  "items": [
    { "sku": "X1", "qty": 2 },
    { "sku": "Y7", "qty": 1 }
  ],
  "shipment": { "status": "in_transit", "eta": "2026-08-02" }
}
```

Reading a nested value is a path: `shipment.status` → `"in_transit"`. That dotted notation is how
people talk about it, and using it correctly is a small, cheap credibility signal.

**Where it shows up.** Every API response. The recurring real-world pain: **the value you need is
buried three levels down and inconsistently present.** Sometimes `shipment` is missing entirely.
Sometimes `status` is `"in_transit"`, sometimes `"IN_TRANSIT"`, sometimes `"InTransit"`, sometimes
`null`. That inconsistency is the actual work.

**🗣 Say this:** *"Before we design the agent's response, I want to see 20 real payloads — not the
sample in the docs. What I care about is which fields are actually always present, and whether the
status values are consistent. In my experience the docs describe the happy path and the real data
has four spellings of 'shipped'."*

---

## 3.2 JSONL

**What it is.** JSON Lines — one complete JSON object per line, no wrapping array.

```
{"id": 1, "text": "hello"}
{"id": 2, "text": "world"}
```

Why it exists: you can stream it and process one record at a time, rather than loading a 10GB file
into memory. It's the default for logs, transcripts, and bulk knowledge-base exports.

**🗣 Say this:** *"If it's JSONL I can stream it and profile it without loading the whole thing —
useful when the export is large and I just want to know what's in it."*

---

## 3.3 Schema validation, and why "shape changed" breaks agents

**What it is.** Checking incoming data matches the expected shape *before* using it — required fields
present, types correct, enums within the allowed set.

**Where it shows up — and this is important for agents specifically.** A traditional integration that
gets an unexpected shape throws an error. **An LLM agent that gets an unexpected shape often carries on
and improvises.** It sees `status: null` and produces a plausible sentence anyway. The failure is
silent and reads to the customer as a hallucination.

**🗣 Say this:** *"I'd validate the payload before it reaches the model. If a required field is missing,
I want the agent to say 'I can't retrieve that right now, let me get you to someone who can' — not to
receive a null and improvise. With traditional software, bad data throws an error; with an agent, bad
data becomes a confident wrong answer."*

> **Learn this one properly.** It is the single sharpest AI-specific insight in this primer, and it's
> the kind of thing that separates someone who understands *agent* deployments from someone who
> understands software deployments.

---

# Part 4 — ETL

## 4.1 ETL vs ELT

**What it is.** Moving data from where it lives to where you need it.

- **Extract** — pull it out of the source
- **Transform** — clean, reshape, deduplicate, standardise
- **Load** — put it in the destination

**ETL** transforms before loading; **ELT** loads raw first and transforms in place. Don't agonise over
the distinction — knowing the three letters and that transform is where the work is puts you ahead.

**Where it shows up.** Getting a customer's knowledge base into Wonderful's knowledge management is an
ETL job. Extract the help-centre export, transform (strip HTML, deduplicate, detect language, drop
stale articles), load into the knowledge store. **This is Scenario A. Go read it after this file.**

**🗣 Say this:** *"This is really an ETL problem. The extract is easy — they'll give us an export. The
load is easy. The transform is where the project actually lives, and it's where the timeline risk is,
because we don't know how bad the data is until we look."*

---

## 4.2 Batch vs streaming, and freshness

**What it is.**

- **Batch** — runs on a schedule. Nightly, hourly. Simple, cheap, laggy.
- **Streaming** — continuous, near-real-time. Complex, expensive, fresh.

The question is never "which is better," it's **"how stale can this data be before it causes a wrong
answer to a customer?"** Return policy: nightly is fine, it changes quarterly. Order status: nightly
is catastrophic, it changes hourly.

**Where it shows up.** Every knowledge and integration decision. Let the *conversation* set the
freshness requirement, not the other way round.

**🗣 Say this:** *"What's the acceptable staleness here? Policy content can be a nightly batch. Order
status can't — if a customer's parcel moved an hour ago and we're working from last night's snapshot,
we'll confidently tell them the wrong thing. So those are two different pipelines with different SLAs."*

> Note the move: you turned a technical choice into a **customer-experience** argument. That is exactly
> the register a deployment strategist should operate in.

---

## 4.3 Idempotent loads, incremental sync, CDC

**What it is.**

- **Idempotent load** — re-running the job produces the same result, not duplicates. Achieved by
  *upserting* on a stable key rather than blindly inserting.
- **Incremental sync** — only move what changed since last run, rather than everything.
- **CDC (Change Data Capture)** — the source system emits a stream of changes as they happen. The
  sophisticated version of incremental sync.

**Where it shows up.** A knowledge sync that isn't idempotent produces duplicate articles every night.
Duplicates degrade retrieval — the agent now finds three near-identical documents, possibly with
*different* answers if one is stale, and picks one. You'll say "CDC" perhaps once in this interview,
but knowing it means "stream of changes from the source" is enough.

**🗣 Say this:** *"Is the sync incremental or a full refresh, and is it keyed so re-running is safe? A
non-idempotent nightly job quietly duplicates the knowledge base, and duplicate articles with
conflicting content are a direct cause of inconsistent agent answers."*

---

# Part 5 — The agent layer

## 5.1 Knowledge / RAG

**What it is.** RAG = Retrieval-Augmented Generation. The model doesn't memorise the customer's
content. At conversation time it **retrieves** the most relevant chunks and generates an answer from
them.

Mechanically: documents are split into **chunks**, each converted into an **embedding** (a numeric
representation of meaning), stored in a **vector database**. A question is embedded the same way, and
the nearest chunks come back.

Three failure modes, and you should be able to name them:

| Failure | Cause | Fix |
|---|---|---|
| **Retrieval miss** | The right document exists but wasn't found | Chunking, metadata, phrasing |
| **Coverage gap** | The document doesn't exist at all | Write the content |
| **Conflicting sources** | Two documents, different answers | Data quality / deduplication |

**Where it shows up.** "The agent gave a wrong answer." Your job is to determine which of those three
it is — they have completely different owners and completely different fixes. Guessing wrong wastes
weeks.

**🗣 Say this:** *"When the agent answers wrongly, I want to know whether the correct content existed
and wasn't retrieved, didn't exist at all, or existed twice with conflicting versions. Those are three
different fixes with three different owners, and picking the wrong one costs you a sprint."*

---

## 5.2 Tools / skills / function calling

**What it is.** Giving the model the ability to *act*. You describe available functions —
`get_order_status(order_id)` — and the model decides when to call one, with what arguments, then uses
the result. In Wonderful's vocabulary, these are **Skills**.

**Where it shows up.** Anything requiring live data or a state change. Order lookup, refunds, address
changes, appointment booking. Each tool is an integration, and every integration is scope, credentials,
error handling and testing. **Tool count is your best early proxy for deployment complexity.**

**🗣 Say this:** *"How many distinct tools does this use case need? Each one is a separate integration
with its own auth, error handling and test surface — so the tool count tells me more about the timeline
than the number of intents does."*

---

## 5.3 Guardrails

**What it is.** Constraints on what the agent may say or do. Topic restrictions ("never discuss
competitors"), action limits ("never authorise above €50 without a human"), tone and compliance rules,
PII handling.

**The tension you must understand:** guardrails trade **containment** against **safety**. Tighten them
and the agent escalates more, so containment falls but risk falls too. Loosen them and containment
rises along with risk. There is no free lunch, and **an over-triggering guardrail looks exactly like a
performance problem** in the metrics — the agent is escalating more, but nothing is actually broken.

**Where it shows up.** Post-launch tuning, constantly. Also in Scenario C.

**🗣 Say this:** *"Before we treat this as a quality regression — has anything changed on the guardrail
side? An over-triggering guardrail shows up in the dashboard as falling containment, but the fix is
config, not content, and it's a five-minute change rather than a two-week one."*

---

## 5.4 Escalation and handoff

**What it is.** Moving a conversation to a human. What matters is *quality* of handoff: does the human
receive the full transcript and context, or does the customer have to repeat everything?

**Where it shows up.** The metric everyone watches is containment. The metric that determines whether
customers *hate* the agent is handoff quality. A customer who's told "let me get a colleague" and then
transferred with full context is fine. One who has to start over is angry — and that anger gets
attributed to the AI.

**🗣 Say this:** *"I'd want escalation to carry the full transcript and any data already retrieved. The
worst experience isn't the agent failing — it's the agent failing and then making the customer repeat
themselves. That's what turns a neutral outcome into a complaint about the AI."*

---

## 5.5 Context

**What it is.** Everything the model has in front of it for a given turn: system instructions,
conversation history, retrieved knowledge, tool results, customer record. Finite, and everything
competes for room.

**Where it shows up.** Long voice calls where early context gets squeezed out. Over-stuffed retrieval
that drowns the actual instruction. Practical consequence: **more retrieved content is not better.**
Ten mediocre chunks perform worse than three good ones.

**🗣 Say this:** *"More context isn't automatically better — if we retrieve ten loosely relevant
articles, the relevant one competes with nine distractions. I'd rather tune retrieval precision than
widen it."*

---

# Part 6 — CX metrics

This is the language your customers buy in, and the language your success metrics get written in. The
JD explicitly says you scope success metrics — so these are your units.

| Metric | Definition | Watch out for |
|---|---|---|
| **Containment / deflection** | % of conversations resolved without a human | **The headline number, and the easiest to game.** An agent that says "sorry, I can't help" and the customer gives up counts as contained. Always pair with CSAT. |
| **Resolution rate** | % where the customer's issue was actually solved | Harder to measure, much more honest |
| **Escalation rate** | % handed to a human | The inverse of containment — but *why* matters more than the rate |
| **AHT** (Average Handle Time) | How long a conversation takes | For agents, faster isn't always better — a fast wrong answer is worse than a slow right one |
| **CSAT** | Customer satisfaction, usually a post-conversation survey | Low response rates; skews to extremes |
| **FCR** (First Contact Resolution) | Solved on the first attempt, no callback | The metric that best tracks genuine quality |

**The insight worth having ready:**

**🗣 Say this:** *"I'd be careful about optimising containment alone. An agent that deflects by being
unhelpful scores well on containment and badly on every metric the customer actually cares about. I'd
pair containment with CSAT and repeat-contact rate — if containment goes up while repeat contacts go
up, we haven't resolved anything, we've just delayed it."*

> **"Containment up, repeat contacts up = we didn't solve it, we deferred it"** is a genuinely sharp
> observation and very well suited to a CEO round too. Keep it.

---

# The 10-minute pre-interview refresher

If you read only one section on the day, read this.

1. **"Is that push or pull?"** — how does data get here, and how stale is it
2. **4xx is my fault, 5xx is theirs** — and `429` means rate limited
3. **Read vs write** — scope phase one to read-only, unblock the critical path
4. **Idempotency** — retries plus writes equals double refunds
5. **Pagination fails silently** — partial data looks like hallucination
6. **Validate before the model sees it** — bad data becomes a confident wrong answer, not an error
7. **The transform is where ETL projects actually live**
8. **Wrong answer = retrieval miss, coverage gap, or conflicting sources** — three different owners
9. **Count → rate → time.** "When did it start?" leads to "what changed?"
10. **Containment alone is gameable.** Pair it with CSAT and repeat contacts.
