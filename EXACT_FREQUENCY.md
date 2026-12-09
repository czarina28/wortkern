# v0.3.2 experimental exact frequency
Source: Leipzig Corpora Collection, deu_news_2023_1M.
https://cls.wortschatz-leipzig.de/en?corpusLanguage=deu
Download: https://downloads.wortschatz-leipzig.de/corpora/deu_news_2023_1M.tar.gz
Format: https://wortschatz.informatik.uni-leipzig.de/public/documents/Format_Download_File-eng.pdf
Attribution: Leipzig Corpora Collection, Universität Leipzig; Goldhahn,
Eckart and Quasthoff (2012), Building Large Monolingual Dictionaries at
the Leipzig Corpora Collection. Check package-specific licensing before
redistribution; do not redistribute raw corpus. SHA256 recorded at import.
Changes: NFC normalization, alphabet filtering, case-sensitive ranking.
Run:
    wget -O data/deu_news_2023_1M.tar.gz https://downloads.wortschatz-leipzig.de/corpora/deu_news_2023_1M.tar.gz
    python3 exact_frequency.py import data/deu_news_2023_1M.tar.gz
    python3 exact_frequency.py stats
    python3 exact_frequency.py lookup die Die Haus haus Leben leben
    python3 exact_frequency.py nouns --limit 30
No existing database modified. New noun selection is experimental and
does not replace curate.py. Counts include sentence-initial tokens and
homonyms. Conservative function-word exclusion can remove legitimate
nouns. News corpus is not representative of all everyday speech.
Archive availability, live schema and package-specific license not verified
by running a download in this session. Fixture not executed here.
