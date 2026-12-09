# v0.4 local dictionary releases
Run from repository root after building existing databases.
```sh
python3 export.py wortfuenf --version 0.4.0 --output build/exports/wortfuenf-0.4.0
python3 export.py wortgefuehl --version 0.4.0 --output build/exports/wortgefuehl-0.4.0 --min-length 3 --max-length 12
python3 export.py derdiedasdie --version 0.4.0 --output build/exports/derdiedasdie-0.4.0
```
Default rank ceiling 10000; adjustable with --max-rank. Word game ranks
are normalized Google Books ranks; noun ranks are exact Leipzig ranks.
accepted.txt contains lowercase keys, sorted lexically, one per line.
solutions.txt contains unique keys in rank order. solutions.json contains
key, rank and eligible exact spellings. nouns.json contains spelling,
article, rank and count; nouns.txt contains article and spelling.
UTF-8, NFC source spelling, no foreign accents. No API.
Manifest includes input hashes, source provenance, parameters, counts and
output hashes (excluding manifest itself). Existing releases are not
overwritten. Re-run into a new directory to reproduce a release with the
same input databases, code and parameters. Generated files stay in build/.
These are candidate dictionaries, not manually verified vocabulary.
Review source licensing before public or commercial distribution; bundled
source notes do not constitute clearance. No game integration.
