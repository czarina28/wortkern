"""Frequency enrichment for Wortkern; Python 3.11+, standard library only."""
import argparse
import csv
import hashlib
import io
import json
import sqlite3
import urllib.request
from pathlib import Path
import wortkern as wk

REVISION = "e20471c15a758be3362b16d07870b34df4f7ccc3"
BLOB = "2eb87b1e898725a9a70cb460fb488ce97df84284"
URL = f"https://raw.githubusercontent.com/orgtre/google-books-ngram-frequency/{REVISION}/ngrams/1grams_german.csv"
SOURCE = "google-books-de-2010-2019"

def verify(raw):
    actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if actual != BLOB:
        raise ValueError("Pinned Git blob mismatch")

def parse(raw):
    counts = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        k = wk.key(row["ngram"])
        n = int(row["freq"])
        if n <= 0:
            raise ValueError("Nonpositive frequency")
        if wk.GAME.fullmatch(k):
            counts[k] = counts.get(k, 0) + n
    return [(k, n, i) for i, (k, n) in enumerate(
        sorted(counts.items(), key=lambda p: (-p[1], p[0])), 1)]

def enrich(db, raw):
    rows = parse(raw)
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS frequency_sources (id TEXT PRIMARY KEY, url TEXT, revision TEXT, sha256 TEXT, license TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS frequencies (search_key TEXT PRIMARY KEY, count INTEGER NOT NULL, rank INTEGER NOT NULL)")
        db.execute("DELETE FROM frequencies")
        db.execute("INSERT OR REPLACE INTO frequency_sources VALUES (?,?,?,?,?)",
                   (SOURCE, URL, REVISION, hashlib.sha256(raw).hexdigest(), "CC-BY-3.0"))
        db.executemany("INSERT INTO frequencies VALUES (?,?,?)", rows)
        db.execute("CREATE INDEX IF NOT EXISTS frequency_rank ON frequencies(rank)")
        db.execute("""CREATE VIEW IF NOT EXISTS ranked_candidates AS
            SELECT g.*, f.count, f.rank,
            CASE WHEN f.rank IS NULL THEN 'unranked'
                 WHEN f.rank <= 2000 THEN 'common'
                 WHEN f.rank <= 6000 THEN 'intermediate'
                 ELSE 'uncommon' END AS tier
            FROM game_candidates g LEFT JOIN frequencies f USING(search_key)""")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, default=wk.ROOT / "build/wortkern.sqlite")
    p.add_argument("--data", type=Path, default=wk.ROOT / "data/google-books-de.csv")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("import")
    sub.add_parser("stats")
    q = sub.add_parser("words")
    q.add_argument("--length", type=int, required=True)
    q.add_argument("--tier", choices=["common","intermediate","uncommon","unranked"])
    q.add_argument("--limit", type=int, default=50)
    a = p.parse_args()
    if a.command == "import":
        if a.data.exists():
            raw = a.data.read_bytes()
        else:
            with urllib.request.urlopen(URL, timeout=60) as response:
                raw = response.read()
        verify(raw)
        a.data.parent.mkdir(parents=True, exist_ok=True)
        a.data.write_bytes(raw)
        db = sqlite3.connect(a.db.resolve().as_uri()+"?mode=rw", uri=True)
        try:
            db.execute("SELECT 1 FROM game_candidates LIMIT 1")
            enrich(db, raw)
        finally:
            db.close()
    else:
        db = wk.query_db(a.db)
        try:
            if a.command == "stats":
                rows = db.execute("SELECT length,tier,COUNT(*) AS candidates FROM ranked_candidates GROUP BY length,tier ORDER BY length,tier")
            else:
                if a.limit < 1:
                    p.error("limit must be positive")
                rows = db.execute("SELECT search_key,rank,count,tier FROM ranked_candidates WHERE length=? AND (? IS NULL OR tier=?) ORDER BY rank IS NULL,rank,search_key LIMIT ?", (a.length,a.tier,a.tier,a.limit))
            result = [dict(r) for r in rows]
            if a.command == "words":
                for item in result:
                    item["spellings"] = [r[0] for r in db.execute(
                        "SELECT spelling FROM word_forms WHERE search_key=? AND game_alphabet=1 ORDER BY spelling",
                        (item["search_key"],))]
            print(json.dumps(result, ensure_ascii=False, indent=2))
        finally:
            db.close()

if __name__ == "__main__":
    main()
