"""Case-sensitive Leipzig word frequencies, separate from normalized book ranks."""
import argparse
import collections
import hashlib
import json
import re
import sqlite3
import tarfile
import io
import unicodedata
from pathlib import Path
import curate

CORPUS="deu_news_2023_1M"
URL="https://downloads.wortschatz-leipzig.de/corpora/"+CORPUS+".tar.gz"
ROOT=Path(__file__).resolve().parent

def counts(lines):
    result=collections.Counter()
    for line in lines:
        ident,word,count=line.rstrip("\r\n").split("\t")
        word=unicodedata.normalize("NFC",word)
        if int(ident)>100 and re.fullmatch("[a-zäöüß]+",word.lower()):
            n=int(count)
            if n<1:
                raise ValueError("Nonpositive count")
            result[word]+=n
    return result

def load(path):
    with tarfile.open(path,"r:gz") as archive:
        members=[m for m in archive if m.isfile() and Path(m.name).name==CORPUS+"-words.txt"]
        if len(members)!=1:
            raise ValueError("Expected exactly one corpus word list")
        with io.TextIOWrapper(archive.extractfile(members[0]),encoding="utf-8") as stream:
            result=counts(stream)
    if not result.get("die") or not result.get("Die"):
        raise ValueError("Corpus lacks expected case distinctions")
    return result

def build(path, output):
    result=load(path)
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(output)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS exact_frequency(spelling TEXT PRIMARY KEY COLLATE BINARY,count INTEGER NOT NULL,rank INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS provenance(corpus TEXT,url TEXT,sha256 TEXT)")
            db.execute("DELETE FROM exact_frequency")
            db.execute("DELETE FROM provenance")
            db.executemany("INSERT INTO exact_frequency VALUES (?,?,?)",((w,n,i) for i,(w,n) in enumerate(sorted(result.items(),key=lambda x:(-x[1],x[0])),1)))
            db.execute("INSERT INTO provenance VALUES (?,?,?)",(CORPUS,URL,digest))
    finally:
        db.close()

def nouns(db,limit,max_rank):
    # Exclude spellings whose lowercase counterpart has grammatical function-word evidence.
    # This conservative heuristic reduces sentence-initial contamination, not POS tagging.
    sql="""SELECT x.spelling,x.count,x.rank
    FROM exact.exact_frequency x WHERE x.rank<=?
    AND EXISTS (SELECT 1 FROM word_forms w WHERE w.search_key=lower(x.spelling) AND w.spelling=x.spelling COLLATE BINARY)
    ORDER BY x.rank"""
    # SQLite lower is ASCII-only; use Python keys for German Unicode instead.
    sql="""SELECT spelling,count,rank FROM exact.exact_frequency WHERE rank<=? ORDER BY rank"""
    out=[]
    for r in db.execute(sql,(max_rank,)):
        word=r["spelling"]
        key=word.lower()
        if not word[0].isupper():
            continue
        if not db.execute("SELECT 1 FROM word_forms WHERE search_key=? AND spelling=? COLLATE BINARY AND game_alphabet=1",(key,word)).fetchone():
            continue
        if db.execute("SELECT 1 FROM grammar.evidence WHERE search_key=? AND spelling=? COLLATE BINARY AND pos IN ('det','pron','prep','conj','particle','intj')",(key,key)).fetchone():
            continue
        groups=[g for g in curate.entries(db,key) if g["spelling"]==word and g["pos"]=="noun" and not g["form_of"] and any("form-of" not in a and not set(a).intersection(curate.EXCLUDED) for a in g["analyses"])]
        genders={v for g in groups for v in g["genders"]}
        if len(genders)!=1 or next(iter(genders)) not in ("masculine","feminine","neuter"):
            continue
        out.append(dict(r,article={"masculine":"der","feminine":"die","neuter":"das"}[next(iter(genders))]))
        if len(out)>=limit:
            break
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=ROOT/"build/exact-frequency.sqlite")
    sub=p.add_subparsers(dest="command",required=True)
    imp=sub.add_parser("import")
    imp.add_argument("archive",type=Path)
    q=sub.add_parser("lookup")
    q.add_argument("words",nargs="+")
    n=sub.add_parser("nouns")
    n.add_argument("--limit",type=int,default=30)
    n.add_argument("--max-rank",type=int,default=10000)
    sub.add_parser("stats")
    a=p.parse_args()
    if a.command=="import":
        build(a.archive,a.db)
        return
    uri=a.db.resolve().as_uri()+"?mode=ro"
    if a.command=="nouns":
        if a.limit<1 or a.max_rank<1:
            p.error("positive limit and rank required")
        db=curate.connect(ROOT/"build/wortkern.sqlite",ROOT/"build/grammar.sqlite")
        db.execute("ATTACH DATABASE ? AS exact",(uri,))
        result=nouns(db,a.limit,a.max_rank)
    else:
        db=sqlite3.connect(uri,uri=True)
        db.row_factory=sqlite3.Row
        if a.command=="lookup":
            result=[dict(r) for w in a.words for r in db.execute("SELECT * FROM exact_frequency WHERE spelling=?",(unicodedata.normalize("NFC",w),))]
        else:
            result={"spellings":db.execute("SELECT COUNT(*) FROM exact_frequency").fetchone()[0],"provenance":[dict(r) for r in db.execute("SELECT * FROM provenance")]}
    db.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
