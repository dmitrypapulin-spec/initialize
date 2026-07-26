# 03 — Driving the LLM

The invite says: *"You're welcome and encouraged to use whichever LLM/AI tools you're most comfortable
with… iterate with your LLM… if you're able to leverage an LLM to build something—great!"*

That is not politeness. **How you use the model is a graded dimension.** At a company whose entire
product is autonomous agents, your fluency with AI tooling is a direct proxy for whether you'll be
credible deploying their product. Treat this file as seriously as the technical primer.

---

## 1. Pick a tool that executes code

**This is the most consequential preparation decision you'll make.**

| Tool type | What you can show |
|---|---|
| Writes code only | A plausible script. Nobody knows if it works. |
| **Writes and runs code** | **Real output. Real row counts. Real errors, handled.** |

Use something that can actually execute: Claude with the analysis/code-execution tool, Claude Code, or
ChatGPT with code interpreter. Not a plain chat window.

> **Why this matters so much.** "Propose a working solution" is the stated task. *Working* is doing
> real work in that sentence. A candidate who says *"there are 340 duplicates — here's the output"*
> is in a different category from one who says *"this script would find duplicates."* The first has
> produced a finding. The second has produced a suggestion.
>
> It also protects you: if the model's code is wrong, execution catches it. Without execution you may
> confidently present broken logic — which is worse than presenting nothing.

**Prepare before the day:** have the tool open and logged in, have a scratch folder ready, have Python
available. Ten minutes of setup on the day is ten minutes not spent on the problem. See
`day-of-kit.md`.

---

## 2. The opening prompt

**Never paste the problem statement raw.** That's the single clearest tell of someone who doesn't use
these tools seriously.

Instead, give the model what a competent colleague would need: role, context, actual data, the
specific ask, and constraints.

### Template

```
You're helping me during a live technical interview, so favour small,
runnable steps over complete solutions.

CONTEXT: [customer, what they're deploying, the symptom]
DATA: [what I have — file, DB, API. Paste a real sample.]
GOAL: [the specific slice I've chosen]
CONSTRAINTS: Python standard library only. No external services.
             Print intermediate output so I can see what's happening.

First step only: [the profiling/inspection step]. Don't solve the whole
problem yet — show me what's actually in the data first.
```

> **Why "first step only" matters.** Ask for everything and you get 200 lines you can't read, can't
> verify, and can't explain. **You will be asked to explain it.** Small steps keep you in control of
> code you actually understand.
>
> **Why "print intermediate output" matters.** Visible output is what you show the interviewer. Silent
> code that returns a value gives you nothing to narrate.

### Always paste real data

```
Here are 3 actual records from the export:
{"id": 1041, "title": "Retourbeleid", "body": "<p>U kunt...", "updated": "2023-04-02", "lang": null}
{"id": 1042, "title": "Return policy", "body": "<p>You can...", "updated": null, "lang": "en"}
{"id": 1043, "title": "Retourbeleid", "body": "<p>U kunt...", "updated": "2024-11-30", "lang": "nl"}

Write code that profiles the full file: record count, fields present,
null counts per field, and duplicate titles.
```

> **Why this works.** The model now knows `updated` is sometimes null, `lang` is sometimes null, and
> records 1041/1043 are the same article at different dates. Given only a description, it writes
> code assuming clean data — and that code crashes on the first null. **Pasting three real records
> prevents more wasted iterations than any other single habit.**
>
> Say it out loud too: *"I'm giving it real records rather than describing the data, because it'll
> make wrong assumptions about the shape otherwise."* That sentence alone demonstrates you know how
> these tools fail.

---

## 3. Narrate while it works

**Silence is the top failure mode of this interview format.** The model takes 20 seconds to respond;
you go quiet; twenty seconds becomes two minutes; the interviewer is watching someone stare at a
screen and learning nothing about how you think.

**Narrate three things:**

**A. Before you prompt — say what you're asking for and why**
> *"I'm going to ask it to profile the file first rather than clean it, because I want to know how bad
> the damage is before I decide what cleaning is worth doing."*

**B. While reading the output — react**
> *"Okay — 1,800 records, but 340 duplicate titles. That's higher than I'd have guessed, and it's
> probably a big part of the inconsistent answers."*

**C. After — say what's next**
> *"Right, that confirms duplicates are worth handling. Next I want to check whether the duplicates
> actually conflict, or whether they're identical copies — because those need different fixes."*

> **Why this works.** The interviewer can't see your reasoning, only your screen and your mouth. The
> reasoning *is* what's being assessed. A candidate with a modest result and clear narration beats a
> candidate with a better result and no narration, essentially every time.

---

## 4. Verify — never trust the output

This is the half of "LLM driving" that separates competent users from credulous ones. Four checks:

**1. Did it run?** Execute it. Every time.

**2. Are the numbers plausible?**
> *"It says 340 duplicates. Let me print five of them and confirm they're genuinely duplicates rather
> than a matching bug."*

**3. Did it assume something false?** This is the most common LLM failure and the best one to catch
out loud:
> *"Hold on — it's assuming every record has an `updated` field, but we saw nulls in the profile.
> That'll crash or silently skip records. Let me correct it."*

**4. Does it answer the question I actually asked?** Models drift toward the generic version of your
problem:
> *"It's given me a general dedupe function, but what I need is dedupe *plus* which version is newest,
> because that determines which one we keep."*

> **Why catching an error out loud is worth so much.** It proves you're reading critically rather than
> pasting hopefully. **Deliberately look for something to catch, and say it when you find it.** If the
> model genuinely makes no mistakes, say what you checked instead: *"I checked it's handling the null
> dates — it is."* Visible verification is the point.

---

## 5. Correcting the model

Don't restart. Correct precisely, and say why:

```
That fails on records where `updated` is null — we saw about 200 of those
in the profile. Handle nulls explicitly: treat a missing date as unknown
rather than as oldest, and report the count separately so we know how many
we couldn't assess.
```

> **Why this works.** You cited the evidence (the profile), stated the required behaviour, and
> specified the reporting. That's how you brief a person, and it's how these models work best.
>
> **Trap avoided:** re-prompting with *"that doesn't work, try again"* is the amateur move. It
> discards your context and usually produces a different wrong answer. If you catch yourself doing
> that twice, stop and write one precise correction instead.

**When it's badly off track, reset cleanly rather than patching:**

> *"I'm going to restate the problem — it's drifted. Ignore the previous approach. Here's what I
> need: [restate], here's the actual data shape: [paste], here's the constraint I care about: [X]."*

> Say out loud: *"It's gone off track, so I'll re-anchor it rather than keep patching."* Recognising
> drift and resetting deliberately is itself a skill worth demonstrating.

---

## 6. What good looks like

Compressed transcript of a strong candidate's loop:

```
YOU (aloud): "First I want to see what's actually in this file."
YOU → LLM:   [template prompt + 3 real records + "profile only, don't solve yet"]
             ... runs ...
YOU (aloud): "1,800 records, 340 duplicate titles, 200 with no language tag,
              and 15% have no updated date. The nulls are the interesting bit —
              it means I can't use recency to pick a winner for all of them."
YOU → LLM:   "Now show me the duplicate groups where the bodies DIFFER —
              identical copies are harmless, conflicting versions aren't."
             ... runs, errors on null dates ...
YOU (aloud): "Good — it's crashed exactly where I expected, on the null dates.
              That's the assumption I flagged."
YOU → LLM:   [precise correction citing the profile]
             ... runs ...
YOU (aloud): "So of 340 duplicates, 112 have conflicting bodies. Those 112 are
              the ones causing wrong answers. That's my actual finding, and it's
              a much smaller problem than 'the knowledge base is a mess.'"
```

> Note what happened: they never wrote a line of code themselves, and they clearly ran the session.
> They predicted a failure, the failure occurred, they said so. They ended with a number that
> *changes the deployment plan.* That's a strong technical round for this role.

---

## 7. What bad looks like

| Anti-pattern | Why it costs you |
|---|---|
| Pasting the problem statement raw | Signals you don't use these tools seriously |
| Going silent for minutes | Removes the only evidence of your thinking |
| Accepting first output uncritically | Fails the verification half of the rubric |
| Asking for the complete solution at once | You get code you can't explain — and you'll be asked |
| Presenting code that was never run | "Working solution" was the explicit ask |
| *"That doesn't work, try again"* | Discards context, produces a different wrong answer |
| Apologising for using AI | They encouraged it. Confidence, not apology. |
| Hiding that the model made an error | Catching it is worth more than it never happening |

---

## 8. Three prompts to have ready

Save these somewhere you can paste from. Fill the brackets on the day.

**Profile any dataset**
```
Python standard library only. Print results, don't return them.

Here are 3 real records:
[PASTE]

Profile the full file at [PATH]: total records, all field names seen,
count of nulls/missing per field, distinct values for any field with
under 20 distinct values, and the top 10 most repeated values for [KEY FIELD].

Profiling only — don't clean anything yet.
```

**Explore an unfamiliar database**
```
SQLite DB at [PATH], accessed via Python's sqlite3 module (no CLI available).

First: list all tables and their columns and types.
Then, for each table: row count and a sample of 3 rows.
Print everything clearly. Don't analyse yet — I want to see the schema first.
```

**Understand a messy API response**
```
Here are 3 real responses from [ENDPOINT]:
[PASTE]

1. Show me the full field structure, marking which fields appear in all
   three vs only some.
2. Flag any field whose values are inconsistently formatted
   (mixed case, mixed types, mixed enums).
3. Write a function that extracts [FIELD] safely, returning an explicit
   "unknown" if it's missing or unrecognised rather than guessing.
```

> **That last instruction — return "unknown" rather than guessing — is deliberate, and worth saying
> out loud.** It connects to the sharpest point in the primer: with an agent, bad data doesn't throw
> an error, it becomes a confident wrong answer to a customer. Designing for explicit unknowns is how
> you prevent that. Saying so demonstrates you understand what makes *agent* deployments different
> from software deployments.
