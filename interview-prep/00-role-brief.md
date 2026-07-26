# 00 — Role Brief: Wonderful, Deployment Strategist

Read this once now, and again the morning of the interview. Everything marked **[verify]** comes from
secondary sources that disagreed with each other — check it against the company's own site or your
recruiter before you repeat it out loud.

---

## 1. The company, in the form you'd say it out loud

Wonderful builds **autonomous AI agents for enterprise customer service** — voice, chat, email, and
back-office workflows. Founded 2024, headquartered in **Amsterdam**. It has raised roughly **$284M–$368M
across seed, Series A and Series B [verify]**, most recently at a reported **$2B valuation [verify]**,
with Index Ventures, Bessemer, Insight Partners and IVP on the cap table.

The number they market on: agents resolve **80%+ of customer interactions without human escalation**,
across **30+ markets**.

### The strategic wedge — this is the part that matters for your interview

Most customer-service AI is built English-first and then translated. Wonderful's thesis is the
opposite: **serve non-English and multi-market enterprises properly**, with *embedded country teams*
who have cultural and regulatory fluency, rather than one generic multilingual model sprayed across
every geography.

> **Why you care:** this single fact should shape half your answers. Whenever a scenario involves
> multiple markets, your instinct should be *"the per-market differences are the hard part"* —
> language, tone, local regulation, local systems, local business rules. That is the company's whole
> reason to exist. A candidate who reasons that way sounds like they already work there.

Expansion path: Germany, Austria, Nordics and Portugal through 2025; APAC from early 2026.
Infrastructure: they are a public Google Cloud customer.

---

## 2. The product surface — the nouns you should be able to use naturally

You do not need to know how these are built. You need to say them without hesitation, and know which
one a given problem belongs to. When you're in the interview and you can name the right component,
you sound like an insider; when you say "the AI thing," you sound like a tourist.

| Component | What it is | The problem it owns |
|---|---|---|
| **Agent Builder** | Configure agents in natural language. Notably, the builder is *itself* an autonomous agent. | "How do we create and change agent behaviour without engineers?" |
| **Skills** | Specialised, reusable capabilities you equip an agent with | "The agent needs to *do* a thing — issue a refund, check an order" |
| **Guardrails** | Boundaries for safe and compliant operation | "The agent must never promise a refund it can't authorise" |
| **Knowledge Management** | Securely connects agents to sources of truth | "The agent needs to *know* a thing — policy, pricing, product detail" |
| **Low-code editor** | Precise control over logic and integrations | "The natural-language config isn't precise enough for this edge case" |
| **Integrations (API / MCP)** | Agents connect to real systems to access data and take action | "The agent needs to reach the CRM / OMS / ticketing system" |

**The single most useful distinction in this whole document:**

> **Knowledge** is what the agent *knows* (retrieved documents, policy, FAQs).
> **Skills/tools** are what the agent *does* (call an API, write a record).
>
> Almost every customer problem you'll be handed in the interview is really one or the other.
> "The agent gave a wrong answer about our return policy" → knowledge problem.
> "The agent can't tell me where my parcel is" → tools/integration problem.
> Diagnosing which one, out loud, in the first two minutes, is a strong signal.

---

## 3. The role, per the actual job description

You own successful delivery of AI solutions for enterprise customers — scoping through production
launch. Concretely:

- Own and lead delivery of the platform and agents for enterprise customers
- Scope requirements and **success metrics**
- Coordinate platform implementation and integrations toward production launch
- Align Product, Engineering and customer teams on deliverables and timelines
- Track progress, manage risks
- **Monitor AI agent performance in production**
- Identify new AI use cases to expand adoption

Requirements: 2–5 years in technical program management, delivery, consulting, investment banking or
fast-growing startups. Strong project management, organisation, communication. **Comfort with
technical concepts such as APIs, data flows and system integrations.** Multi-stakeholder management.
Proactive, hands-on. BSc in CS or a related technical field *preferred*. Nice-to-have: engineering
background, hands-on technical experience, experience supporting production software launches.

> **Read the requirements honestly.** "Consulting" is named as a *qualifying* background. The CS degree
> is *preferred*, not required. The technical bar is stated as **comfort**, not expertise. You are not
> a compromise candidate who needs to hide a gap — you're the named profile, and the interview is
> checking that the "comfort with APIs, data flows and integrations" clause is true. That's a
> checkable, learnable, finite thing. That is exactly what this prep pack closes.

---

## 4. The loop

| Stage | What it is |
|---|---|
| 1. HR screen | Background, motivation, logistics |
| 2. Case study | Business-side deployment case |
| **3. Technical interview** | **← the one you're preparing for** |
| 4. Final call with CEO | Judgment, ambition, culture |

Glassdoor data points: ~57% positive experience, difficulty **3.14/5**. One candidate reported being
told mid-loop that there would be *more* rounds than HR originally outlined — so **don't be thrown if
a fifth stage appears.** Treat it as normal, not as a bad signal.

---

## 5. What the technical round actually is

From your invite, verbatim:

> "As part of the technical interview, we'll explore the technical aspects of a customer issue. You're
> welcome and encouraged to use whichever LLM/AI tools you're most comfortable with. During the
> session, you'll have time to understand the problem, iterate with your LLM, and propose a working
> solution for part of it. We're not expecting deep engineering expertise, but we do look for a solid
> understanding of common components you may encounter day-to-day (such as APIs, databases, JSON data,
> ETLs, etc.). And if you're able to leverage an LLM to build something—great!"

Decoded, phrase by phrase — this is the most important table in this file:

| What they wrote | What it actually means for you |
|---|---|
| "the technical aspects of a **customer issue**" | It's a *real* messy scenario, not a puzzle. There's no clean answer. Ambiguity is deliberate. |
| "**whichever LLM/AI tools** you're most comfortable with" | Using an LLM is *expected*, not tolerated. Not using one is the anomaly. |
| "time to **understand the problem**" | There is an explicit budget for clarifying questions. Spending it is scored. Skipping it is a flag. |
| "**iterate** with your LLM" | They want to watch the loop — prompt, read output, correct, re-prompt. Not one perfect prompt. |
| "a working solution for **part of it**" | **Scoping is graded.** Solving a well-chosen slice beats gesturing at the whole. Say which part, and why. |
| "**not expecting deep engineering expertise**" | Genuinely true. Stop trying to sound like an engineer. |
| "solid understanding of **common components**" | APIs, databases, JSON, ETL. Named explicitly. This is the checklist. See `01-technical-primer.md`. |
| "if you're able to **build something—great!**" | Upside, not baseline. Something small that *runs* beats something large that doesn't. |

---

## 6. The scoring rubric

Nobody will show you this, but this is what's being judged. Read the 2/5 column carefully — most
failure is not from lacking knowledge, it's from these specific behaviours.

### Dimension 1 — Decomposition

| 5/5 | 2/5 |
|---|---|
| Restates the problem in their own words, separates symptom from cause, names 2–3 candidate causes, picks one slice and **says why that one** | Starts solving the first thing mentioned. Never names what they're *not* doing. Tries to boil the ocean and finishes nothing. |

### Dimension 2 — Component fluency

| 5/5 | 2/5 |
|---|---|
| Uses "endpoint," "rate limit," "schema," "batch job," "join" correctly and casually. Asks *"is this a push or a pull?"* Knows what breaks when data is stale. | Vague nouns — "the system," "the data," "the integration." Can't say concretely how information gets from A to B. Or: overclaims, then can't explain a term when asked. |

### Dimension 3 — LLM driving

| 5/5 | 2/5 |
|---|---|
| Gives the model real context and constraints. Reads output critically, spots a wrong assumption, corrects it. **Verifies against actual data.** Narrates throughout. | Pastes the problem statement raw, accepts output uncritically, goes silent for four minutes, presents code that was never run. |

### Dimension 4 — Narration & risk

| 5/5 | 2/5 |
|---|---|
| Thinks out loud. States assumptions as assumptions. Ends with *"here's what would break in production, and here's what I'd check next"* | Silence, then a finished answer. No assumptions surfaced. Presents the happy path as if it were the whole story. |

**The compressed version, if you remember nothing else:**
**Ask before you build. Name the slice. Talk while you work. End on risks.**

---

## 7. Five things to have ready for "any questions for us?"

Good questions here are cheap points and most candidates waste them. These are calibrated to show you
understand the business, not just the role.

1. "When a deployment slips, what's usually the cause — the customer's data being messier than
   expected, integration access, or internal alignment on scope?"
2. "How much of a new deployment is genuinely new build versus reusing skills and patterns from a
   previous customer in the same vertical?"
3. "You differentiate on embedded local teams. How does a Deployment Strategist split responsibility
   with the country team — do I own the technical build and they own market fit, or is it blended?"
4. "What does the handoff to steady-state look like? Do I keep monitoring agent performance after
   launch, or does that pass to a success team?"
5. "What separates a Deployment Strategist who's doing well at six months from one who's struggling?"

> Question 3 is the strongest. It proves you read past the product page into the operating model —
> and it's the one most candidates can't ask.
