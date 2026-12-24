"""Add word/lang_code/pos/etymology_number columns to entries, populated from json JSONB.

No table rewrite: ADD COLUMN is metadata-only, then batched UPDATEs fill values.
Ends with a composite index and VACUUM ANALYZE to clean up row-version bloat.
"""
import psycopg

DB_NAME = "etygraph"
BATCH = 500_000

COLS = ("word", "lang_code", "pos", "etymology_number")

conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
cur = conn.cursor()

# 1. Add columns (metadata-only, instant)
for col in COLS:
    cur.execute(f"ALTER TABLE entries ADD COLUMN IF NOT EXISTS {col} TEXT")
conn.commit()
print("Columns added.", flush=True)

# 2. Populate from json in batches (line_no is the PK, so ranges are cheap)
cur.execute("SELECT MAX(line_no) FROM entries")
max_line = cur.fetchone()[0]
print(f"Populating up to line_no {max_line:,} in batches of {BATCH:,}...", flush=True)

assignments = ", ".join(f"{c} = json->>'{c}'" for c in COLS)
for start in range(1, max_line + 1, BATCH):
    end = start + BATCH - 1
    cur.execute(
        f"UPDATE entries SET {assignments} WHERE line_no BETWEEN %s AND %s",
        (start, end),
    )
    conn.commit()
    print(f"  {min(end, max_line):,} rows...", flush=True)

# 3. Composite index on the natural key; fall back to non-unique if duplicates exist
try:
    cur.execute("""
        CREATE UNIQUE INDEX entries_natural_key
        ON entries (word, lang_code, pos, etymology_number)
    """)
    conn.commit()
    print("Unique index entries_natural_key created.", flush=True)
except psycopg.errors.UniqueViolation as e:
    conn.rollback()
    print(f"Duplicates found ({e.diag.message_detail}); creating non-unique index.", flush=True)
    cur.execute("""
        CREATE INDEX entries_natural_key
        ON entries (word, lang_code, pos, etymology_number)
    """)
    conn.commit()

cur.close()
conn.close()

# 4. Reclaim row-version bloat (needs autocommit)
with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as vconn:
    vconn.execute("VACUUM ANALYZE entries")
print("VACUUM ANALYZE done.", flush=True)

# 5. Report
with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as c:
    n = c.execute("SELECT COUNT(*) FROM entries WHERE word IS NOT NULL").fetchone()[0]
    total = c.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    print(f"Done. {n:,}/{total:,} rows have word populated.", flush=True)
