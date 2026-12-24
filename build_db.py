import psycopg

INPUT_PATH = "input/trimmed-wiktextract.jsonl"
DB_NAME = "etygraph"

# Connect to default db to create the target database
with psycopg.connect(dbname="postgres", user="postgres", autocommit=True) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
        if cur.fetchone():
            cur.execute(f"DROP DATABASE {DB_NAME}")
        cur.execute(f"CREATE DATABASE {DB_NAME}")
    print(f"Database '{DB_NAME}' created.", flush=True)

with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False) as conn:
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE entries (
                line_no INTEGER PRIMARY KEY,
                json JSONB NOT NULL
            )
        """)
        conn.commit()
    print("Table 'entries' created.", flush=True)

    with conn.cursor() as cur:
        with cur.copy("COPY entries (line_no, json) FROM STDIN") as copy:
            with open(INPUT_PATH, "r", encoding="utf-8") as f:
                for line_no, line in enumerate(f, start=1):
                    line = line.strip()
                    if not line:
                        continue
                    copy.write_row((line_no, line))
                    if line_no % 500000 == 0:
                        print(f"  {line_no:,} rows...", flush=True)
        conn.commit()
    print("Data loaded.", flush=True)

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM entries")
        count = cur.fetchone()[0]
    print(f"Done. {count:,} rows in entries.", flush=True)
