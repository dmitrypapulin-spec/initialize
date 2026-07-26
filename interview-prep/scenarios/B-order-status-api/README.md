# Scenario B — "The agent can't tell customers where their order is"

**Type:** API integration / JSON normalisation / production reliability
**Mode:** SHADOW. Read it; don't perform it yet.
**Real artifacts:** `mock_order_api.py`, `step1_explore.py`, `step2_skill.py`
**Every output below is real.** Run it yourself and you'll get the same shapes.

Where Scenario A was a **knowledge** problem (what the agent *knows*), this is a **tools** problem
(what the agent *does*). That distinction is from `00-role-brief.md` and it's worth holding onto —
recognising which one you're in is half the diagnosis.

```bash
cd interview-prep/scenarios/B-order-status-api
python3 mock_order_api.py &      # listens on :8077
python3 step1_explore.py         # look at what the API really returns (~90s)
python3 step2_skill.py           # the normalised agent skill (~40s)
```

---

## The prompt

> **[INTERVIEWER]** Different customer. A Dutch retailer, already live with us on chat for simple FAQ
> stuff, and it's going fine. They now want the agent to handle "where is my order?" — which is about
> 40% of their contact volume — and they want it on voice as well as chat.
>
> Their engineering team has given us access to their order API. Their CTO says it's "straightforward,
> just a REST endpoint." Here's the base URL and credentials. How would you approach this?

> **"Their CTO says it's straightforward" is the tell.** It's never straightforward, and the gap
> between the documented API and the actual API is the entire scenario. Your job is to find that gap
> *before* it's found on launch day.

---

## Move 1 — Clarify (≈6 minutes)

> **[YOU]** Let me check I've got the shape. They're live on chat for FAQ, this is their biggest single
> contact driver at 40%, and they want it on both chat and voice. That's the piece I want to dig into
> first, actually — **voice and chat have very different latency budgets.** On chat, a customer will
> tolerate three or four seconds of "let me look that up." On a phone call, three seconds of silence
> feels broken and people start talking over the agent.
>
> So before anything else: has anyone measured how fast that API actually responds?

> **[INTERVIEWER]** Not that I know of. Why does that matter so much?

> **[YOU]** Because it determines whether voice is even in phase one. If their API is comfortably under
> a second we're fine. If it's five seconds we have a design problem, not an integration problem — and
> I'd rather know that today than three weeks in.

> **Why this works — and this is the strongest opening available in this scenario.** You took one word
> from the brief ("voice") and turned it into a concrete technical risk with a scoping consequence.
> You're not reciting that latency matters; you're saying *what decision it changes.*
>
> Most candidates hear "voice and chat" as a detail about channels. It's actually the hardest
> constraint in the problem.

> **[YOU]** A few more. Is this read-only — just looking up status — or do they eventually want the
> agent to change things, cancel an order, redirect a delivery?

> **[INTERVIEWER]** Eventually, yes. Cancellations especially.

> **[YOU]** Then I'd want to keep phase one strictly read-only. Order lookup and status only. That
> gets us live on the 40% while cancellation — which needs their security sign-off, idempotency
> handling so a retry can't cancel twice, and a much more careful failure design — goes through
> review in parallel rather than blocking the launch.

> **Why this works.** This is the read-vs-write scoping move from the primer, and it lands on almost
> every integration scenario you will ever be given. It shows you understand that a `GET` and a `POST`
> are different projects with different risk profiles — and it converts that into a delivery decision
> that protects the timeline.
>
> The word **idempotency** doing real work in a sentence ("so a retry can't cancel twice") is worth a
> lot here. It's specific, correct, and it's the exact failure real integrations have.

> **[YOU]** Last two. What's the volume — 40% of contacts, but what's that in absolute numbers per
> day? And is there a rate limit on the API, and is it shared with their other systems or dedicated
> to us?

> **[INTERVIEWER]** Call it a few thousand conversations a day. I don't know about the rate limit —
> that's a good question for their team.

> **[YOU]** I'll test for it, then. That's the kind of thing that's fine in a pilot at 5% of traffic
> and breaks the day you go to 100%.

> **Why this works.** You asked, got "I don't know," and instead of dropping it you said **you'd test
> for it**. Turning an unanswered question into a testable one is exactly what the build phase is for,
> and it sets up the finding you're about to make.

---

## Move 2 — Map the flow (≈3 minutes)

> **[YOU]** So the path is:

```
Customer: "where's my order?"
    │
    ▼
[Agent] ─ recognises intent, extracts order ref
    │
    ▼
[Skill: get_order_status] ─── OAuth ──▶ [Retailer order API]
    │                                        │ latency? rate limit? uptime?
    │◀────────── nested JSON ────────────────┘
    │
    ▼  normalise
[Agent] ─ speaks the answer ──▶ Customer
              or escalates ───▶ Human
```

> **[YOU]** Five failure points, and they're not equally likely. The agent could mis-extract the order
> number. Auth could fail. The API could be slow, rate-limited or down. The response could be a shape
> we didn't expect. Or we handle it all correctly and the agent phrases it badly.
>
> The middle three are what I can actually test right now, so that's where I'll go.

---

## Move 3 — Scope the slice (≈2 minutes)

> **[YOU]** Three candidates:
>
> 1. End-to-end: intent recognition through to spoken response.
> 2. Just the skill — the thing between the agent and their API. Characterise the API's real behaviour,
>    then build a wrapper that turns it into something an agent can safely speak from.
> 3. The conversation design — what the agent actually says in each case.
>
> I'll do **(2)**. Reason: it's the piece that carries all the risk, and it's the piece nobody has
> looked at. Intent recognition is well-trodden and the platform does it. Conversation design matters
> but it's downstream — I can't write what the agent says until I know what states exist, and I don't
> know that yet because nobody has characterised the API.
>
> And there's a sequencing argument: if the API turns out to be too slow for voice, that changes the
> conversation design completely. So (2) has to come first.

> **Why this works.** The sequencing argument is the good bit — you're not just picking a slice, you're
> showing the *dependency order*. "I can't write what the agent says until I know what states exist"
> is a clean, obviously-true justification that makes the choice feel inevitable rather than arbitrary.

---

## Move 4 — Build (≈25 minutes)

### 4a. Characterise the API before designing anything

> **[YOU]** I'm not going to design against the documentation. I want to see what it actually does
> across a decent sample — latency distribution, what error codes come back, and critically what
> shapes the response takes. Let me sample about 25 orders.

**Real output** (`step1_explore.py`):

```
Auth: got token, expires_in = 45s

--- HTTP status codes seen ---
  200     13   OK
  401     11   auth
  500      1   server error

  !! First 401 after 48s — the token TTL was 45s and
     this script never refreshed it. That is the bug, not the API's.

--- Latency (successful reads only) ---
  min    0.33s
  median 1.01s
  p90    1.19s
  max    5.23s
  over 2s: 1/13   <-- the tail, not the average

--- Response shapes ---
  1 shipment                   7
  2 shipments (split)          3
  fulfilment missing           2
  shipments empty              1

--- Raw `status` values ---
  'delivered'  'in_transit'  'in-transit'  'IN_TRANSIT'  'Delivered'
  'PENDING'    'InTransit'   'DELIVERED'   'SHIPPED'
```

### 4b. React — there are four findings here and you should say all four

> **[YOU]** Right, this is much more interesting than "just a REST endpoint."
>
> **First, and this one's my own bug, which is the useful part:** I got eleven 401s, starting at 48
> seconds. Their token TTL is 45 seconds and my script never refreshed it. That's exactly the
> classic integration failure — it works perfectly in testing for the first minute and then everything
> starts failing auth. In production that looks like a total outage an hour after deploy. Good to have
> hit it here rather than there.
>
> **Second, latency.** The median is one second, which is fine. But the max is 5.2 seconds. **The
> average is not the problem, the tail is.** If roughly one in ten lookups takes five seconds, then on
> voice, one in ten callers gets five seconds of dead air. That's the thing that'll generate
> complaints, and you'd never see it in a demo.
>
> **Third, and this is the one that'll cause wrong answers:** look at the status values. `in_transit`,
> `IN_TRANSIT`, `in-transit`, `InTransit` — four spellings of one state. Nine distinct raw values in a
> sample of thirteen. If we pass that straight to the model it'll mostly cope, but "mostly" is doing a
> lot of work there, and there'll be values in the long tail we've never seen.
>
> **Fourth, the shapes differ.** Some orders have no fulfilment object at all. Some have an empty
> shipments array. And **three out of thirteen had two parcels with different statuses** — one
> delivered, one still in transit. That's a split shipment, and it's a genuine design question, not
> just a parsing one. If a customer asks "where's my order" and half of it arrived yesterday, what
> should the agent say? Reporting either parcel alone is a lie.

> **Why this is the strongest passage in the scenario.**
>
> **Owning your own bug first** is a real signal. You could have quietly fixed the token refresh and
> said nothing. Instead you named it, explained the production consequence ("looks like a total outage
> an hour after deploy"), and framed hitting it as valuable. Interviewers read that as someone who
> debugs honestly rather than defensively.
>
> **"The average is not the problem, the tail is"** is the sentence to steal from this scenario. It's
> a genuinely senior observation, it's short, and it's exactly right.
>
> **The split-shipment finding** is the best of the four because you escalated it from a technical
> observation to a *product* question. Anyone can notice two parcels. Noticing that it's a question
> about what the agent should *say* — and that both simple answers are lies — is the deployment
> strategist's altitude.

### 4c. Test the thing nobody could answer

> **[YOU]** One more thing before I build — nobody knew the rate limit, so let me just find it. I'll
> fire fourteen requests back to back.

**Real output:**

```
--- Rate limit probe: 14 requests back to back ---
  429      9
  200      4
  500      1
  429 body says: Max 10 requests per 20s
  ^ so the ceiling is real.
```

> **[YOU]** There it is — ten requests per twenty seconds. That's **thirty per minute.** They're
> quoting me a few thousand conversations a day, and 40% of those are order lookups. Call it a
> thousand-plus lookups a day, and if those cluster in business hours with any peak at all, we are
> going to be nowhere near thirty a minute of headroom.
>
> This is now the biggest risk in the project, and it's not an engineering problem on our side — it's
> a conversation their team needs to have about raising our quota. I'd raise it today.

> **Why this works.** You answered a question the interviewer explicitly couldn't, using a
> thirty-second test. Then you did the arithmetic that turns a technical number into a business risk,
> and you assigned the action to the right owner. That whole arc — *unknown → test → quantify →
> escalate to the right person* — is precisely the job description in miniature.

### 4d. Build the skill

> **[YOU]** Now I know what I'm defending against, I can build the wrapper. Six things it needs to do.

**Your prompt to the LLM:**

```
Now build the agent-facing skill: get_order_status(order_id).
Python standard library only (urllib, no requests).

What I learned from sampling the API — design for THIS, not the docs:
- OAuth token TTL is 45s. Refresh PROACTIVELY at 80% of TTL, don't wait for a 401.
- Latency: median 1s, p90 1.2s, max 5.2s. Hard timeout at 2s (voice budget).
- Rate limit is 10 req / 20s. Retry 429 and 5xx with backoff; do NOT retry 404.
- `status` appears as in_transit / IN_TRANSIT / InTransit / in-transit, and
  cancelled is spelled BOTH "cancelled" and "canceled". Map to a fixed enum.
- Unrecognised or null status must map to UNKNOWN. Never guess a status.
- Some orders have no fulfilment object; some have 2 shipments with DIFFERENT
  statuses. Give split shipments an explicit PARTIALLY_DELIVERED state.
- Response includes customer email and phone. Strip them — the agent doesn't
  need PII to answer "where is my order".

Return a flat payload plus a `disposition` field telling the agent whether to
ANSWER or ESCALATE. On failure return UNAVAILABLE + ESCALATE with a note telling
the agent not to guess.
```

> **Why this prompt is strong.** Every constraint traces to something you measured, and you said so
> ("design for THIS, not the docs"). The two instructions that matter most are **"never guess a
> status"** and the `disposition` field — together they encode the primer's sharpest point: bad data
> reaching a model doesn't throw an error, it becomes a confident wrong answer. You're building the
> guard rather than hoping.

**Real output** (`step2_skill.py`):

```
order        status                disp      try   secs  parcels
----------------------------------------------------------------------
NL-100001    PROCESSING            ANSWER      1   0.70  1
NL-100002    PARTIALLY_DELIVERED   ANSWER      1   0.63  2
NL-100003    IN_TRANSIT            ANSWER      1   0.52  1
NL-100004    DELIVERED             ANSWER      1   1.36  1
NL-100005    PROCESSING            ANSWER      2   2.90  1
NL-100008    UNAVAILABLE           ESCALATE    3   4.62  -
NL-100009    UNAVAILABLE           ESCALATE    3   3.01  -
NL-100010    UNAVAILABLE           ESCALATE    3   3.01  -
NL-100011    PROCESSING            ANSWER      3   2.36  0
...

--- Outcome mix ---
  PROCESSING               5   -> ANSWER
  IN_TRANSIT               4   -> ANSWER
  UNAVAILABLE              3   -> ESCALATE
  PARTIALLY_DELIVERED      1   -> ANSWER
  DELIVERED                1   -> ANSWER
```

The split shipment, normalised:

```json
{
  "order_id": "NL-100002",
  "status": "PARTIALLY_DELIVERED",
  "disposition": "ANSWER",
  "parcel_count": 2,
  "parcels": [
    {"carrier": "GLS", "tracking_code": "3S3428605135",
     "status": "DELIVERED", "status_raw": "delivered", "eta": "2026-07-24"},
    {"carrier": "PostNL", "tracking_code": "3S2703729684",
     "status": "IN_TRANSIT", "status_raw": "in_transit", "eta": "2026-08-02"}
  ],
  "latest_eta": "2026-08-02",
  "customer_first_name": "Anna"
}
```

> **[YOU]** Two things worth pointing at. I'm keeping `status_raw` alongside the normalised value —
> when someone reports a wrong answer in production, I want to see what their API actually sent, not
> just what we decided it meant. That's five minutes of debugging instead of an afternoon.
>
> And the payload has a first name but no email, no phone, no order value. PII gets dropped at the
> boundary, before anything reaches the model. The agent doesn't need it to answer this question.

---

## Move 5 — Verify (≈4 minutes)

> **[YOU]** Now — my own run has a problem in it, and it's the most useful thing on the screen.

> **[YOU]** Three of fourteen came back UNAVAILABLE. That's not the API being down. **That's me
> tripping their rate limit with my own test**, because fourteen sequential lookups exceeds ten per
> twenty seconds. My retry logic then made it worse: it retried three times with sub-second backoff,
> inside a twenty-second window, so every retry was guaranteed to fail too.
>
> Which tells me my retry design is wrong, and in an interesting way. **You can't retry your way out
> of a rate limit inside a voice latency budget.** Honouring their Retry-After properly would mean
> waiting twenty seconds, and no customer is holding the line for that.
>
> So the real fix isn't better retries, it's not generating the requests in the first place —
> a shared request queue with a concurrency cap across all conversations, plus the cache, plus
> getting the quota raised. Retry logic is treating the symptom.

> **Why this is the best moment in the scenario.** Your own artifact failed, you diagnosed it
> correctly, and the diagnosis produced an architectural insight you would not have reached by
> reasoning alone.
>
> **"You can't retry your way out of a rate limit inside a voice latency budget"** is the line. It's
> the kind of thing that comes from having actually run something, and interviewers can tell the
> difference between that and a memorised best practice.
>
> **Trap avoided:** re-running the demo with pauses so the output looked clean. That would have hidden
> the single most valuable finding of the hour.

Then the caveats, unprompted:

> **[YOU]** Three limits I'd flag. My status mapping covers the nine values I saw in a sample of
> thirteen — there will be values in the tail I haven't seen, which is exactly why unrecognised maps
> to UNKNOWN and escalates rather than guessing. The 60-second cache is a guess and should be tuned
> against how often their statuses actually change. And I've tested against a sample, not under load;
> the rate-limit behaviour at real concurrency could be worse than what I saw sequentially.

---

## Move 6 — Present (≈6 minutes)

> **[YOU]** Summary.
>
> **What I did.** Characterised the API against a sample rather than the docs, then built the skill
> that sits between the agent and it — auth with proactive refresh, timeout and retry, status
> normalisation, PII stripping, and an explicit disposition telling the agent whether it's safe to
> answer.
>
> **What I found.** Four things their CTO didn't mention. Token TTL is 45 seconds, so anything that
> doesn't refresh proactively dies a minute after deploy. Latency median is 1 second but the tail
> reaches 5.2 — and the tail is what voice customers experience as dead air. There are at least nine
> spellings of the status field, including two spellings of "cancelled". And roughly one order in four
> has either no fulfilment data or a split shipment where two parcels disagree.
>
> Plus the one nobody knew: **the rate limit is ten requests per twenty seconds — thirty a minute.**
>
> **What it means for the deployment.** The integration itself is genuinely straightforward; their CTO
> wasn't wrong about that. But three things need decisions before we commit to a date.
>
> The rate limit is the hard blocker. At a thousand-plus order lookups a day with any peaking at all,
> thirty a minute doesn't work. That's a quota conversation with their team and it's on the critical
> path — I'd open it today, because these things take weeks, not days.
>
> Voice needs a decision on the latency tail. Either we accept that one call in ten has a five-second
> pause, or the agent says something holding while it looks up, or we phase voice after chat. I'd
> recommend chat first — it's the same skill, the latency tolerance is much higher, and it de-risks the
> voice launch by giving us real production data on their API first.
>
> And split shipments are a content decision, not an engineering one. Someone at the retailer needs to
> decide what we tell a customer whose order arrived in two parcels a week apart. I've built the state;
> I can't decide the wording.
>
> **What worries me in production.** Two things. **We've inherited their uptime as our quality metric** —
> when their API 500s, the customer experiences that as our agent failing. So I'd want monitoring on
> the skill's own error rate from day one, and I'd want it in the success criteria explicitly, so that
> when containment dips because their system had a bad afternoon, we can show that rather than argue
> about it.
>
> And the unknown-status path is the one I'd watch hardest. Today anything unrecognised escalates,
> which is safe but costs containment. If their team adds a new status value next quarter and doesn't
> tell us — which is exactly what happens — we'd see containment drop with no obvious cause. So I'd
> alert on the rate of UNKNOWN specifically. It's the early warning that their schema changed.

> **Why this close is strong.**
>
> You **conceded the CTO's point** before contradicting it ("he wasn't wrong about that"). That's
> credibility, and it makes the three problems land harder rather than sounding like fault-finding.
>
> You gave a **recommendation, not a menu** — chat first, with reasons. The role is judgment under
> ambiguity; a list of options with no recommendation is the thing to avoid.
>
> "**We've inherited their uptime as our quality metric**" is the deployment-strategist insight of the
> scenario, and asking for it in the *success criteria* is the move — it's a commercial instinct, not
> just a technical one.
>
> And **alerting on the rate of UNKNOWN** is genuinely sophisticated: you designed a monitor for a
> failure that hasn't happened yet, caused by a third party who won't tell you. That's the difference
> between shipping something and owning something.

---

## Debrief

### The five sentences to steal

1. *"Voice and chat have very different latency budgets."* — turns a channel detail into a design constraint
2. *"The average is not the problem, the tail is."* — the line of the scenario
3. *"You can't retry your way out of a rate limit inside a voice latency budget."* — earned by actually running it
4. *"We've inherited their uptime as our quality metric."* — reframes the commercial conversation
5. *"I've built the state; I can't decide the wording."* — the limits of your own authority, again

### The four traps

| Trap | What happens |
|---|---|
| Trusting "it's just a REST endpoint" | You find the 45s token TTL in production instead of in the interview |
| Reporting median latency only | Voice ships, one call in ten has 5s of dead air, nobody knows why |
| Passing raw status values to the model | Works in testing, breaks silently on the long tail |
| Cleaning up your demo so the rate-limit failure doesn't show | You delete your best finding |

### Scored against the rubric

| Dimension | What earned it |
|---|---|
| **Decomposition** | Read-only phase one; skill-before-conversation-design with a stated dependency reason |
| **Component fluency** | OAuth TTL, p90 vs max, 429/Retry-After, idempotency on writes, PII at the boundary, schema-change monitoring |
| **LLM driving** | Measured first, then fed every measured constraint into the build prompt; "never guess a status" |
| **Narration & risk** | Owned your own token bug; diagnosed your own rate-limit failure into an architectural insight; three caveats unprompted |

### The one thing to take away

**Scenario A's lesson was to ask before you build. This one's is to measure before you design.**

Every good decision in this hour came from a thirty-second test rather than an opinion: the token TTL,
the latency tail, the status spellings, the rate limit. None of it was in the documentation and none of
it required engineering skill — just the instinct to check.

That instinct is most of what "comfort with APIs, data flows and system integrations" actually means.

---

**Next:** you've now shadowed both. The checkpoint is in `../../PROGRESS.md` — read that before we
start the live drills, where you'll be the one answering.
