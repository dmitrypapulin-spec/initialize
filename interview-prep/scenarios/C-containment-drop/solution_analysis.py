#!/usr/bin/env python3
"""
SPOILER — reference analysis for Scenario C. Attempt the scenario first.

Follows the order a competent analyst actually works in:
  1. schema first, never guess it
  2. confirm the drop and find WHEN it started
  3. segment by every dimension available, cheaply
  4. quantify each cause's contribution to the drop
  5. check the residual — is the drop fully explained?

Standard library only.  Run:  python3 solution_analysis.py
"""

import sqlite3

DB = "agent_analytics.db"
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
q = lambda sql, *a: con.execute(sql, a).fetchall()

def head(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)

# ---------------------------------------------------------------- 1. schema
head("1. SCHEMA — look before you query")
for t in q("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    cols = q(f"PRAGMA table_info({t['name']})")
    n = q(f"SELECT COUNT(*) c FROM {t['name']}")[0]["c"]
    print(f"\n{t['name']}  ({n} rows)")
    print("   " + ", ".join(f"{c['name']}:{c['type']}" for c in cols))

# ------------------------------------------------------- 2. when did it start
head("2. WHEN — weekly containment")
print(f"{'week':<14}{'convs':>7}{'contained%':>12}")
for r in q("""
    SELECT DATE(started_at,'weekday 1','-7 days') wk,
           COUNT(*) n, ROUND(100.0*SUM(contained)/COUNT(*),1) pct
    FROM conversations GROUP BY wk ORDER BY wk"""):
    bar = "#" * int(r["pct"] / 2)
    print(f"{r['wk']:<14}{r['n']:>7}{r['pct']:>12}  {bar}")

# ---------------------------------------------------- 3. segment, don't guess
head("3. SEGMENT — where is the drop concentrated?")

BASELINE = "started_at < '2026-06-01'"
RECENT   = "started_at >= '2026-06-08'"

print("\n-- by market --")
print(f"{'market':<10}{'before%':>10}{'after%':>10}{'delta':>9}")
for r in q(f"""
    SELECT market,
      ROUND(100.0*SUM(CASE WHEN {BASELINE} THEN contained END)
                 /SUM(CASE WHEN {BASELINE} THEN 1 END),1) before,
      ROUND(100.0*SUM(CASE WHEN {RECENT} THEN contained END)
                 /SUM(CASE WHEN {RECENT} THEN 1 END),1) after
    FROM conversations GROUP BY market ORDER BY market"""):
    print(f"{r['market']:<10}{r['before']:>10}{r['after']:>10}"
          f"{r['after']-r['before']:>9.1f}")

print("\n-- by channel --")
print(f"{'channel':<10}{'before%':>10}{'after%':>10}{'delta':>9}")
for r in q(f"""
    SELECT channel,
      ROUND(100.0*SUM(CASE WHEN {BASELINE} THEN contained END)
                 /SUM(CASE WHEN {BASELINE} THEN 1 END),1) before,
      ROUND(100.0*SUM(CASE WHEN {RECENT} THEN contained END)
                 /SUM(CASE WHEN {RECENT} THEN 1 END),1) after
    FROM conversations GROUP BY channel ORDER BY channel"""):
    print(f"{r['channel']:<10}{r['before']:>10}{r['after']:>10}"
          f"{r['after']-r['before']:>9.1f}")

print("\n-- by intent --   (this is where it lives)")
print(f"{'intent':<22}{'before%':>10}{'after%':>10}{'delta':>9}{'vol_after':>11}")
for r in q(f"""
    SELECT intent,
      ROUND(100.0*SUM(CASE WHEN {BASELINE} THEN contained END)
                 /NULLIF(SUM(CASE WHEN {BASELINE} THEN 1 END),0),1) before,
      ROUND(100.0*SUM(CASE WHEN {RECENT} THEN contained END)
                 /NULLIF(SUM(CASE WHEN {RECENT} THEN 1 END),0),1) after,
      SUM(CASE WHEN {RECENT} THEN 1 ELSE 0 END) vol
    FROM conversations GROUP BY intent ORDER BY vol DESC"""):
    b = r["before"] if r["before"] is not None else float("nan")
    d = (r["after"] - b) if r["before"] is not None else float("nan")
    bs = f"{b:.1f}" if r["before"] is not None else "NEW"
    ds = f"{d:.1f}" if r["before"] is not None else "-"
    print(f"{r['intent']:<22}{bs:>10}{r['after']:>10}{ds:>9}{r['vol']:>11}")

# ----------------------------------------------- 4. why are they escalating?
head("4. WHY — escalation reasons over time")
print(f"{'week':<14}" + "".join(f"{c:>19}" for c in
      ["no_answer_found", "tool_failure", "guardrail"]))
for r in q("""
    SELECT DATE(started_at,'weekday 1','-7 days') wk,
      SUM(escalation_reason='no_answer_found') naf,
      SUM(escalation_reason='tool_failure')    tf,
      SUM(escalation_reason='guardrail')       gr
    FROM conversations GROUP BY wk ORDER BY wk"""):
    print(f"{r['wk']:<14}{r['naf']:>19}{r['tf']:>19}{r['gr']:>19}")

# ------------------------------------------------------ 5. corroborate each
head("5. CORROBORATE — does the supporting data agree?")

print("\n-- tool_calls: HTTP status by week --")
print(f"{'week':<14}{'tool':<22}{'calls':>8}{'5xx':>7}{'5xx%':>8}")
for r in q("""
    SELECT DATE(c.started_at,'weekday 1','-7 days') wk, t.tool_name,
           COUNT(*) n, SUM(t.http_status>=500) e
    FROM tool_calls t JOIN conversations c USING(conversation_id)
    GROUP BY wk, t.tool_name HAVING SUM(t.http_status>=500) > 0
    ORDER BY wk, t.tool_name"""):
    print(f"{r['wk']:<14}{r['tool_name']:<22}{r['n']:>8}{r['e']:>7}"
          f"{100.0*r['e']/r['n']:>8.1f}")

print("\n-- guardrail_events by rule and week --")
print(f"{'week':<14}{'rule':<24}{'events':>8}")
for r in q("""
    SELECT DATE(c.started_at,'weekday 1','-7 days') wk, g.rule_name, COUNT(*) n
    FROM guardrail_events g JOIN conversations c USING(conversation_id)
    WHERE g.rule_name='payment_commitment'
    GROUP BY wk, g.rule_name ORDER BY wk"""):
    print(f"{r['wk']:<14}{r['rule_name']:<24}{r['n']:>8}")

print("\n-- new intent: first and last appearance --")
for r in q("""
    SELECT intent, MIN(DATE(started_at)) first_seen, MAX(DATE(started_at)) last_seen,
           COUNT(*) n, ROUND(100.0*SUM(contained)/COUNT(*),1) pct
    FROM conversations GROUP BY intent ORDER BY first_seen DESC LIMIT 3"""):
    print(f"  {r['intent']:<20} {r['first_seen']} .. {r['last_seen']}  "
          f"n={r['n']:<6} contained={r['pct']}%")

# --------------------------------------------- 6. attribute the drop, in points
head("6. ATTRIBUTE — how many points of containment does each cause explain?")

base = q(f"SELECT 100.0*SUM(contained)/COUNT(*) p FROM conversations WHERE {BASELINE}")[0]["p"]
now  = q(f"SELECT 100.0*SUM(contained)/COUNT(*) p FROM conversations WHERE {RECENT}")[0]["p"]
n_now = q(f"SELECT COUNT(*) n FROM conversations WHERE {RECENT}")[0]["n"]
print(f"\nbaseline (before 1 Jun): {base:.1f}%")
print(f"current  (from 8 Jun)  : {now:.1f}%")
print(f"gap                    : {now-base:.1f} points   (over {n_now} conversations)\n")

# Counterfactual: recompute current containment with each fault neutralised.
def counterfactual(where_fix, label):
    rows = q(f"""
        SELECT COUNT(*) n,
               SUM(CASE WHEN {where_fix} THEN 1 ELSE contained END) c
        FROM conversations WHERE {RECENT}""")[0]
    fixed = 100.0 * rows["c"] / rows["n"]
    print(f"  {label:<46}{fixed:>7.1f}%   (+{fixed-now:.1f} pts)")

print("if we could fix ONE thing, current containment becomes:")
counterfactual("escalation_reason='tool_failure'", "order API stops 500ing")
counterfactual("escalation_reason='guardrail'", "guardrail stops over-firing")
counterfactual("intent='fiber_bundle' AND contained=0",
               "fiber_bundle answered as well as the rest")

resid = q(f"""
    SELECT COUNT(*) n,
      SUM(CASE WHEN escalation_reason IN ('tool_failure','guardrail')
                  OR (intent='fiber_bundle' AND contained=0)
               THEN 1 ELSE contained END) c
    FROM conversations WHERE {RECENT}""")[0]
allfixed = 100.0 * resid["c"] / resid["n"]
print(f"\n  {'ALL THREE fixed':<46}{allfixed:>7.1f}%   (+{allfixed-now:.1f} pts)")
print(f"  baseline was {base:.1f}%  ->  residual unexplained: {base-allfixed:+.1f} pts")

# ----------------------------------------------------- 7. the honesty check
head("7. THE HONESTY CHECK — is containment even the right question?")
print(f"\n{'period':<12}{'contained%':>12}{'csat(contained)':>18}{'csat(escalated)':>18}")
for label, where in [("before", BASELINE), ("after", RECENT)]:
    r = q(f"""
        SELECT ROUND(100.0*SUM(contained)/COUNT(*),1) pct,
               ROUND(AVG(CASE WHEN contained=1 THEN csat END),2) cs_c,
               ROUND(AVG(CASE WHEN contained=0 THEN csat END),2) cs_e
        FROM conversations WHERE {where}""")[0]
    print(f"{label:<12}{r['pct']:>12}{r['cs_c']:>18}{r['cs_e']:>18}")

print("\nfiber_bundle share of volume, by week:")
for r in q("""
    SELECT DATE(started_at,'weekday 1','-7 days') wk,
           ROUND(100.0*SUM(intent='fiber_bundle')/COUNT(*),1) pct
    FROM conversations GROUP BY wk ORDER BY wk"""):
    print(f"  {r['wk']}   {r['pct']:>5}%")

con.close()
