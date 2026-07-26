# Scenario C — BRIEF

> **Safe to read.** No findings, no causes, no answers. `SOLUTION.md` is the spoiler — don't open it
> until you've made your attempt.

**Type:** production debugging / SQL analysis
**Suggested time:** 45 minutes
**Difficulty:** the hardest of the five, and the closest to the actual job

---

## Setup

```bash
cd interview-prep/scenarios/C-containment-drop
python3 generate_data.py
```

Produces `agent_analytics.db` (SQLite) and `transcripts.jsonl`.

No `sqlite3` CLI in this container — use Python's `sqlite3` module. That's a fine thing to say out
loud: *"no CLI here, I'll query it from Python."*

---

## The prompt

> **[INTERVIEWER]**
>
> This one's live, not a launch. Dutch telco, been in production about two months across three
> markets — Netherlands, Germany, Austria — on chat, voice and email.
>
> It launched well. Containment was running around 74%, which was comfortably above the 70% we
> committed to in the contract. It's now sitting around 50% and it's been sliding for about three
> weeks.
>
> Their COO raised it directly with our VP yesterday. He's asking whether the product is degrading —
> his words were "is your AI getting worse?" There's a QBR on Friday and we need something better
> than "we're looking into it."
>
> You've got our analytics database and the conversation transcripts. Same offer as always — use
> whatever tooling you like. Tell me what's going on.

---

## What you have

**`agent_analytics.db`** — three tables. Discover the schema yourself; that's the first thing
you'd do on a real account.

**`transcripts.jsonl`** — one JSON object per conversation, with the turns.

That's genuinely all you get. Everything else you either ask me for or find in the data.

---

## What's being assessed

Same rubric as always, but weighted differently here — this scenario is much more about
**decomposition** and **narration** than about the code:

| Dimension | What good looks like here |
|---|---|
| Decomposition | Do you segment before you theorise? Do you find that there's more than one thing going on? |
| Component fluency | Schema exploration, joins, rates rather than counts, time-bucketing |
| LLM driving | Do you feed it the schema before asking for analysis, or ask it to guess? |
| Narration & risk | Can you rank the causes by owner and fix cost, not just list them? |

**A warning about this one.** The obvious move is to find *a* cause and stop. Ask yourself whether
the numbers you're looking at are fully explained by what you've found, or whether there's a
residual you haven't accounted for. The interviewer will push on exactly that.

---

## Rules if you're drilling it properly

1. Timer on, 45 minutes.
2. Ask me clarifying questions — I'll answer in character.
3. Narrate. Type what you'd be saying out loud.
4. Announce your slice before you build.
5. Close with: did / found / **means for the deployment** / next and who owns it / what worries you
   in production.

The COO asked "is your AI getting worse?" Your close has to answer that question directly, in a
sentence he could repeat to his board.
