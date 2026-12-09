"""Wortkern v0.1: reproducible candidate lexicon, not a normative dictionary."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
import unicodedata
import urllib.request
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "sources.json"
GAME = re.compile(r"[a-zäöüß]+\Z")


def normalize(word):
    return unicodedata.normalize("NFC", word.strip())


def key(word):
    return normalize(normalize(word).lower())


def is_word(word):
    # Preserve accented single words; reject punctuation, digits and whitespace.
    return bool(word) and all(c.isalpha() for c in word)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, source):
    if digest(path) != source["sha256"]:
        raise ValueError(f"Checksum mismatch: {path}")


def download(sources, directory):
    directory.mkdir(parents=True, exist_ok=True)
    for source in sources:
        target = directory / source["filename"]
        if target.exists():
            verify(target, source)
            continue
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
            path = Path(tmp.name)
            try:
                with urllib.request.urlopen(source["url"], timeout=60) as response:
                    while chunk := response.read(1024 * 1024):
                        tmp.write(chunk)
                tmp.flush()
                verify(path, source)
                os.replace(path, target)
            finally:
                path.unlink(missing_ok=True)


def records(path, fmt):
    with path.open(encoding="utf-8-sig") as file:
        for i, line in enumerate(file, 1):
            if fmt == "lines":
                yield i, line.rstrip("\r\n"), None, None
            elif fmt == "jsonl":
                row = json.loads(line)
                yield i, row["word"], row.get("base"), json.dumps(row, ensure_ascii=False)
            else:
                raise ValueError(f"Unknown format: {fmt}")


def build(sources, directory, output):
    # A failed build never overwrites an existing database.
    for source in sources:
        verify(directory / source["filename"], source)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".sqlite", delete=False) as tmp:
        path = Path(tmp.name)
    try:
        db = sqlite3.connect(path)
        try:
            db.executescript((ROOT / "schema.sql").read_text())
            with db:
                for source in sources:
                    sid = source["id"]
                    db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?)",
                               tuple(source[k] for k in ("id", "revision", "url", "sha256", "license", "license_file")))
                    read = imported = 0
                    for lineno, raw, base, metadata in records(directory / source["filename"], source["format"]):
                        read += 1
                        spelling = normalize(raw)
                        if not is_word(spelling):
                            continue
                        k = key(spelling)
                        db.execute("INSERT OR IGNORE INTO word_forms(spelling,search_key,length,signature,game_alphabet) VALUES (?,?,?,?,?)",
                                   (spelling, k, len(k), "".join(sorted(k)), int(bool(GAME.fullmatch(k)))))
                        word_id = db.execute("SELECT id FROM word_forms WHERE spelling=?", (spelling,)).fetchone()[0]
                        db.execute("INSERT INTO word_sources VALUES (?,?,?,?,?,?)",
                                   (word_id, sid, lineno, raw, base, metadata))
                        imported += 1
                    db.execute("INSERT INTO import_stats VALUES (?,?,?,?)", (sid, read, imported, read-imported))
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite integrity check failed")
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("SQLite foreign key check failed")
        finally:
            db.close()
        os.replace(path, output)
    finally:
        path.unlink(missing_ok=True)


def query_db(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def lookup(db, word):
    rows = db.execute("""
        SELECT w.spelling,w.search_key,w.length,w.game_alphabet,p.source_id,
               p.original,p.line_number,p.base_claim
        FROM word_forms w JOIN word_sources p ON p.word_id=w.id
        WHERE w.search_key=? ORDER BY w.spelling,p.source_id,p.line_number
    """, (key(word),))
    return [dict(row) for row in rows]


def stats(db):
    lengths = [dict(r) for r in db.execute(
        "SELECT length, COUNT(*) AS candidates FROM game_candidates GROUP BY length ORDER BY length")]
    return {"distinct_spellings": db.execute("SELECT COUNT(*) FROM word_forms").fetchone()[0],
            "game_candidates": sum(r["candidates"] for r in lengths),
            "lengths": lengths,
            "imports": [dict(r) for r in db.execute("SELECT * FROM import_stats ORDER BY source_id")]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--db", type=Path, default=ROOT / "build" / "wortkern.sqlite")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("download")
    sub.add_parser("build")
    sub.add_parser("stats")
    find = sub.add_parser("lookup")
    find.add_argument("word")
    args = parser.parse_args(argv)
    try:
        sources = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if args.command == "download":
            download(sources, args.data)
        elif args.command == "build":
            build(sources, args.data, args.db)
        else:
            db = query_db(args.db)
            try:
                result = stats(db) if args.command == "stats" else lookup(db, args.word)
                print(json.dumps(result, ensure_ascii=False, indent=2))
                if args.command == "lookup" and not result:
                    return 1
            finally:
                db.close()
    except (OSError, ValueError, sqlite3.Error, KeyError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
