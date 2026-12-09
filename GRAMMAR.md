# v0.3 experimental grammatical evidence

Download the compressed raw German-edition JSONL from
https://kaikki.org/dewiktionary/rawdata.html into data/de-extract.jsonl.gz.
Record the actual dump date shown on that page; the download changes over time.
Keep the downloaded file for reproducibility. The importer records SHA-256.

```sh
python3 grammar.py import data/de-extract.jsonl.gz --edition 2026-11-01
python3 grammar.py stats
python3 grammar.py lookup Augen
python3 grammar.py lookup Haus
python3 grammar.py lookup Macht
python3 grammar.py lookup Leben
```

Replace the example edition date if the upstream dump has changed.
Allow several GB of free disk space. The importer streams gzip directly.
It preserves exact case, POS, explicit form_of relations and tags per sense.
Missing gender or base is unknown, not inferred. No automatic canonical
spelling approval, no lemma gender propagation yet, no generated inflections.
Inspect actual extraction output before designing those steps.
Grammar evidence lives in build/grammar.sqlite, separate from the existing
candidate and frequency database. Accented entries remain evidence but
game_alphabet excludes them from game use.

Source: German Wiktionary contributors, extracted with Wiktextract by
Tatu Ylonen / Kaikki. https://kaikki.org/dewiktionary/
Source page attribution: https://de.wiktionary.org/wiki/ (append entry title).
Licenses: CC BY-SA and GFDL as stated by Kaikki; consult
https://de.wiktionary.org/wiki/Wiktionary:Urheberrechte and
https://creativecommons.org/licenses/by-sa/4.0/ before distribution.
Extraction and filtering are modifications. No data committed or redistributed.
Commercial distribution requires reviewing attribution, share-alike and
the unresolved rights of other Wortkern sources.
