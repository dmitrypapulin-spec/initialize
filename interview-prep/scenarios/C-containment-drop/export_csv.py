#!/usr/bin/env python3
"""
Exports the three analytics tables to CSV.

Why this exists: `agent_analytics.db` is the realistic artifact, but not every
LLM tool can open a SQLite file. Claude.ai in particular is happier with CSV.
Worth knowing before an interview rather than during one.

Run generate_data.py first, then:  python3 export_csv.py
"""

import csv
import sqlite3

DB = "agent_analytics.db"
TABLES = ("conversations", "tool_calls", "guardrail_events")

con = sqlite3.connect(DB)
for table in TABLES:
    cur = con.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    out = f"{table}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(cur)
    print(f"wrote {out}")
con.close()
