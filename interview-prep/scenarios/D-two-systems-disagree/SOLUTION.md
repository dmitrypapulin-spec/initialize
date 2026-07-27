# Scenario D — SOLUTION

> ## ⚠️ SPOILER
> Attempt `BRIEF.md` first. Everything below is the answer.

All figures are real output from `solution_reconcile.py`.

---

## The short version

3,084 agent bookings, 3,043 field-service rows — a difference of only **41**, which looks
reassuring and is completely misleading. Underneath that near-match are **five separate
discrepancies**, and only **two of them are ours**.

**153 customers are at real risk (5.0%).** The pause isn't warranted, but you have to concede two
genuine bugs to earn that conclusion.

---

## 1. Profile each side before joining

```
field-service export : 3043 rows  [appointment_ref, cust_no, date, time_slot,
                                   start_local, type, region, status]
agent bookings       : 3084 rows  [booking_ref, customer_id, customer_name,
                                   scheduled_utc, job_type, city, booked_via,
                                   confirmed_to_customer]
difference           : +41

field 'status' values: {'scheduled': 2940, 'rescheduled': 60, 'cancelled': 43}
agent 'confirmed_to_customer': {True: 3084}
```

> **The finding is in that last pair of lines and most people scroll past it.** Their system has a
> `status` field with three values. Ours has `confirmed_to_customer: True` on **every single
> record**. We have no representation of "cancelled" or "rescheduled" at all.
>
> That's not a data bug — it's a **model** bug. Our schema can't express a state their system uses
> routinely. Say that out loud; it's the most structural observation available in this scenario.

Also: the join key is `appointment_ref` on one side and `booking_ref` on the other, and
`cust_no` is a string where `customer_id` is an integer. Trivial, but it's the kind of thing that
silently produces a zero-row join.

---

## 2. Check each side against itself first

```
agent: duplicate refs = 0
field: duplicate refs = 0

Same customer + same UTC slot + same job type, >1 booking: 85
  cust 41522  2026-10-12T08:30:00Z  survey   refs=['APT-200245', 'APT-R200245']
  cust 42020  2026-11-06T12:30:00Z  upgrade  refs=['APT-R200041', 'APT-200041']

  refs with an 'R' prefix (the retry clones): 84
```

No duplicate *references* — so a naive uniqueness check says the data is clean. But 85 cases have
the **same customer, same slot, same job type** under two different refs.

That's the household that got two engineers. And the `APT-R` prefix is the giveaway: these are
**retries that were never de-duplicated**.

> **This is the idempotency failure from the primer, in the wild.** The booking call timed out, the
> system retried, the appointment was created twice. From our side the first call looked like it
> failed — the response was lost, not the write.
>
> **This one is ours.** Concede it immediately and precisely.
>
> **The method point:** dedupe each dataset against itself *before* joining. If you join first, these
> 84 show up as "extra bookings the field system is missing" and you'll misdiagnose them as their
> problem.

---

## 3. The timezone — where most attempts go wrong

```
agent : scheduled_utc  '2026-10-18T08:30:00Z'   (UTC, ISO 8601)
field : date + start_local  '18/10/2026' + '08:30'  (LOCAL, DD/MM/YYYY, no tz)
```

A naive string comparison mismatches 100% of records. If your first pass says "nothing matches,"
that's your method failing, not their data.

Now the part that matters:

```
observed (local - utc) offset, in hours:
  +1h    1544 appointments   e.g. utc=2026-10-30T12:00:00Z  local=30/10/2026 13:00
  +2h    1303 appointments   e.g. utc=2026-10-12T08:30:00Z  local=12/10/2026 10:30
```

**Two offsets, not one.** Europe/Amsterdam is UTC+2 (CEST) until 25 October 2026, then UTC+1 (CET).
The dataset straddles the DST changeover.

> **Why this is the best technical beat in the scenario.** The obvious fix — "their times are local,
> ours are UTC, add two hours" — works perfectly on the first 1,303 records and puts **1,544
> appointments exactly one hour wrong**. It would look like it worked.
>
> And an hour wrong on an engineer visit is a missed appointment.
>
> **What to say:** *"I'm not going to hard-code an offset. The data spans the DST change, so a fixed
> +2 silently breaks everything after 25 October — and it'd break in a way that looks correct in
> testing. This needs a real timezone conversion, not arithmetic."*

After proper conversion: **2,847 times agree, 0 remain unexplained.** Clean.

---

## 4. Reconcile

```
in BOTH systems : 2947
only in AGENT   :  137     (we think it exists, field system doesn't)
only in FIELD   :   96     (they have it, we never booked it)
```

### The agent-only 137

```
   {'R-clone': 84, 'plain': 53}
   numeric range: 202947 .. 202999  (53 refs spanning 53 numbers)
   contiguous, with no gaps? True
```

84 are the retry clones from §2. The other **53 form an unbroken numeric block at the end of the
reference order**.

> **That contiguity is the whole diagnosis.** Records lost individually are scattered. An unbroken
> run at the end of a sort order is the signature of a **truncated export** — someone read the first
> N pages and stopped.
>
> This is the silent-pagination failure from the primer: *"it doesn't error, it just quietly returns
> partial data."* The 53 appointments probably exist in their system perfectly well; they just
> aren't in the file they sent us.
>
> **So this is neither side's booking bug — it's an export bug.** Before you report 53 missing
> appointments to their operations director, ask for a complete export. Reporting it as data loss
> when it's a truncated file would be embarrassing and would cost you the room.

### The field-only 96

```
   96  M-prefix (booked by a human advisor)
```

All 96 carry a different prefix — human advisors booking directly in the field system, never
through the agent. **Not our bug at all**, and critically, not a discrepancy in any meaningful
sense. They'd show up in any naive count as "unreconciled" and get blamed on the AI.

---

## 5. Disagreements inside the matched set

```
  times agree after tz conversion : 2847
  field says RESCHEDULED           :   60   <- we hold a stale time
  field says CANCELLED             :   40   <- we told the customer it's on
  still mismatched                 :    0
```

40 appointments were cancelled in their system while our record still says
`confirmed_to_customer: True`. That's the customer who waited in and nobody came.

**Root cause is §1** — we have no mechanism to learn about a cancellation. It isn't that we ignored
an update; there's no channel for one.

---

## 6. Triage by customer impact, not record count

```
A. Confirmed to customer, ABSENT from field system :  53   (export truncation — verify first)
B. Cancelled in field, still confirmed by us       :  40   (no cancellation feed)
C. Rescheduled in field, we hold the old time      :  60   (no update feed)
D. Duplicate bookings from retries                 :  84   (OUR BUG — idempotency)
E. Field-only, booked by human advisors            :  96   (not a discrepancy)

  customers at real risk (A+B+C): 153  of 3084 = 5.0%
```

> **Sorting by impact rather than by count is the deployment strategist's move.** E is the second
> largest bucket and is worth nothing. D is our most embarrassing bug but costs the customer money
> rather than trust. B is the smallest of A/B/C and is the one that generates complaints.

---

## 7. The close

**What I did.** Reconciled both sides on a normalised key, deduplicated each dataset against itself
before joining, and converted their local times to UTC with a real timezone rule rather than a fixed
offset.

**What I found.** Five distinct discrepancies, not one. Two are ours: 84 duplicate bookings from
retries without an idempotency key, and — more fundamentally — our schema has no way to represent a
cancelled or rescheduled appointment, so 100 customers are holding confirmations we can't withdraw.
Two are not ours: 96 appointments booked directly by human advisors, and 53 that look missing but are
almost certainly a truncated export rather than lost data. And one is a method trap: their export
spans the DST changeover, so anyone reconciling with a fixed offset would declare 1,544 appointments
wrong that are perfectly fine.

**Should you pause?** No, and here's the number. Customers at real risk are 153 of 3,084 — five
percent. Of those, the duplicates are ours and fixable this week with an idempotency key. The
cancellations and reschedules aren't a bug in the agent at all; they're a missing integration that
was never scoped. **Pausing the agent stops new bookings but fixes none of the 153 already at risk** —
those need a reconciliation run and outbound contact, which we can start today.

**Next, and who owns it.**
- Us, this week: idempotency keys on the booking call. Straightforward.
- Them, this week: send a complete export so we can confirm those 53 exist.
- Joint, next sprint: a status feed from their field system — webhook or polled — so cancellations
  and reschedules reach us. This is the real gap and it's a scoping miss from the original build,
  not a defect.
- Today: reconciliation run, contact the 100 customers holding stale confirmations.

**What worries me in production.** That the headline difference was 41 records. Anyone doing a
row-count sanity check would have concluded these systems agree. **They differ by 41 and disagree
about 333.** I'd want a scheduled reconciliation job with alerting on the *categories*, not the
totals — and specifically an alert on any agent booking that has no counterpart after 24 hours.

---

## Debrief

### Levels

| Level | Behaviour |
|---|---|
| Weak | Compares row counts, sees 41, says "close enough" or "we're over-booking by 41" |
| Fine | Joins the two, reports 137 vs 96 unmatched |
| Strong | Dedupes each side first; converts timezones properly; separates our bugs from theirs |
| Excellent | Spots the DST boundary; recognises contiguous refs as truncation; notices our schema can't express cancellation; answers the pause question with a number |

### Traps

| Trap | Cost |
|---|---|
| Hard-coding a +2 offset | 1,544 appointments silently an hour wrong; looks like it worked |
| Joining before deduplicating | The 84 retries get misattributed to their system |
| Reporting the 53 as lost data | It's a truncated file. You'd be wrong in front of their ops director |
| Counting the 96 advisor bookings as discrepancies | You inflate the problem and invite the pause |
| Being defensive about the duplicates | It *is* our bug. Concede it fast and precisely — that's what buys you the "don't pause" |

### The line to steal

> *"They differ by 41 records and disagree about 333. A row-count check would have told you these
> systems agree."*
