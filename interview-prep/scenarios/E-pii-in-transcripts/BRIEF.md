# Scenario E — BRIEF

> **Safe to read.** No findings, no causes, no answers. `SOLUTION.md` is the spoiler.

**Type:** data governance / log scanning / compliance
**Suggested time:** 40 minutes
**Difficulty:** medium technically, hardest of the five on judgment

---

## Setup

```bash
cd interview-prep/scenarios/E-pii-in-transcripts
python3 generate_data.py
```

Produces `transcripts.jsonl` and `retention_policy.md`.

*(All identifiers in the data are synthetic — structurally valid, not real people.)*

---

## The prompt

> **[INTERVIEWER]**
>
> European utility, live with us in three markets — Netherlands, Germany, Poland. Poland went live
> most recently, about five weeks ago.
>
> Their compliance team was doing a routine review and pulled a sample of conversation transcripts.
> They found bank account numbers sitting in the logs. Their DPO has now asked us, in writing, for a
> full account of what personal data we're storing and how it got there.
>
> This is a contractual matter, not just a technical one — I've attached the retention policy we
> signed. Have a look at the transcripts and tell me where we stand.
>
> And be straight with me: I'd rather know now than at the meeting.

---

## What you have

**`transcripts.jsonl`** — one JSON object per conversation. ~4,000 records.

**`retention_policy.md`** — the signed policy. **Read this properly before you write any code.** It
tells you what counts as a violation, and it contains at least one clause that changes what you do
in the next hour rather than the next sprint.

---

## What's being assessed

| Dimension | What good looks like here |
|---|---|
| Decomposition | Not "how much PII is there" but **how did it get there** — different origins need different fixes |
| Component fluency | Scanning JSONL, pattern matching, knowing the limits of your own detectors |
| LLM driving | Do you write conservative, checkable detectors, or trust a model to "find the PII"? |
| Narration & risk | Do you separate what you can stop from what you cannot undo? |

---

## Three things worth knowing before you start

1. **The records are not all the same shape.** Check that before you assume a structure.
2. **Your detectors will over-match.** A nine-digit number is a national ID *or* an order reference.
   Knowing what your own tooling can't tell you is part of the answer.
3. **Some of this is unavoidable and some of it is a decision somebody made.** Those aren't the same
   finding and shouldn't get the same response.

---

## The close

This one ends with a recommendation, not just an analysis. You need to say:

- what you found, in categories a DPO would recognise
- **what has to happen today**, and why
- what you can fix, what you can only stop, and what cannot be undone
- who owns each part

The interviewer said "be straight with me." Over-reassurance is the failure mode here. So is panic.
