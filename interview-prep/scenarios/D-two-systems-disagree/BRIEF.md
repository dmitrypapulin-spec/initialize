# Scenario D — BRIEF

> **Safe to read.** No findings, no causes, no answers. `SOLUTION.md` is the spoiler.

**Type:** reconciliation / ETL / data joining
**Suggested time:** 40 minutes
**Difficulty:** medium. The most "common components you meet day-to-day" of the five.

---

## Setup

```bash
cd interview-prep/scenarios/D-two-systems-disagree
python3 generate_data.py
```

Produces `appointments_export.csv` and `agent_bookings.json`.

---

## The prompt

> **[INTERVIEWER]**
>
> Dutch utility. We've been live about six weeks on an agent that books engineer visits — installs,
> repairs, surveys. Customer talks to the agent, agent books a slot, agent confirms it.
>
> Their operations director called us on Friday. Engineers have turned up to addresses where the
> customer wasn't expecting them. Customers have waited in for appointments where nobody came. And
> at least one household got two engineers on the same day for the same job.
>
> Their position, roughly, is that our agent is booking things wrong and they want to pause the
> deployment while it's investigated. Ours is that we don't know yet.
>
> Here's what we have: their field-service system's export of every appointment, and our own record
> of every booking the agent made. Those two should match. Have a look and tell me what's going on —
> and specifically, tell me whether we should be pausing.

---

## What you have

**`appointments_export.csv`** — from their field-service system. This is their system of record.
Note it's semicolon-delimited; European exports usually are.

**`agent_bookings.json`** — what our agent believes it booked and confirmed to the customer.

Discover the schemas yourself.

---

## What's being assessed

| Dimension | What good looks like here |
|---|---|
| Decomposition | Do you separate "our bug" from "their bug" from "genuinely ambiguous"? |
| Component fluency | Joining across sources with different key names and formats; date and timezone handling; spotting an export artefact vs real data loss |
| LLM driving | Do you check each dataset against *itself* before joining them? |
| Narration & risk | Can you triage by **customer impact** rather than by record count? |

---

## Three things worth knowing before you start

1. **The two systems don't share a key format.** Look carefully at the field names on each side
   before you write the join.
2. **Time is expressed differently on each side.** If your first comparison says everything
   mismatches, that's a clue about your method, not about their data.
3. **The question you're actually answering is commercial.** "Should we pause?" is a business
   decision, and it depends on how many of the discrepancies are *ours*. Count that specifically.

---

## The close

The operations director wants to pause your deployment. Your final answer has to say whether that's
warranted, with a number behind it, and it has to be honest about the discrepancies that **are**
your fault.

Don't be defensive and don't over-concede. Both are traps.
