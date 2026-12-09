# Wortkern v0.1

A reproducible, local German candidate lexicon. No external dependencies;
Python 3.11+ and its bundled SQLite suffice.

## Quick start

From the repository root:

```sh
python3 wortkern.py download
python3 wortkern.py build
python3 wortkern.py stats
python3 wortkern.py lookup Häuser
python3 wortkern.py lookup Maß
python3 -m unittest discover -s tests -v
```

Optional global flags precede the command:
`--data /path/to/downloads --db /path/to/wortkern.sqlite`.
The lookup returns JSON with all original spellings and provenance; exit code
1 means no match, 2 means an error. Stats distinguishes exact spellings from
deduplicated game keys.

## Data policy and reproducibility

sources.json pins upstream Git commits and SHA-256 hashes. Download verifies
both new and cached files. Never silently update a source: amend the manifest
and record the new hash after reviewing the upstream revision. A checksum
failure leaves the existing database unchanged; move the corrupt cache aside
and download again. Builds reconstruct the database in a temporary file,
check SQLite integrity and foreign keys, then replace the output atomically.
Close consumers before rebuilding on platforms that lock open files.

The upstream ENZ and Spielwörter repositories declare CC0-1.0; copies of
their exact pinned license texts are in licenses/. See:
- https://github.com/enz/german-wordlist
- https://github.com/marekventur/spielwoerter

These declarations do not establish that all underlying database rights
have been cleared. Spielwörter uses other corpora and AI-generated judgments;
ENZ also has incomplete provenance. Keep downloaded data and generated
SQLite files local pending review of upstream rights, particularly EU
database rights. No claims of commercial clearance are made here.
The source licenses apply to their datasets, not automatically to Wortkern code.
No separate license for Wortkern code has been selected.

## Schema and normalization

- word_forms: NFC exact spelling, lowercase NFC search key, Unicode code-point
  length, sorted letter signature, game alphabet flag.
- sources: pinned revision, URL, checksum and declared license.
- word_sources: source row, original spelling, claimed lemma and original JSON
  metadata where available. Claims are not verified lexical facts.
- import_stats: source row counts and excluded rows.
- game_candidates: deduplicated lowercase keys using a-z, ä, ö, ü, ß.

Single alphabetic strings are imported even if they contain accents or
non-German letters; the game alphabet flag excludes those from standard
letter games. Punctuation, spaces, numbers and empty strings are omitted
in this release. Lowercasing preserves ß, unlike full Unicode casefolding;
umlauts are not folded. Exact spellings retain case, including nouns.
Accents are preserved, not silently mapped to ASCII.

Presence in a source means candidate attestation, not proof of legitimacy.
No raw candidate is automatically designated an approved puzzle answer.
Regional/historical spelling review, frequency datasets, curated solution
pools, verified definitions, hyphenated words and game APIs are later work.

Example SQL:

```sql
SELECT search_key FROM game_candidates WHERE length=5 ORDER BY search_key;
SELECT search_key FROM game_candidates
 WHERE length=7 AND instr(search_key,'sch')>0;
```

No games are modified by this repository.
