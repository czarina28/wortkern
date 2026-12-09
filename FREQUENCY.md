# Wortkern v0.2 frequency layer

After merging, run from the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 frequency.py import
python3 frequency.py stats
python3 frequency.py words --length 5 --tier common --limit 50
```

The importer enriches the existing database in a transaction. No dictionary
entries are removed. Rebuilding with wortkern.py build resets the frequency
layer; rerun the frequency import afterwards.

Source: orgtre/google-books-ngram-frequency, German 1-grams, Google Books
Ngram Corpus v3, books published 2010–2019. Source repository:
https://github.com/orgtre/google-books-ngram-frequency
Declared license: CC BY 3.0 https://creativecommons.org/licenses/by/3.0/
Credit Google Books Ngram Corpus and the orgtre cleaned frequency lists.
Changes: retain only German game alphabet, lowercase NFC, aggregate equal
keys, rerank by descending counts with alphabetical tie breaks. Translation
columns are not imported. Pinned commit and Git blob verified on import;
SHA-256 recorded in the database. No source data committed.

Ranks 1–2000 common, 2001–6000 intermediate, remaining ranked uncommon.
Unranked means absent from this limited corpus list, not necessarily rare.
These are provisional corpus frequency tiers, not CEFR or verified puzzle
difficulty. Written book frequency is not conversational frequency.
No candidates are automatically approved as solutions. Upstream dictionary
rights remain unresolved; keep generated data local.
