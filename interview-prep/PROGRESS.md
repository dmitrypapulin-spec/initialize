# Progress

Interview: **Wonderful — Deployment Strategist, technical round.**
Method: shadow the model answers first, then perform them under questioning.

---

## Built so far

| File | What it is | Status |
|---|---|---|
| `00-role-brief.md` | Company, product surface, loop, scoring rubric, questions to ask them | ✅ |
| `01-technical-primer.md` | APIs / DBs / JSON / ETL / agent stack / CX metrics, each with a "say this" line | ✅ |
| `02-playbook.md` | The six moves: Clarify → Map → Scope → Build → Verify → Present | ✅ |
| `03-llm-driving-guide.md` | Prompting, narrating, verifying while being watched | ✅ |
| `scenarios/A-knowledge-base-mess/` | **SHADOW** — telco KB with contradictory prices (ETL/JSON) | ✅ |
| `scenarios/B-order-status-api/` | **SHADOW** — slow, rate-limited, messy order API (integration) | ✅ |

## Self-drill scenarios — brief and solution are SEPARATE files

Read `BRIEF.md`, attempt it, **then** read `SOLUTION.md`. Don't open the generator either — it
names the planted faults in its docstring.

| File | What it is | Status |
|---|---|---|
| `scenarios/C-containment-drop/` | **DRILL** — containment 74%→50% in production. SQLite. Hardest of the five | ✅ |
| `scenarios/D-two-systems-disagree/` | **DRILL** — appointments in two systems that don't reconcile. CSV + JSON | ✅ |
| `scenarios/E-pii-in-transcripts/` | **DRILL** — compliance found PII in the logs. JSONL + a signed policy | ✅ |
| `day-of-kit.md` | One-pager + 5-minute local setup for your own laptop | ⬜ |

### What each drill is really testing

| | Technical surface | The judgment call |
|---|---|---|
| **C** | SQL segmentation, rates over counts, time bucketing | Ranking three causes by owner and fix cost — and admitting your attribution over-counts |
| **D** | Joining two sources, timezone/DST, export artefacts | Whether to concede the pause. Separating our bugs from theirs |
| **E** | JSONL scanning, pattern detectors and their limits | The 72-hour clock. What you can stop vs what you can't undo |

---

## Reading order

1. `00-role-brief.md` — 10 min. Section 5 (decoding the invite) and section 6 (the rubric) matter most.
2. `02-playbook.md` — 10 min. Learn the six moves cold; everything else hangs off them.
3. `scenarios/A-knowledge-base-mess/README.md` — 20 min. Read for the flow.
4. `scenarios/B-order-status-api/README.md` — 20 min. Read for the flow.
5. `01-technical-primer.md` — 30 min. Now the vocabulary has somewhere to attach.
6. `03-llm-driving-guide.md` — 15 min. Read the day before.
7. Re-read A and B, this time **only** the `> Why this works` blocks.

Total ≈ 2 hours. Everything runs — go execute the scripts while reading; the transcripts quote their
real output, so you can verify any number in them.

---

## The through-line

The two scenarios teach the same lesson from opposite ends:

- **A: ask before you build.** Two questions ("is there more than one source?", "what changed
  recently?") turned "the AI is hallucinating" into a testable hypothesis that was right.
- **B: measure before you design.** Four thirty-second tests found everything that mattered — token
  TTL, latency tail, status spellings, rate limit. None of it was in the documentation.

Both end the same way: **name what you can't decide.** Which price is correct, what to tell a customer
about a split shipment — those are the customer's calls, and saying so is judgment, not evasion.

---

## Ten lines worth memorising

From both scenarios, ranked by how often they'll be usable:

1. *"For phase one, can we scope this to read-only? That unblocks the launch while writes go through security review in parallel."*
2. *"Is that push or pull, and how stale can the data be before it causes a wrong answer?"*
3. *"The average is not the problem, the tail is."*
4. *"The model is faithfully reporting a document that's wrong."*
5. *"Better retrieval over contradictory data just makes you consistently wrong."*
6. *"With traditional software bad data throws an error; with an agent it becomes a confident wrong answer."*
7. *"We've inherited their uptime as our quality metric."*
8. *"I can detect the contradiction; I can't decide which one is right — that's the customer's call."*
9. *"Containment up while repeat contacts are up means we deferred the problem, not solved it."*
10. *"I don't know — my instinct is X. Is that the right direction?"*

---

## Drill log

Fill in as we run the live rounds.

| Date | Scenario | Went well | Weak spot | Fix |
|---|---|---|---|---|
| | | | | |

### Recurring weak spots
_(to be filled in — patterns across drills matter more than any single round)_
