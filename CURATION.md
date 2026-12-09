# Experimental v0.3.1

Requires both existing databases and SQLite JSON functions. No rebuild or writes.
Run:
```sh
python3 curate.py lookup Augen
python3 curate.py lookup Haus
python3 curate.py words wortfuenf --limit 50
python3 curate.py words derdiedasdie --limit 50
python3 curate.py words wortgefuehl --length 8 --max-rank 6000 --limit 50
```
Selection requires exact spelling in both sources, standard game alphabet,
a supported POS and at least one sense without excluded tags.
Default rank cutoff 2000, configurable; ranks are case-aggregated.
Wortfuenf deduplicates normalized keys and returns all attested grammatical
spellings (including variants not independently eligible as solutions).
derdiedasdie requires noun evidence without explicit form-of and a single
attested gender across noun lemma evidence. Missing or incomplete source
evidence can still cause misclassification; review before publishing.
Lookup groups by spelling, POS and explicit base, preserving source row
references and tag combinations. Gender inheritance uses exact-case noun
lemma matches and preserves multiple genders. No recursive resolution.
These are experimental selection policies, not authoritative word validation.
No game integrations. Existing licensing obligations remain (GRAMMAR.md,
FREQUENCY.md). Do not distribute exports without reviewing source licenses.
