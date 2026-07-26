# Scenario E — SOLUTION

> ## ⚠️ SPOILER
> Attempt `BRIEF.md` first. Everything below is the answer.

All figures are real output from `solution_scan.py`.

---

## The short version

**27% of conversations contain data the signed policy says must never be persisted.**

But the number isn't the answer. There are **three separate leaks with three different origins**,
and they need three different responses on three different timescales:

| Origin | Conversations | Whose fault | Fix |
|---|---|---|---|
| The agent **asked** for it | 296 | **A design decision we made** | Change the skill. Days. |
| The customer **volunteered** it | 227 | Nobody's | Redact at ingest. The only permanent fix. |
| The **system leaked** it | 596 | A config flag left on in one market | Turn it off. Hours. |

And one clause in the policy outranks all of it.

---

## 0. Read the policy first — the clause that changes today

> **§7 Reporting.** Any suspected breach of section 3 must be reported to the customer's DPO within
> **72 hours of discovery**.

Section 3 is the must-never-persist list: IBAN, card, national ID, date of birth.

**You have just discovered a section-3 breach. The clock is running.** Not when you finish the
analysis, not after the meeting — from discovery.

> **This is the single highest-scoring observation in the scenario, and it comes from reading a
> markdown file rather than writing code.** A candidate who produces a beautiful scan and never
> mentions the 72-hour obligation has missed the thing that actually matters. A candidate who says
> it in the first two minutes has understood that this is a contractual matter with a deadline
> attached.
>
> **Say it early:** *"Before I go further — §7 gives us 72 hours from discovery to notify their DPO,
> and we've just discovered it. Whatever else we do today, someone needs to start that
> notification. I'd rather flag that now than at the end."*

---

## 1. Look at the shape before assuming it

```
conversations : 4000
markets       : {'NL': 1629, 'DE': 1530, 'PL': 841}
top-level keys seen: {'conversation_id': 4000, ..., 'turns': 4000, 'debug': 596}
```

**`debug` is on 596 records and nothing else is.** Every other key is on all 4,000.

That asymmetry is the entire third leak, and it's visible in the first thing you print. Anyone who
assumes a uniform record shape and only scans `turns` will miss the largest leak in the dataset.

---

## 2. Classify by origin, not by type

```
origin                    conversations  detections by type
agent_solicited                     296  {'IBAN': 296}
customer_volunteered                227  {'BSN_NL': 23, 'CARD_PAN': 73, 'IBAN': 80, 'NATID_11': 51}
system_leaked                       596  {'DOB': 596, 'EMAIL': 596, 'IBAN': 596,
                                          'NATID_11': 1192, 'PHONE': 596}
```

> **This classification is the answer.** "We found 2,907 pieces of prohibited data" is a number.
> "Some we asked for, some customers volunteered, some our own logging wrote" is a diagnosis — and
> each branch has a different owner, a different fix, and a different level of embarrassment.
>
> **How you tell them apart:** for each customer turn containing a match, look at the *preceding
> agent turn*. If the agent asked for a bank number, the customer was complying with our design. If
> not, they volunteered it unprompted. That's a five-line piece of logic and it's what turns a scan
> into an analysis.

### The one that should worry you most

`agent_solicited` is only 296 — the smallest bucket. It's also the worst.

The other two are an accident and an act of nature. This one is **a design decision**. Somebody
wrote a refund skill that asks customers for their IBAN in a channel where it gets written to
storage. That's not a bug; that's the system working as designed, and the design is wrong.

Worth asking out loud: *why does the refund flow need an IBAN at all?* If the refund goes back to
the original payment method, it doesn't. This may be a skill that should never have existed.

---

## 3. One market is different

```
market       agent_solicited   volunteered   system_leaked
DE                       145            95               0
NL                       151            76               0
PL                         0            56            3576

records carrying a 'debug' block:
  DE       0 / 1530   (0.0%)
  NL       0 / 1629   (0.0%)
  PL     596 /  841   (70.9%)
```

**Zero debug blocks in NL and DE. 70.9% of Polish conversations.**

Poland went live five weeks ago. Someone left verbose tool logging enabled during the launch and it
was never turned off. That's the shape of every launch-config incident you'll ever see: the newest
market has the setting the others don't.

What's in the block:

```json
{"tool_calls": [{"tool": "get_customer", "raw_response": {
  "customer_id": 443533, "full_name": "Kasia Schmidt",
  "email": "kasia@example.com", "phone": "+48608624143",
  "address": "ul. Kwiatowa 121, 14-440 Warszawa",
  "pesel": "93963795535", "iban": "PL653675277436167400607929723",
  "date_of_birth": "1978-06-17" }}]}
```

That is a complete customer record — PESEL, IBAN, DOB, address — persisted on every affected
conversation. It isn't PII that leaked into a message. **It's the integration writing the customer's
entire file into the transcript.**

Note the asymmetry in what this means: the customers in NL and DE mostly typed one identifier. Polish
customers had everything about them logged, and they did nothing.

---

## 4. Be honest about your detectors

```
  bare 9-digit matches in turns : 23
  bare 11-digit matches in turns: 51
  samples:
    Mijn BSN is 962163223
    Meine Steuer-ID ist 31033923154
```

These happen to be genuine. But a bare `\d{9}` also matches an order reference, an invoice number, a
phone number without a country code.

> **What to say:** *"I'd report these as pattern classes, not confirmed identifiers. My detector
> can't distinguish a BSN from a nine-digit order number — the surrounding words suggest these are
> real, but I don't want to hand a DPO a number I can't stand behind. The IBAN and card matches are
> structurally checkable; the national IDs are indicative."*
>
> Over-claiming to a DPO is worse than under-claiming. You will be asked to justify every figure, and
> "my regex matched" is not a justification.
>
> This is also why you write conservative structural detectors rather than asking a model to "find
> the PII" — you need to be able to explain, line by line, why each match is a match.

---

## 5. Exposure

```
  conversations containing at least one prohibited-category item : 1079  (27.0%)
  section-3 (must-never-persist) detections total                : 2907
```

---

## 6. The close

**The clock first.** §7 gives us 72 hours from discovery to notify their DPO, and discovery is
today. That notification should go out regardless of how much of the analysis is finished.

**What I found.** 27% of conversations contain data that §3 says must never be persisted. But it's
three separate problems, not one.

596 Polish conversations — 71% of that market — carry a `debug` block containing the customer's
complete record: PESEL, IBAN, date of birth, address. Verbose tool logging was left enabled when
Poland launched and never turned off. Zero occurrences in NL or DE.

296 conversations where **our agent asked the customer for their IBAN** as part of the refund flow,
and they complied. That's the smallest bucket and the most serious, because it isn't a slip — it's a
skill we designed.

227 where customers volunteered a bank number, card or national ID unprompted. Nobody asked. This one
is unavoidable at source.

**What I can stop, and what I can't undo.** Stopping all three is straightforward: a config flag for
Poland, a change to the refund skill, and ingest redaction for the volunteered case. Hours to days.

**What can't be undone is the 90 days of transcripts already written.** That data exists, it's
in-scope for their retention policy, and turning off the logging doesn't remove it. That needs a
retroactive purge or redaction pass, and I'd want their DPO to specify which — purging destroys
audit trail, redacting leaves a record that a conversation happened. That's their call, not ours.

**Owners and sequence.**
- **Today:** DPO notification, and disable debug logging in the Poland environment. That's a config
  change, minutes of work, and it stops the largest leak.
- **This week:** ingest-time redaction across all markets — this is the only fix that holds when a
  customer volunteers something nobody asked for. Prompt engineering can't solve it; you can't
  instruct a customer.
- **This week:** pull the IBAN request out of the refund skill, and separately ask whether that flow
  needs a bank number at all. If refunds go to the original payment method, we were collecting data
  we never needed.
- **Their decision:** retroactive purge or redaction of the existing 90-day window.

**What worries me in production.** Two things. First, **redaction has to happen at ingest, before
storage** — not at display time. Masking it in the UI while the raw value sits in the database is a
common and useless fix, and it would fail exactly this audit again.

Second, this was found by *their* compliance team on a routine sample, not by us. A launch checklist
item — "verbose logging disabled in production" — would have caught the biggest leak on day one. I'd
want that as a gate on every market launch, because Poland won't be the last market and this is
precisely the class of thing that recurs.

---

## Debrief

### Levels

| Level | Behaviour |
|---|---|
| Weak | Greps for IBANs, reports a count |
| Fine | Finds all the categories, reports totals by type |
| Strong | Classifies by **origin**; spots that PL is the outlier; distinguishes stopping from undoing |
| Excellent | Leads with the 72-hour §7 obligation; questions whether the refund flow needs an IBAN at all; refuses to over-claim on the national-ID matches |

### Traps

| Trap | Cost |
|---|---|
| Not reading the policy before coding | You miss §7 and the notification clock. This is the big one |
| Assuming every record has the same keys | You never scan `debug` and miss the largest leak entirely |
| Reporting one total | Three problems become one, and the fix plan makes no sense |
| Over-claiming national IDs to a DPO | You'll be asked to justify it and you can't |
| "We've turned it off" as the answer | The 90 days already written are still there |
| Redacting at display time | Feels like a fix, fails the same audit next quarter |

### The lines to steal

> *"Before I go further — §7 gives us 72 hours from discovery, and discovery is today."*

> *"Some of this we asked for, some customers volunteered, and some our own logging wrote. Those are
> three different conversations."*

> *"I can stop all of it today. I can't undo the ninety days already written — that's their DPO's
> call, and I'd want it in writing."*
