# Scenario C — SOLUTION

> ## ⚠️ SPOILER
> Don't read this until you've attempted `BRIEF.md`. Everything below is the answer.

All figures are real output from `solution_analysis.py`. Run it yourself to verify any of them.

---

## The short version

There is no single cause. There are **three faults plus a composition effect**, they started on
three different dates, and they have three different owners.

And the answer to the COO's actual question — *"is your AI getting worse?"* — is **no**, and you can
prove it in one line.

---

## 1. When did it start

```
week            convs  contained%
2026-05-04       1565        75.7  #####################################
2026-05-11       1516        73.4  ####################################
2026-05-18       1544        73.9  ####################################
2026-05-25       1475        74.8  #####################################
2026-06-01       1570        66.9  #################################
2026-06-08       1478        55.4  ###########################
2026-06-15       1545        47.3  #######################
2026-06-22       1301        51.4  #########################
```

Flat for four weeks, then falls off a cliff from the week of 1 June.

> **The move.** This is *count → rate → time* from the primer. The moment you see a step change on a
> date, the question becomes "what changed then?" — a vastly smaller search space than "why is the
> AI worse?"
>
> Note it doesn't fall in one step. Three weeks, three different slopes. **That shape is itself a
> clue that more than one thing is happening** — a single cause usually produces a single step.

---

## 2. Segment before theorising

```
-- by market --                    -- by channel --
market   before%  after%  delta    channel  before%  after%  delta
AT          76.0    50.2  -25.8    chat        73.8    52.3  -21.5
DE          74.0    52.2  -21.8    email       73.9    48.3  -25.6
NL          73.8    51.2  -22.6    voice       75.2    51.5  -23.7
```

**Both are negative findings and both are valuable.** Every market fell, every channel fell, all by
roughly the same amount. So it isn't a market problem, a language problem, or a channel problem.
Say that out loud — ruling things out is progress, and it stops the interviewer suggesting them.

```
-- by intent --
intent                   before%    after%    delta  vol_after
order_status                86.8      37.7    -49.1        811
billing_question            73.4      60.9    -12.5        808
fiber_bundle                 NEW      24.1        -        648
technical_support           63.4      61.4     -2.0        616
tariff_change               78.6      64.7    -13.9        496
returns                     71.1      33.6    -37.5        426
roaming                     81.0      84.7      3.7        398
cancel_subscription         56.4      59.0      2.6        376
```

There it is. **`roaming`, `cancel_subscription` and `technical_support` are unchanged or slightly
better.** If the model were degrading, everything would move. This is localised damage.

---

## 3. The four things

### Fault 1 — their order API is failing (biggest)

```
week          tool                     calls    5xx    5xx%
2026-06-01    get_order_status           555     65    11.7
2026-06-08    get_order_status           465    281    60.4
2026-06-15    get_order_status           482    295    61.2
2026-06-22    get_order_status           401    230    57.4
```

60% of order lookups are returning 500. `order_status` containment fell 86.8% → 37.7%.

> **Catch the collateral damage.** `returns` also fell 37.5 points — and `returns` calls the *same
> tool*. A candidate who segments by intent and stops will report one broken intent; a candidate who
> checks `tool_calls` finds one broken *dependency* affecting two intents. That's the difference
> between describing a symptom and finding a cause.

**Owner: the customer's engineering team.** Something changed on their side around 1 June.

### Fault 2 — a new product launched with no knowledge

```
  fiber_bundle    2026-06-01 .. 2026-06-28   n=739   contained=25.6%

fiber_bundle share of volume, by week:
  2026-05-25     0.2%
  2026-06-01     7.6%
  2026-06-08    13.6%
  2026-06-15    15.0%
  2026-06-22    14.1%
```

A new intent appears on 1 June, ramps to ~14% of all volume, and is contained 25.6% of the time.
Escalation reason is overwhelmingly `no_answer_found` — the agent is looking for content that was
never written.

**Owner: the customer's content team, plus us for the intent config.** Nobody told the deployment
team that a product line was launching.

### Fault 3 — a guardrail over-firing

```
week          rule                      events
2026-06-08    payment_commitment            28
2026-06-15    payment_commitment           145
2026-06-22    payment_commitment           115
```

Zero before 8 June, then it fires hard on `billing_question` and `tariff_change`. Those intents lost
12.5 and 13.9 points respectively.

> **This is the one that looks like a quality problem and isn't.** Nothing is broken. The agent is
> being *more* cautious, not less capable. It's a config change, and it's the cheapest fix of the
> three — hours, not weeks.
>
> The primer line applies exactly: *"an over-triggering guardrail shows up in the dashboard as
> falling containment, but the fix is config, not content."*

### Effect 4 — composition, which isn't a fault at all

`fiber_bundle` went from nothing to 14% of volume. Even if it were handled at the *average* rate,
adding a large, hard, brand-new intent to the mix drags the blended average down.

Part of the decline is **mix shift, not degradation.** Most candidates miss this entirely. Saying it
is a strong differentiator, because it reframes what the number means.

---

## 4. Attribute it — and read the trap

```
baseline (before 1 Jun): 74.2%
current  (from 8 Jun)  : 51.4%
gap                    : -22.8 points

if we could fix ONE thing, current containment becomes:
  order API stops 500ing                           67.6%   (+16.2 pts)
  fiber_bundle answered as well as the rest        62.2%   (+10.7 pts)
  guardrail stops over-firing                      58.0%   (+6.6 pts)

  ALL THREE fixed                                  84.9%   (+33.5 pts)
  baseline was 74.2%  ->  residual unexplained: -10.7 pts
```

**Look at the last two lines.** 16.2 + 10.7 + 6.6 = 33.5 points, but the gap is only 22.8. Fixing
"everything" lands at 84.9% — ten points *above* a baseline the system never achieved.

That's wrong, and knowing why is the most sophisticated thing you can say in this scenario:

1. **The counterfactuals overlap.** A conversation blocked by the guardrail might also have hit a
   500. Fix either and it may still fail. You can't add them.
2. **The fiber counterfactual is too generous.** It assumes 100% containment on the hardest,
   newest intent, which was never realistic.

> **What to say:** *"I'd treat these as a ranking, not a sum. The individual numbers tell you the
> order to fix things in; they don't add up to the gap, because the causes overlap and my
> counterfactual is optimistic. If I quoted 33.5 points of recovery to their COO I'd be
> over-promising."*
>
> Volunteering that your own number is over-optimistic, before anyone challenges it, is worth more
> than the analysis that produced it.

---

## 5. The honesty check — the answer to the COO's question

```
period        contained%   csat(contained)   csat(escalated)
before              74.2              4.05              2.43
after               51.4              4.06              2.42
```

**CSAT is completely flat.** When the agent resolves something, customers are exactly as happy as
they were. Quality of resolution has not moved at all.

That, plus `roaming` and `cancel_subscription` being unchanged, is the proof:

> **"Your AI isn't getting worse. It's being asked to do a job nobody told it about, while one of
> its data sources is down and one of its safety rules is set too tight. Where it can still do the
> work, customers are exactly as satisfied as they were in April."**

That sentence is the deliverable. Everything above exists to earn the right to say it.

---

## 6. The close

**What I did.** Segmented containment by time, market, channel and intent, then corroborated each
hypothesis against `tool_calls` and `guardrail_events` rather than trusting the intent breakdown alone.

**What I found.** Not one cause — three, plus a mix shift, all starting within three weeks of each
other. Their order API is returning 500s on ~60% of calls, which took `order_status` down 49 points
and dragged `returns` with it. A fibre product launched on 1 June with no knowledge coverage and is
now 14% of volume at 25% containment. And a `payment_commitment` guardrail started firing on 8 June
and is blocking billing conversations that were previously fine.

**What it means.** The product is not degrading — CSAT on resolved conversations is unchanged and
three intents are flat or improved. Two of the three causes are things that happened *to* the
deployment rather than *in* it.

**Next, and who owns it.** Ranked by cost to fix, not by size:
1. **The guardrail — ours, today.** Config change, ~6 points, hours of work. Do it before Friday.
2. **The API 500s — theirs, this week.** Biggest single win at ~16 points, but I can't fix it. I need
   their engineering team to tell us what changed around 1 June.
3. **Fibre content — theirs, two weeks.** Their content team has to write it. I can scope exactly
   which questions are failing from the transcripts.

**What worries me in production.** That we found this from a COO escalation rather than from
monitoring. All three causes were visible in our own data for weeks. I'd want alerting on
containment by intent, on tool error rate, and on guardrail fire rate — and specifically an alert on
a *new intent appearing*, because a product launching without telling the deployment team will happen
again. Nobody did anything wrong; there was just no tripwire.

---

## Debrief

### What separates a good answer from a great one

| Level | Behaviour |
|---|---|
| Weak | Finds the API 500s, reports "their API is broken," stops |
| Fine | Finds all three causes, lists them |
| Strong | Ranks by **owner and cost to fix**, not by size |
| Excellent | Notices `returns` is collateral damage from the same tool; spots the mix shift; catches that the counterfactuals don't sum; answers the COO's actual question with the flat CSAT |

### Traps

| Trap | Cost |
|---|---|
| Stopping at the first cause | You fix the API, containment goes to ~67%, still below the 70% contractual floor, and you've spent your credibility |
| Reporting counts instead of rates | Volume grew; raw escalation counts rise even where nothing is wrong |
| Quoting "33.5 points of recovery" | You over-promise to a COO and own it at the next QBR |
| Treating the guardrail as a bug | It's a config choice. Someone tightened it deliberately — find out who and why before reverting |
| Missing that this is partly mix shift | You describe a system in decline when part of it is a system doing more |

### The line to steal

> *"Fixing all three gets us to 85% on paper, but that's my counterfactual being generous — the
> causes overlap. I'd treat these as a fix order, not a forecast."*
