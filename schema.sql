PRAGMA foreign_keys = ON;
PRAGMA user_version = 1;
CREATE TABLE sources (
 id TEXT PRIMARY KEY, revision TEXT NOT NULL, url TEXT NOT NULL,
 sha256 TEXT NOT NULL, license TEXT NOT NULL, license_file TEXT NOT NULL
);
CREATE TABLE word_forms (
 id INTEGER PRIMARY KEY,
 spelling TEXT NOT NULL UNIQUE,
 search_key TEXT NOT NULL,
 length INTEGER NOT NULL,
 signature TEXT NOT NULL,
 game_alphabet INTEGER NOT NULL CHECK(game_alphabet IN (0,1))
);
CREATE TABLE word_sources (
 word_id INTEGER NOT NULL REFERENCES word_forms(id),
 source_id TEXT NOT NULL REFERENCES sources(id),
 line_number INTEGER NOT NULL,
 original TEXT NOT NULL,
 base_claim TEXT,
 metadata_json TEXT,
 PRIMARY KEY(source_id,line_number)
);
CREATE INDEX word_search ON word_forms(search_key);
CREATE INDEX word_length ON word_forms(length,game_alphabet);
CREATE INDEX word_signature ON word_forms(signature);
CREATE INDEX provenance_word ON word_sources(word_id);
CREATE TABLE import_stats (
 source_id TEXT PRIMARY KEY REFERENCES sources(id),
 rows_read INTEGER NOT NULL, rows_imported INTEGER NOT NULL, rows_excluded INTEGER NOT NULL
);
-- Case-insensitive game keys; original spelling remains distinct above.
CREATE VIEW game_candidates AS
 SELECT search_key, length, signature, COUNT(*) AS spelling_count
 FROM word_forms WHERE game_alphabet=1
 GROUP BY search_key,length,signature;
