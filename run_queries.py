"""Loads the clean CSV into SQLite, executes sql/analysis_queries.sql, prints each result."""
import sqlite3, pandas as pd, re, os
df = pd.read_csv("data/processed/superstore_clean.csv")
df.columns = [c.replace(" ", "").replace("-", "").replace("%","Pct") for c in df.columns]
con = sqlite3.connect(":memory:")
df.to_sql("sales", con, index=False)
sql = open("sql/analysis_queries.sql").read()
sql = re.sub(r"--[^\n]*", "", sql)          # strip comments
stmts = [s.strip() for s in sql.split(";") if s.strip()]
print(f"{len(stmts)} statements\n")
for i, s in enumerate(stmts, 1):
    try:
        out = pd.read_sql_query(s, con)
        print(f"Q{i}: OK  rows={len(out)}")
        if i in (1, 4, 5):
            print(out.to_string(max_rows=8, index=False), "\n")
    except Exception as e:
        print(f"Q{i}: FAIL -> {e}\n")
print("columns:", list(df.columns))
