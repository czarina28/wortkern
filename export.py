"""Generate local experimental dictionaries; no runtime service."""
import argparse
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path
import curate
import exact_frequency

ROOT=Path(__file__).resolve().parent

def accepted(db, minimum, maximum):
    return [r[0] for r in db.execute(
        "SELECT DISTINCT search_key FROM word_forms WHERE game_alphabet=1 AND length BETWEEN ? AND ? ORDER BY search_key",
        (minimum,maximum))]

def puzzles(db, minimum, maximum, max_rank):
    # Rank by normalized frequency, but only expose eligible exact spellings.
    sql="""SELECT DISTINCT w.search_key,w.spelling,f.rank
    FROM frequencies f JOIN word_forms w ON w.search_key=f.search_key
    JOIN grammar.evidence e ON e.search_key=w.search_key AND e.spelling=w.spelling COLLATE BINARY
    WHERE w.game_alphabet=1 AND e.game_alphabet=1 AND w.length BETWEEN ? AND ?
    AND f.rank<=? AND e.pos IN ("""+",".join("?" for _ in curate.POS)+""")
    AND NOT EXISTS (SELECT 1 FROM json_each(e.tags) WHERE value IN ("""+",".join("?" for _ in curate.EXCLUDED)+"""))
    ORDER BY f.rank,w.search_key,w.spelling"""
    groups={}
    for r in db.execute(sql,(minimum,maximum,max_rank,*curate.POS,*curate.EXCLUDED)):
        g=groups.setdefault(r["search_key"],{"key":r["search_key"],"rank":r["rank"],"spellings":[]})
        g["spellings"].append(r["spelling"])
    return list(groups.values())

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def export(profile, output, minimum, maximum, max_rank, version, core, grammar, exact):
    if output.exists():
        raise FileExistsError("Choose a new release directory: "+str(output))
    output.parent.mkdir(parents=True,exist_ok=True)
    inputs={"core":core,"grammar":grammar}
    if profile=="derdiedasdie":
        inputs["exact_frequency"]=exact
    before={k:digest(v) for k,v in inputs.items()}
    db=curate.connect(core,grammar)
    try:
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            stage=Path(tmp)/"release"
            stage.mkdir()
            counts={}
            if profile=="derdiedasdie":
                db.execute("ATTACH DATABASE ? AS exact",(exact.resolve().as_uri()+"?mode=ro",))
                rows=exact_frequency.nouns(db,max_rank,max_rank)
                rows=[r for r in rows if minimum<=len(r["spelling"])<=maximum]
                write_json(stage/"nouns.json",rows)
                (stage/"nouns.txt").write_text("".join(r["article"]+" "+r["spelling"]+"\n" for r in rows),encoding="utf-8")
                counts["nouns"]=len(rows)
            else:
                keys=accepted(db,minimum,maximum)
                rows=puzzles(db,minimum,maximum,max_rank)
                if not set(r["key"] for r in rows).issubset(keys):
                    raise ValueError("Solution outside acceptance dictionary")
                (stage/"accepted.txt").write_text("".join(k+"\n" for k in keys),encoding="utf-8")
                (stage/"solutions.txt").write_text("".join(r["key"]+"\n" for r in rows),encoding="utf-8")
                write_json(stage/"solutions.json",rows)
                counts.update(accepted=len(keys),solutions=len(rows))
            if not all(counts.values()):
                raise ValueError("Empty dictionary; check inputs and selection")
            if before!={k:digest(v) for k,v in inputs.items()}:
                raise RuntimeError("Input database changed during export")
            for name in ("GRAMMAR.md","FREQUENCY.md","EXACT_FREQUENCY.md"):
                (stage/name).write_bytes((ROOT/name).read_bytes())
            import shutil
            shutil.copytree(ROOT/"licenses",stage/"licenses")
            write_json(stage/"manifest.json",{"schema_version":1,"release":version,"profile":profile,
                "minimum_length":minimum,"maximum_length":maximum,"max_rank":max_rank,
                "counts":counts,"input_sha256":before,
                "core_sources":[dict(r) for r in db.execute("SELECT * FROM sources ORDER BY id")],
                "grammar_sources":[dict(r) for r in db.execute("SELECT * FROM grammar.provenance")],
                "frequency_sources":[dict(r) for r in db.execute("SELECT * FROM exact.provenance" if profile=="derdiedasdie" else "SELECT * FROM frequency_sources")],
                "distribution_status":"experimental; source licensing review required before distribution",
                "files":{str(p.relative_to(stage)):digest(p) for p in sorted(stage.rglob("*")) if p.is_file()}})
            stage.rename(output)
    finally:
        db.close()
    return counts

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",choices=["wortfuenf","wortgefuehl","derdiedasdie"])
    p.add_argument("--version",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--min-length",type=int)
    p.add_argument("--max-length",type=int)
    p.add_argument("--max-rank",type=int,default=10000)
    p.add_argument("--core",type=Path,default=ROOT/"build/wortkern.sqlite")
    p.add_argument("--grammar",type=Path,default=ROOT/"build/grammar.sqlite")
    p.add_argument("--exact",type=Path,default=ROOT/"build/exact-frequency.sqlite")
    a=p.parse_args()
    defaults={"wortfuenf":(5,5),"wortgefuehl":(3,12),"derdiedasdie":(1,100)}
    lo,hi=defaults[a.profile]
    lo=a.min_length if a.min_length is not None else lo
    hi=a.max_length if a.max_length is not None else hi
    if not 1<=lo<=hi or a.max_rank<1 or (a.profile=="wortfuenf" and (lo,hi)!=(5,5)):
        p.error("Invalid length or rank")
    print(json.dumps(export(a.profile,a.output,lo,hi,a.max_rank,a.version,a.core,a.grammar,a.exact),indent=2))

if __name__=="__main__":
    main()
