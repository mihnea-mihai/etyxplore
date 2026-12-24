import json
import sqlite3

INPUT_PATH = "input/trimmed-wiktextract.jsonl"
DB_PATH = "etygraph.db"


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS entries")
    cur.execute("""
        CREATE TABLE entries (
            line_no INTEGER PRIMARY KEY,
            json TEXT NOT NULL
        )
    """)

    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        batch = []
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            batch.append((line_no, line))
            if len(batch) >= 10000:
                cur.executemany("INSERT INTO entries (line_no, json) VALUES (?, ?)", batch)
                conn.commit()
                batch = []
                if line_no % 500000 == 0:
                    print(f"  {line_no:,} rows...", flush=True)
        if batch:
            cur.executemany("INSERT INTO entries (line_no, json) VALUES (?, ?)", batch)
            conn.commit()

    cur.execute("CREATE INDEX idx_entries_line_no ON entries(line_no)")
    conn.commit()
    conn.close()
    print("Done.", flush=True)


if __name__ == "__main__":
    main()
