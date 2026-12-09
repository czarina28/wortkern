"""Import German Wiktextract JSONL into a separate evidence database."""
import argparse
import gzip
import json
import sqlite3
import tempfile
import os
from pathlib import Path
import wortkern as wk

def records(stream):
    for line_no, line in enumerate(stream, 1):
        row = json.loads(line)
        if row.get("lang_code") != "de":
            continue
        word = wk.normalize(row["word"])
        if not wk.is_word(word):
            continue
        for i, sense in enumerate(row.get("senses") or [{}]):
            tags = sorted(set(row.get("tags", []) + sense.get("tags", [])))
            bases = sense.get("form_of", [])
            genders = sorted(set(tags) & {"masculine", "feminine", "neuter"})
            yield (line_no, i, word, wk.key(word), row.get("pos"),
                   json.dumps(genders), json.dumps(bases, ensure_ascii=False),
                   json.dumps(tags), int(bool(wk.GAME.fullmatch(wk.key(word)))))

def build(source, output, edition):
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=output.parent)
    os.close(fd)
    path = Path(name)
    try:
        db = sqlite3.connect(path)
        try:
            db.executescript("""
            CREATE TABLE provenance (edition TEXT, sha256 TEXT, source_url TEXT, license TEXT);
            CREATE TABLE evidence (
                line_no INTEGER, sense_no INTEGER, spelling TEXT, search_key TEXT,
                pos TEXT, genders TEXT, form_of TEXT, tags TEXT, game_alphabet INTEGER,
                PRIMARY KEY(line_no,sense_no));
            """)
            opener = gzip.open if source.suffix == ".gz" else open
            with db, opener(source, "rt", encoding="utf-8") as stream:
                db.execute("INSERT INTO provenance VALUES (?,?,?,?)",
                    (edition, wk.digest(source), "https://kaikki.org/dewiktionary/rawdata.html",
                     "Wiktionary CC BY-SA / GFDL; see GRAMMAR.md"))
                db.executemany("INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?)", records(stream))
                if not db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]:
                    raise ValueError("No German entries found")
                db.execute("CREATE INDEX evidence_key ON evidence(search_key)")
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Integrity check failed")
        finally:
            db.close()
        os.replace(path, output)
    finally:
        path.unlink(missing_ok=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, default=wk.ROOT / "build/grammar.sqlite")
    sub = p.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import")
    imp.add_argument("source", type=Path)
    imp.add_argument("--edition", required=True, help="Record actual dump/extraction date")
    q = sub.add_parser("lookup")
    q.add_argument("word")
    sub.add_parser("stats")
    a = p.parse_args()
    if a.command == "import":
        build(a.source, a.db, a.edition)
        return
    db = wk.query_db(a.db)
    try:
        if a.command == "stats":
            result = {"entries": db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0],
                      "spellings": db.execute("SELECT COUNT(DISTINCT spelling) FROM evidence").fetchone()[0],
                      "pos": [dict(r) for r in db.execute("SELECT pos,COUNT(*) AS entries FROM evidence GROUP BY pos")],
                      "provenance": [dict(r) for r in db.execute("SELECT * FROM provenance")]}
        else:
            result = [dict(r) for r in db.execute("SELECT * FROM evidence WHERE search_key=? ORDER BY spelling,pos,line_no,sense_no", (wk.key(a.word),))]
            for r in result:
                for k in ("genders","form_of","tags"):
                    r[k] = json.loads(r[k])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        db.close()

if __name__ == "__main__":
    main()
