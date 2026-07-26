# 02 — The Playbook

One repeatable structure for any live technical case. Learn the six moves, and you never face a blank
page — whatever they hand you, you know what your first sentence is.

**The moves:** Clarify → Map → Scope → Build → Verify → Present.

Rough allocation for a 60-minute session:

| Move | Time | Why |
|---|---|---|
| 1. Clarify | 5–8 min | Explicitly budgeted in the invite. Skipping it is a flag. |
| 2. Map | 5 min | Where you demonstrate component fluency |
| 3. Scope | 3 min | **Highest-leverage 3 minutes in the interview** |
| 4. Build | 20–25 min | LLM does the typing; you drive and narrate |
| 5. Verify | 5 min | What separates "I built something" from "it works" |
| 6. Present | 5–8 min | Where the impression consolidates |

Leave slack. Finishing a small thing with five minutes spare beats being cut off mid-build.

---

## Move 1 — Clarify (5–8 min)

**Goal:** understand the actual problem, and demonstrate that you don't build before you understand.

Open with a **restate**, not a question:

> *"Let me play that back to make sure I've got it. You've got [customer] running [agent] on
> [channel], and the symptom is [X]. Is that right — and is [X] the actual complaint, or is it what
> someone reported and there's something underneath?"*

> **Why this works.** Restating proves you listened and surfaces mismatches immediately. The second
> clause — *symptom vs complaint* — signals you know reported problems are often proxies for
> something else. That's consulting instinct, and it transfers directly.

Then work the four question families. Don't machine-gun them — pick the 4–6 that matter here.

**A. Scope and stakes**
- How many conversations a day does this affect? Which markets?
- Is this blocking a launch, or degrading something live?
- Who's complaining — the customer's CX lead, their engineering team, end customers?

**B. Data and systems**
- Where does this data live, and how does it get to the agent?
- **Is that push or pull, and how fresh is it?**
- What can I actually see — a database, an export, API access, logs?

**C. Timeline and change**
- **When did this start?** Was it always like this, or did it change?
- What shipped around then — on our side or theirs?

**D. Constraints**
- What can't we change? Their systems, their release cycle, a regulatory boundary?
- What's the deadline and what's driving it?

> **The single best question in the set is "when did it start?"** If the answer is "about three weeks
> ago," you've converted an open-ended debugging problem into "what changed three weeks ago" — which
> is a vastly smaller search space. Ask it early, every time.

**Close the clarify phase explicitly.** Don't drift:

> *"That's enough for me to start. My working understanding is [one sentence]. I'll flag assumptions
> as I go and you can correct me."*

---

## Move 2 — Map the data flow (5 min)

**Goal:** show you can trace information from origin to customer. This is where "comfort with APIs,
data flows and system integrations" gets assessed.

**Do it visually and out loud.** Type it in a scratch file or say it while sketching:

```
[Their OMS]
    │  REST API, OAuth, ~3-8s latency, rate limited
    ▼
[Wonderful Skill: get_order_status]
    │  JSON → normalised payload
    ▼
[Agent] ── knowledge (policy docs, nightly sync) ──▶ [Customer]
    │
    └── escalation ──▶ [Human queue]
```

Then interrogate your own map — this is the part that scores:

> *"So there are four places this can break. The source system can be down or slow. The integration
> can fail auth or hit rate limits. The knowledge can be stale or missing. Or the agent can retrieve
> correctly and still phrase it wrong. Those are four different teams, so I want to narrow before I
> start fixing."*

> **Why this works.** You've converted a vague problem into an enumerated fault list, and tied each
> fault to an owner. Even if your map is imperfect, the *act of mapping* is the signal. And a wrong
> map gets corrected by the interviewer — which is free information.

---

## Move 3 — Scope the slice (3 min)

**Goal:** the invite says "a working solution for **part** of it." This move is that instruction,
executed. It is the most reliably under-performed part of the interview.

**Say this pattern out loud, explicitly:**

> *"I can see three things worth doing here:
>  (1) [broad thing], (2) [narrow thing], (3) [deep thing].
>
> With the time we've got, I'm going to do **(2)**, because it's the one that [unblocks the others /
> tells us whether the expensive hypothesis is even true / delivers customer value fastest].
>
> I'm explicitly **not** doing (1) and (3) today — (1) needs data I don't have, and (3) only makes
> sense once we know the answer to (2). If that's the wrong call, tell me now and I'll switch."*

> **Why this works, in four ways.** You showed you saw the whole problem, so narrowing reads as
> judgment rather than limitation. You gave a *reason* for the choice. You named what you're excluding
> and why — which is the actual skill. And you invited correction, which turns the interviewer into a
> collaborator and de-risks spending 25 minutes on the wrong thing.
>
> **Trap avoided:** the most common failure in this format is attempting everything and finishing
> nothing. A half-built solution with no working output is a weak outcome no matter how ambitious.

**How to choose the slice.** In rough priority order:

1. **The diagnostic slice** — cheap work that tells you which hypothesis is right. Best when the cause
   is genuinely unknown. *"Before building a fix, let me quantify which of these three causes it is."*
2. **The unblocking slice** — the piece others depend on. Best under time pressure.
3. **The riskiest-assumption slice** — the thing that kills the project if false. Best when a
   confident plan rests on something unverified.

Avoid picking the *easiest* slice. If you do pick it, say why it's also the most valuable.

---

## Move 4 — Build (20–25 min)

**Goal:** produce something that runs. See `03-llm-driving-guide.md` for the prompting mechanics; the
process discipline is here.

**Always start by looking at the data.** Before any solution code:

> *"First thing I want is to just look at what's actually in here — row count, fields, how many are
> null, what the distinct values look like. I don't want to design against the documented shape, I
> want to design against the real one."*

> **Why this works.** It's exactly what a competent person does and almost never what a nervous
> candidate does. It also *reliably surfaces something surprising* — dirty data always has a story in
> it — and noticing that surprise out loud is one of the strongest signals available.

**Build in small runnable increments.** Profile it → clean one field → check → clean the next. Four
things that each ran beat one large thing that never did.

**Narrate continuously.** Silence is the top failure mode of this format:

- *"I'm asking it to write the profiling step first, so I can see the damage before I decide the fix."*
- *"That's not right — it assumed every record has a language field, and we saw nulls. Let me correct it."*
- *"Interesting, that's more duplicates than I expected. Worth flagging."*

**When something breaks — and it will — treat it as material, not as failure:**

> *"Good, it errored — and that's actually informative. It's telling us the date field isn't a
> consistent format, which is itself a finding about their data quality."*

> **Why this works.** Composure under a broken build is a direct proxy for composure in front of a
> customer during a bad deployment. That is quite literally the job. An error you handle calmly is
> better evidence than a build that never breaks.

---

## Move 5 — Verify (5 min)

**Goal:** distinguish "I generated code" from "I produced a correct result." Many candidates skip
this entirely; doing it puts you in a small minority.

Three checks, in order:

1. **Does it run?** Actually execute it. Show output.
2. **Is the output sane?** *"It says 340 duplicates out of 1,800. Let me eyeball a few to confirm
   they're genuinely duplicates and not a matching bug."*
3. **Spot-check against the raw data.** Pick one record, trace it end to end manually.

> *"Let me sanity-check this rather than trust it. If I pick this one article and follow it through,
> it should come out flagged as stale — and it does. Good, the logic is doing what I think it is."*

> **Why this works.** This is the *verification* half of "LLM driving," and it's the half that
> separates people who use these tools well from people who use them credulously. Given the invite
> encourages LLM use, they are certainly watching for whether you check the output.

State the limits honestly:

> *"Caveat — I'm matching duplicates on exact title. That'll miss near-duplicates with slightly
> different wording, and my guess is there are a fair number. Doing that properly needs fuzzy matching
> or embeddings, which I'd do with more time."*

> **Why this works.** Naming your own approach's weakness before anyone else does is a confidence
> signal, not a weakness signal. It also pre-empts the obvious follow-up question by answering it.

---

## Move 6 — Present (5–8 min)

**Goal:** consolidate. Assume the person you're talking to will summarise you to someone else — give
them the summary.

**Use this five-part close:**

> **1. What I did.** *"I took the knowledge-base export and built a pipeline that profiles it,
> deduplicates, flags stale pricing, and outputs clean JSONL plus a QA report."*
>
> **2. What I found.** *"340 exact duplicates, 12% of articles referencing prices that contradict
> another article, and about 200 with no language tag."*
>
> **3. What it means for the deployment.** *"The agent quoting wrong prices isn't a model problem —
> it's conflicting sources in the knowledge base. Which is good news, because it's fixable in days,
> not a fundamental limitation."*
>
> **4. What I'd do next, and who does it.** *"Next is fuzzy deduplication and getting their content
> team to arbitrate the price conflicts — I can flag them but I can't decide which price is correct.
> That's a customer dependency I'd raise in the next steering call."*
>
> **5. What worries me in production.** *"My concern is that this is a one-off clean of a recurring
> problem. If their help centre keeps producing duplicates, we're back here in two months. I'd want
> this as a scheduled, idempotent job with the QA report going to their content owner, not a
> one-time migration."*

> **Why part 3 is the most important.** It translates technical findings into deployment consequence.
> Anyone can report "340 duplicates." A deployment strategist says *"this means the launch date holds
> and the cause isn't the model."* That translation is the job.
>
> **Why part 4 matters.** Naming a **customer dependency** — something you cannot resolve alone —
> shows you understand that deployments are blocked by people at least as often as by code.
>
> **Why part 5 matters.** "One-off fix vs recurring process" is a systems-thinking distinction that
> maps directly to "set up to scale" in the job description.

---

## Emergency phrases

For when you're stuck. All of these are strictly better than silence.

| Situation | Say |
|---|---|
| No idea where to start | *"Let me start by just looking at the data, before I theorise about the cause."* |
| Don't know a term | *"I want to make sure I'm using that the way you are — do you mean X?"* |
| **Genuinely don't know** | *"I don't know that. My instinct is [X] — is that the right direction?"* |
| Losing the thread | *"Let me step back. The question is [restate]. I've established [Y]. So the next thing that matters is [Z]."* |
| Running out of time | *"I've got five minutes, so I'll stop building and make sure I can show you what works and what I'd do next."* |
| Build is broken | *"That's failing — and the error tells us something. Let me read it rather than guess."* |

> **On "I don't know."** Say it plainly, then immediately offer a direction. *"I don't know, but my
> instinct is X"* reads as honest and engaged. Bluffing a technical term to someone who knows the
> answer is the single fastest way to lose a technical round — and it's completely avoidable. Given
> they explicitly said they aren't expecting deep engineering expertise, **admitting a gap costs you
> almost nothing; getting caught bluffing costs you the interview.**

---

## Print this bit

```
1. CLARIFY   Restate. When did it start? Push or pull? What can I see?
2. MAP       Draw the flow. Enumerate where it can break. Name the owners.
3. SCOPE     "Three things worth doing. I'll do #2 because ___. Not #1 and #3 because ___."
4. BUILD     Look at the data FIRST. Small increments. Narrate. Errors are material.
5. VERIFY    Run it. Is the output sane? Spot-check one record. State the limits.
6. PRESENT   Did / Found / Means for deployment / Next + who / What worries me in production.
```
