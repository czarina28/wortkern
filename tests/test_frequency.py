import sqlite3
import unittest
import frequency

class FrequencyTest(unittest.TestCase):
    def test_ranking_and_preservation(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE game_candidates(search_key TEXT, length INTEGER)")
        db.executemany("INSERT INTO game_candidates VALUES (?,?)", [("maß",3),("mass",4),("häuser",6),("selten",6)])
        raw = "ngram,freq\nMaß,10\nMAẞ,5\nMass,20\nHäuser,8\nCafé,99\n".encode()
        frequency.enrich(db,raw)
        frequency.enrich(db,raw)
        rows = dict(db.execute("SELECT search_key,rank FROM ranked_candidates"))
        self.assertEqual(rows,{"maß":2,"mass":1,"häuser":3,"selten":None})
        self.assertEqual(db.execute("SELECT count FROM frequencies WHERE search_key='maß'").fetchone()[0],15)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM frequencies").fetchone()[0],3)

    def test_bad_blob(self):
        with self.assertRaises(ValueError):
            frequency.verify(b"wrong")
