# Scenario A — "The agent is quoting the wrong prices"

**Type:** ETL / JSON / data quality
**Mode:** SHADOW. Read this one; don't try to perform it yet.
**Real artifacts in this folder:** `generate_export.py`, `step1_profile.py`, `step2_clean.py`
**Every number below is real output from those scripts.** Nothing here is invented — run them yourself.

---

## How to use this file

Read it straight through once, for the flow. Then read it a second time paying attention only to the
`> **Why this works**` blocks — that's the transferable part. The specific facts about Dutch telcos are
disposable; the *moves* are the point.

Setup, if you want to run it:

```bash
cd interview-prep/scenarios/A-knowledge-base-mess
python3 generate_export.py    # writes kb_export.json (1,900 messy articles)
python3 step1_profile.py      # the profiling step
python3 step2_clean.py        # the cleaning pipeline + QA report
```

---

## The prompt, as the interviewer gives it

> **[INTERVIEWER]** So — one of our customers is a telco in the Netherlands. They're launching a chat
> agent for Dutch and German consumer support. We're about three weeks from go-live and their CX
> director escalated to us yesterday: during UAT the agent quoted a customer the wrong monthly price
> for one of their SIM-only plans. Twice, actually, with two different wrong numbers.
>
> They've given us their help-centre export. It's a JSON file. Have a look and tell me how you'd
> approach it — you're welcome to use whatever AI tooling you like. We've got about an hour.

> **Notice what just happened.** You were given a *symptom* ("wrong prices"), a *deadline* ("three
> weeks"), a *political situation* ("CX director escalated"), and a *dataset*. A weak candidate opens
> the file. A strong candidate asks four questions first.

---

## Move 1 — Clarify (≈6 minutes)

> **[YOU]** Let me play that back first. They're three weeks from launching Dutch and German chat, and
> during UAT the agent gave a customer two different wrong prices for the same SIM-only plan. And the
> knowledge behind it is a help-centre export they've handed us. Have I got that right?

> **[INTERVIEWER]** That's right.

> **Why this works.** Restating buys you ten seconds of thinking time, proves you listened, and gives
> the interviewer a cheap chance to correct you before you spend twenty minutes going the wrong way.
> The detail that matters is *two different wrong numbers* — that's not random model error, that's a
> pattern, and you should register it.

> **[YOU]** Two questions before I open the file. First — **two different wrong prices for the same
> plan** is interesting. That doesn't look like the model inventing a number; that looks like it found
> two sources that disagree. Do we know if their help centre has multiple articles about the same
> plan?
>
> Second — did anything change recently? Did they reprice, or run a promotion, in the last year or so?

> **[INTERVIEWER]** Good instinct. They did do a price increase — I think early last year. And yes,
> their help centre is old, there's been a few migrations into it.

> **Why this works — this is the highest-value exchange in the whole interview.** You have converted
> "the AI is hallucinating prices" into "the knowledge base probably contains both the old and the new
> price." That reframe is worth more than everything you build afterwards, because it changes *who
> owns the problem* — it's a data problem, not a model problem.
>
> The two questions that got you there were **"is there more than one source?"** and **"what changed
> and when?"** Those two generalise to almost every scenario you'll ever be given.
>
> **Trap avoided:** the weak version of this is *"okay, so the model is hallucinating — should we tune
> the prompt?"* That sends you down a two-week road to nowhere, because the prompt isn't the problem.

> **[YOU]** Two more, then I'll dig in. What access do I actually have — just this export, or can I
> see their live help centre and the agent's conversation logs? And is this export a one-off dump for
> us to clean, or is it a recurring sync that'll run every night after launch?

> **[INTERVIEWER]** Just the export for now. And it's meant to become a recurring sync, yes.

> **Why this works.** The first question establishes the boundary of what you can conclude — you'll be
> honest later about what you *can't* see. The second is the deployment strategist's question: **a
> one-off clean and a recurring pipeline are different projects.** If this runs nightly, then anything
> you fix by hand comes back next week. You've quietly established that the real deliverable is a
> repeatable job, not a cleaned file. Come back to this at the end — it's your strongest closing point.

> **[YOU]** Right, that's enough to start. My working hypothesis is that the help centre contains
> multiple versions of the same article — some pre-price-increase — and the agent is retrieving the
> stale one some of the time. I'll test that rather than assume it. Tell me if I drift.

---

## Move 2 — Map the flow (≈3 minutes)

> **[YOU]** Before I open it — let me be clear about where things can break, because "the agent said
> something wrong" has four possible causes and they have four different owners.

```
[Their help centre]  ──export──▶  [JSON file]  ──ETL──▶  [Knowledge store]
                                                               │ retrieval
                                                               ▼
                                                          [Agent] ──▶ [Customer]
```

> **[YOU]** So: (1) the source content is wrong or contradictory, (2) the ETL mangles or duplicates it,
> (3) retrieval finds the wrong chunk even though the right one exists, or (4) retrieval is fine and
> the model phrases it badly. Given they told us the agent gave *two different* wrong prices, I'd bet
> on (1) — contradictory sources. That's also the cheapest to check, so it's where I'll start.

> **Why this works.** You enumerated the fault surface and then *ranked* it by likelihood and cost to
> test. That's the actual discipline. And notice you tied the ranking to evidence you already have
> ("two different wrong prices"), rather than to a hunch.
>
> This is also where the primer's three retrieval failure modes earn their keep — **coverage gap,
> retrieval miss, conflicting sources.** Naming "conflicting sources" specifically is a phrase that
> lands.

---

## Move 3 — Scope the slice (≈2 minutes)

> **[YOU]** There are three things worth doing here:
>
> 1. Build the full production ETL — clean, dedupe, language-tag, load, scheduled nightly.
> 2. Profile the export and quantify the contradictions, so we know whether the hypothesis is right
>    and how big the problem actually is.
> 3. Tune retrieval so it prefers recent content.
>
> In the time we have I'm going to do **(2)**, and I want to say why. Number 3 is premature — if the
> source data contradicts itself, better retrieval just picks a wrong answer more consistently. And
> number 1 is the real deliverable, but I'd be building it blind; the whole timeline risk in an ETL is
> the transform, and I don't yet know how bad the transform needs to be.
>
> So: quantify first, and the profile tells us whether three weeks is realistic. If that's the wrong
> call, say so now.

> **[INTERVIEWER]** No, that's the right call.

> **Why this works, and this is the move most candidates skip.** Four things happened in that
> paragraph: you demonstrated you can see the whole problem; you picked the smallest piece; you gave a
> *technical* reason for the ranking ("better retrieval over contradictory data just makes you
> consistently wrong" is a genuinely good line); and you tied the choice back to the thing the
> business actually cares about — **does the launch date hold**.
>
> **Trap avoided:** attempting the full ETL. You'd have written a lot of code, finished none of it,
> and produced no finding. A finished small thing beats an unfinished big thing every single time in
> this format.

---

## Move 4 — Build (≈25 minutes)

### 4a. Look at the data first

> **[YOU]** First thing I always do is just look at what's in the file. I'm not going to design against
> the shape I *assume* it has.

You open the file and copy three real records into your LLM. **Say why you're doing that:**

> **[YOU]** I'm pasting real records rather than describing the data, because otherwise it'll write
> code that assumes everything's clean and crash on the first null.

**Your prompt:**

```
You're helping me in a live technical interview — favour small runnable steps
over complete solutions.

CONTEXT: Dutch telco help-centre export. Agent is quoting wrong prices in UAT.
Hypothesis: duplicate articles with contradictory prices.

Here are 3 real records from kb_export.json (structure: {"articles": [...]}):

{"id": 2443, "title": "Datenpaket 5GB", "body": "<div class=\"article-body\"><p>Sie
 können dies über Mein Konto verwalten... Der Preis beträgt 7,50 € pro Monat.</p></div>",
 "lang": "de", "category": "Mobiel", "updated": "2024-03-11", "url": "..."}
{"id": 1943, "title": "Internetsnelheid meten", "body": "U kunt dit regelen via
 Mijn Account...", "lang": null, "category": null, "updated": "17/08/2023", "url": "..."}
{"id": 2786, "title": "Modem installieren (archief)", "body": "<p>Sie können...",
 "lang": "de", "category": "Archief", "updated": null, "url": "..."}

PROFILE ONLY — don't clean anything yet. Python standard library, print results.
I want: total count; every field name seen; per field the count of missing-key vs
null vs empty-string; distribution of `lang`; the formats present in `updated`;
duplicate title counts; how many bodies contain HTML; how many quote a price.
```

> **Why this prompt is good, point by point.** It states the hypothesis, so the model helps you test
> it rather than solving a generic problem. It pastes **real** records showing `lang: null`,
> `updated: null`, and *two different date formats* — so the generated code handles them from the
> start. It says "profile only," keeping the output small enough that you can read and explain it. And
> it distinguishes **missing key vs null vs empty string**, which is a detail that quietly signals you
> know how data actually breaks.

**Real output** (`step1_profile.py`):

```
Total articles: 1900

--- Field presence ---
field         present  missing     null    empty
id               1900        0        0        0
title            1900        0        0        0
body             1900        0        2       18
lang             1875       25      269        0
category         1875       25      272        0
updated          1875       25      141        0

--- Language tags ---
  en                 558  (29.4%)
  de                 526  (27.7%)
  nl                 522  (27.5%)
  <MISSING/NULL>     294  (15.5%)

--- 'updated' field formats ---
  YYYY-MM-DD                 918  (48.3%)
  YYYY-MM-DDThh:mm:ssZ       466  (24.5%)
  DD/MM/YYYY                 350  (18.4%)
  <MISSING/NULL>             166  (8.7%)

--- Duplicate titles ---
  Distinct titles:                 1138
  Titles appearing more than once: 487
  Records inside those groups:     1249 (65.7% of export)

  Top 10 most repeated titles:
     11x  TV Pakket
     11x  Sim Only Premium
      9x  Sim Only Plus

--- Body content ---
  Contains HTML markup:   1533  (80.7%)
  Effectively empty:        35  (1.8%)

--- Prices ---
  Articles quoting a price: 912 (48.0%)
```

### 4b. React to it out loud

> **[YOU]** Okay, several things here.
>
> The headline: 1,900 articles but only 1,138 distinct titles. 487 titles appear more than once, and
> two-thirds of the export sits inside a duplicate group. So the hypothesis holds — there's
> substantial duplication.
>
> `Sim Only Premium` appears eleven times. That's very likely our reported bug right there.
>
> Three things I wasn't expecting. **15% have no language tag at all** — that matters a lot for a
> Dutch/German launch, because if we can't tell what language an article is in, we can't reliably
> serve the right one. **The `updated` field has three different date formats in it** — ISO, ISO with
> time, and DD/MM/YYYY — plus 8.7% missing. Anything naive that parses that will silently drop or
> misread a fifth of the file. And **80% of bodies have raw HTML in them**, which is noise going into
> retrieval.
>
> One thing I want to be careful about, though: duplicate *title* isn't the same as duplicate
> *content*. Two copies saying the same thing are harmless noise. Two copies saying *different* things
> are what breaks the agent. That distinction is the actual finding, and I don't have it yet.

> **Why this is a strong moment.** You reported the numbers, then you did three things most candidates
> don't. You flagged what *surprised* you — the three date formats — which is genuine engagement with
> real data rather than pattern-matching. You connected each finding to a **deployment consequence**
> ("no language tag matters for a Dutch/German launch") instead of just listing defects. And critically
> you **caught the limitation of your own metric**: duplicate title ≠ duplicate content. That last one
> is the sentence that makes an interviewer sit up, because it's the difference between reporting data
> and reasoning about it.

### 4c. Sharpen the question

> **[YOU]** So the next step is the one that actually answers the customer's question: of those
> duplicate groups, how many *conflict* — and specifically, how many quote different prices?

**Your next prompt:**

```
Good. Now the distinction that matters: within each duplicate-title group,
separate groups where all bodies are IDENTICAL (harmless) from groups where
bodies DIFFER (these cause contradictory answers).

For the differing groups, extract any € prices from each body and flag groups
where two versions quote DIFFERENT prices for the same title.

Notes on the data, from the profile:
- `updated` has 3 formats (YYYY-MM-DD, YYYY-MM-DDTHH:MM:SSZ, DD/MM/YYYY) and
  ~166 are missing. Parse all three; treat unparseable/missing as UNKNOWN,
  don't default to old or new.
- Strip HTML before comparing bodies, or every comparison will be noise.
- Group by (title, language), not title alone — the same title exists in
  multiple languages and those aren't duplicates of each other.
```

> **Why this prompt is strong.** You fed back what the profile taught you, so the model doesn't
> rediscover the date problem by crashing. **"Treat unparseable as UNKNOWN, don't default"** is the
> instruction that prevents a subtle, invisible bug — defaulting a missing date to 1970 would make
> stale articles look ancient and skew every conclusion. And grouping by `(title, language)` rather
> than title is a correctness point you spotted yourself.
>
> Say that last one out loud: *"I need to group by title and language together — 'Sim Only Premium'
> exists in Dutch and German and those aren't duplicates of each other, they're translations."*

**Real output** (`step2_clean.py`):

```
Source records:              1900
Dropped (empty body):        35

--- Language ---
  Backfilled by detection:   294
  Still unknown:             0
  Tag contradicts body:      40   <-- retrieval hazard

--- Dates ---
  Missing:                   166
  Unparseable after 3 fmts:  0

--- Duplicates ---
  Title+lang groups:         1147
  Exact-duplicate groups:    186  (263 records collapsed, harmless)
  CONFLICTING groups:        296  (751 records)   <-- these cause wrong answers
  ...of which price clashes: 210

--- Stale (>18 months) ---
  Stale articles:            468
  ...quoting a price:        145   <-- worst category

--- Output ---
  Publishable now:           469  -> kb_clean.jsonl
  Held back, stale:          468
  Held back, owner review:   514

--- Sample price conflicts (customer must arbitrate) ---

  "Glasfaseranschluss für Geschäftskunden" [de] -> €31.88, €42.50
      id=2544  updated=2021-05-10    €31.88
      id=1744  updated=2024-12-22    €42.50
      id=2380  updated=2024-12-22    €42.50

  "Data bundle 20GB requesting" [en] -> €11.90, €14.00
      id=2497  updated=2021-05-28    €11.90
      id=1207  updated=2024-12-25    €14.00

  "Zusätzliche SIM-Karte - Übersicht" [de] -> €3.60, €4.50
      id=2446  updated=2021-04-24    €3.60
      id=2029  updated=2025-11-20    €4.50
```

### 4d. The finding

> **[YOU]** There it is. **210 titles where two versions quote different prices for the same product.**
> And look at the pattern — the cheaper number is always on the older article. `Data bundle 20GB` is
> €11.90 on a 2021 article and €14.00 on a 2024 one. That's exactly the price increase they mentioned.
> Both articles are still live, and the agent is picking whichever one retrieval surfaces.
>
> So this isn't the model hallucinating. The model is faithfully reporting a document that says €11.90.
> The document is the problem.

> **Why this lands.** You didn't stop at the number — you showed the *mechanism*, with a specific
> example an interviewer can verify at a glance. And you delivered the reframe in one clean sentence:
> **"the model is faithfully reporting a document that's wrong."** That sentence exonerates the
> product, identifies the true owner of the fix, and tells the customer what to do. It's the single
> most useful thing you say all hour.

---

## Move 5 — Verify (≈4 minutes)

> **[YOU]** Before I present this, let me sanity-check it rather than trust it.

> **[YOU]** First — is the price extraction actually right, or is it picking up other numbers? Let me
> pull a raw body and look. ... Good, `Der Preis beträgt 31,88 € pro Monat` — that's a genuine price,
> and it's handling the European comma decimal and the euro symbol on either side.
>
> Second — 296 conflicting groups but only 210 price clashes. So 86 groups differ in wording without
> a price conflict. I should check those aren't a bug in my comparison... they're not, they're
> articles where the process description changed. Those are lower priority: annoying, not wrong.
>
> Third, the number that actually worries me: **only 469 of 1,900 articles are safe to publish today.**
> 468 are stale, 514 need someone at the customer to make a decision. That's not a data-cleaning
> finding, that's a launch-readiness finding.

Then, unprompted, the limits:

> **[YOU]** Three caveats I want to be upfront about.
>
> I'm matching duplicates on **exact title**. That will miss near-duplicates — "Sim Only Premium" versus
> "Sim Only Premium - voorwaarden" are almost certainly about the same thing and I'm treating them as
> distinct. So **210 is a floor, not a ceiling.** Doing it properly needs fuzzy matching or embeddings.
>
> My language detection is a stopword heuristic. It backfilled all 294 missing tags and flagged 40
> where the tag contradicts the body — an English title with a Dutch body, which is a real retrieval
> hazard — but for short articles it's unreliable and I'd want a proper library in production.
>
> And I'm treating "not updated in 18 months" as stale, which is a guess. The customer should set that
> threshold, not me.

> **Why this section matters more than it looks.** Verification is the half of "LLM driving" that
> separates competent use from credulous use — and given the invite explicitly encourages AI tooling,
> they are certainly watching for whether you check the output.
>
> **"210 is a floor, not a ceiling"** is the standout line. You've told them your number is
> conservative, which makes it more credible, not less, and it pre-empts the obvious challenge by
> answering it before it's asked. Naming your own method's weakness first is a confidence signal.

---

## Move 6 — Present (≈6 minutes)

> **[YOU]** Let me summarise where I got to.
>
> **What I did.** I profiled the export, then built a pipeline that strips HTML, normalises three
> different date formats, backfills missing language tags, groups duplicates by title and language,
> and separates harmless identical copies from genuinely conflicting versions. It outputs clean JSONL
> plus a QA report.
>
> **What I found.** 1,900 articles, 1,138 distinct titles. 186 groups are exact duplicates — noise,
> safe to collapse. But **296 groups genuinely conflict, and 210 of those quote different prices for
> the same product**, with the cheaper price consistently on the older article. That's their price
> increase, still live in the help centre.
>
> **What it means for the deployment.** The good news is that this isn't a model problem or a platform
> problem — the agent is accurately reporting a document that contradicts another document. That's
> fixable in days rather than being a fundamental limitation. The less good news is that only about
> **a quarter of their knowledge base is safe to publish as-is**: 469 articles clean, 468 stale, and
> 514 needing a decision from someone at the customer.
>
> **What I'd do next, and who does it.** Two threads in parallel. On our side, fuzzy deduplication —
> exact-title matching is undercounting. On their side, and this is a customer dependency I'd raise
> today: **210 price conflicts need their content owner to say which price is correct.** I can detect
> a contradiction; I can't know which number is right, and I shouldn't guess — that's what the agent
> would be telling customers to pay.
>
> On the three-week timeline: I'd say it holds, but only if that arbitration starts this week. It's
> not our engineering effort that's on the critical path, it's their content decision. I'd want that
> named as a dependency with an owner in the next steering call.
>
> **What worries me in production.** This is a one-off clean of what's going to be a recurring sync.
> If their help centre keeps producing duplicates — and it will, that's how it got this way — we're
> back here in two months, except by then it's a live agent giving customers wrong prices rather than
> a UAT finding. So I'd want this as a scheduled idempotent job, keyed so re-running doesn't duplicate,
> with the QA report going to their content owner every run. Make the contradiction count a metric they
> watch, not a thing we discover.

> **Why each part earns its place.**
>
> **"What it means"** is the deployment-strategist move: you translated a technical finding into
> project consequence and, critically, into *good news framed honestly*. "Not a model problem" protects
> the product; "only a quarter is publishable" doesn't hide the bad news.
>
> **"Who does it"** — naming a **customer dependency** you cannot resolve alone is the sentence that
> most distinguishes someone who has actually delivered projects. And *"I can detect a contradiction;
> I can't know which price is correct"* shows judgment about the limits of your own authority. Auto-
> picking the newest price would have been easy and would have been wrong.
>
> **The timeline verdict** — "it holds, but only if arbitration starts this week" — is what the CX
> director actually asked. Answering the unasked business question is a strong close.
>
> **"What worries me"** converts a cleanup into a **process**, which maps straight onto "set up to
> scale" in the job description. And *"make the contradiction count a metric they watch, not a thing
> we discover"* is the kind of line that gets repeated in the debrief.

---

## Debrief

### The five sentences to steal

1. *"Two different wrong prices doesn't look like hallucination, it looks like two sources that
   disagree."* — reframes symptom into cause
2. *"Better retrieval over contradictory data just makes you consistently wrong."* — kills the wrong fix
3. *"Duplicate title isn't the same as duplicate content."* — catching your own metric's limit
4. *"The model is faithfully reporting a document that's wrong."* — the reframe that relocates ownership
5. *"I can detect the contradiction; I can't decide which price is correct — that's the customer's call."*
   — judgment about your own authority

### The four traps

| Trap | What happens |
|---|---|
| Opening the file before asking questions | You miss the price-increase clue and debug blind for 40 minutes |
| Treating it as a model/prompt problem | Two weeks of prompt tuning, symptom unchanged |
| Attempting the full production ETL | Lots of code, no finding, nothing runs at the end |
| Auto-resolving price conflicts by recency | Looks decisive, is actually you deciding what customers get charged |

### Scored against the rubric

| Dimension | What earned it |
|---|---|
| **Decomposition** | Symptom→cause reframe; three options named; slice chosen with a stated reason |
| **Component fluency** | ETL framing, date-format normalisation, idempotent recurring sync, group-by-(title,lang) |
| **LLM driving** | Real records pasted; profile-before-solve; profile findings fed into the next prompt; explicit "don't default unknown dates" |
| **Narration & risk** | Reacted to surprises out loud; stated three caveats unprompted; "210 is a floor"; closed on the recurring-sync risk |

### The one thing to take away

The technical work here was not hard — strip HTML, parse dates, group, compare. Any LLM writes it in
four minutes.

**What made this a strong hour was the two questions asked before opening the file.** "Is there more
than one source?" and "what changed recently?" turned an open-ended data-cleaning exercise into a
specific, testable hypothesis that turned out to be right.

That's the job. The building is table stakes; the framing is the value.

---

**Next:** `../B-order-status-api/README.md` — an integration problem, where the data isn't a file you
can clean but a live API that's slow, rate-limited, and inconsistent.
