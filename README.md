# Wortkern v0.1

Shared German lexical infrastructure for word games and language exploration.

## Quick start (Python 3.11+)

```sh
python3 wortkern.py download
python3 wortkern.py build
python3 wortkern.py stats
python3 wortkern.py lookup Häuser
python3 -m unittest discover -s tests -v
```

See [development and data policy](DEVELOPMENT.md) for schema, normalization, license details and usage. Downloads and generated databases are local only. Candidate membership is not verified normative spelling or commercial clearance.

The pinned full build yields 804,730 distinct spellings and 723,706 standard-alphabet candidate keys, including 11,096 five-letter candidates.
