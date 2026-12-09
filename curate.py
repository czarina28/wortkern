"""Read-only curated vocabulary queries over Wortkern and grammar evidence."""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXCLUDED = ("archaic","obsolete","outdated","historical","dialectal","regional","jargon","misspelling","nonstandard","rare")
POS = ("noun","verb","adj","adv","conj","det","intj","num","particle","prep","pron")

def connect(core, grammar):
    db = sqlite3.connect(Path(core).resolve().as_uri()+"?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    db.execute("ATTACH DATABASE ? AS grammar",(Path(grammar).resolve().as_uri()+"?mode=ro",))
    return db

def entries(db, key):
    rows = db.execute("SELECT * FROM grammar.evidence WHERE search_key=? ORDER BY spelling,pos,line_no,sense_no",(key,))
    groups = {}
    for r in rows:
        tags = set(json.loads(r["tags"]))
        bases = [b["word"] for b in json.loads(r["form_of"]) if isinstance(b,dict) and b.get("word")]
        for base in bases or [None]:
            k = (r["spelling"],r["pos"],base)
            g = groups.setdefault(k,{"spelling":k[0],"pos":k[1],"lemma":base or k[0],"form_of":base,"genders":set(),"analyses":set(),"evidence":[]})
            g["genders"].update(json.loads(r["genders"]))
            g["analyses"].add(tuple(sorted(tags)))
            g["evidence"].append([r["line_no"],r["sense_no"]])
    for g in groups.values():
        g["gender_inherited"] = False
        if g["pos"]=="noun" and g["form_of"] and not g["genders"]:
            for r in db.execute("SELECT genders FROM grammar.evidence WHERE search_key=? AND spelling=? COLLATE BINARY AND pos='noun' AND json_array_length(form_of)=0 AND NOT EXISTS (SELECT 1 FROM json_each(tags) WHERE value='form-of')",(g["lemma"].lower(),g["lemma"])):
                g["genders"].update(json.loads(r[0]))
            g["gender_inherited"] = bool(g["genders"])
        g["genders"] = sorted(g["genders"])
        g["analyses"] = sorted(g["analyses"])
    return list(groups.values())

def select(db, policy, length=None, max_rank=2000, limit=50):
    if policy=="wortfuenf":
        length=5
    conditions=["e.game_alphabet=1","e.pos IN ("+",".join("?" for _ in POS)+")",
                "NOT EXISTS (SELECT 1 FROM json_each(e.tags) WHERE value IN ("+",".join("?" for _ in EXCLUDED)+"))",
                "EXISTS (SELECT 1 FROM word_forms w WHERE w.search_key=e.search_key AND w.spelling=e.spelling COLLATE BINARY AND w.game_alphabet=1)",
                "f.rank <= ?"]
    args=[*POS,*EXCLUDED,max_rank]
    if length is not None:
        conditions.append("length(e.search_key)=?")
        args.append(length)
    if policy=="derdiedasdie":
        conditions.extend(["e.pos='noun'","json_array_length(e.form_of)=0","NOT EXISTS (SELECT 1 FROM json_each(e.tags) WHERE value='form-of')","json_array_length(e.genders)=1",
          """(SELECT COUNT(DISTINCT j.value) FROM grammar.evidence n JOIN json_each(n.genders) j
          WHERE n.search_key=e.search_key AND n.spelling=e.spelling COLLATE BINARY AND n.pos='noun'
          AND json_array_length(n.form_of)=0)=1"""])
    sql="""SELECT DISTINCT e.search_key,e.spelling,f.rank,f.count
        FROM frequencies f JOIN grammar.evidence e ON e.search_key=f.search_key
        WHERE """+" AND ".join(conditions)+" ORDER BY f.rank,e.spelling"
    result=[]
    seen=set()
    for r in db.execute(sql,args):
        item=dict(r)
        if policy=="wortfuenf" and item["search_key"] in seen:
            continue
        if policy=="wortfuenf":
            item["spellings"]=[x[0] for x in db.execute("SELECT DISTINCT spelling FROM grammar.evidence WHERE search_key=? AND game_alphabet=1 ORDER BY spelling",(item["search_key"],))]
            item.pop("spelling")
        elif policy=="derdiedasdie":
            genders={gender for g in entries(db,item["search_key"]) if g["spelling"]==item["spelling"] and g["pos"]=="noun" and not g["form_of"] for gender in g["genders"]}
            if len(genders)!=1:
                continue
            item["article"]={"masculine":"der","feminine":"die","neuter":"das"}[next(iter(genders))]
        seen.add(item["search_key"])
        result.append(item)
        if len(result)>=limit:
            break
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=ROOT/"build/wortkern.sqlite")
    p.add_argument("--grammar",type=Path,default=ROOT/"build/grammar.sqlite")
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("lookup")
    q.add_argument("word")
    s=sub.add_parser("words")
    s.add_argument("policy",choices=["wortfuenf","derdiedasdie","wortgefuehl"])
    s.add_argument("--length",type=int)
    s.add_argument("--max-rank",type=int,default=2000)
    s.add_argument("--limit",type=int,default=50)
    a=p.parse_args()
    db=connect(a.db,a.grammar)
    try:
        if a.command=="lookup":
            import unicodedata
            result=entries(db,unicodedata.normalize("NFC",a.word.strip()).lower())
        else:
            if a.limit<1 or a.max_rank<1 or (a.length is not None and a.length<1):
                p.error("length, limit and max-rank must be positive")
            result=select(db,a.policy,a.length,a.max_rank,a.limit)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
