import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import wortkern as wk


class LexiconTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.output = self.directory / "test.sqlite"
        self.sources = []
        self.fixture("enz", "lines", "Maß\nMass\nStraße\nSTRASSE\nCafe\u0301\nCafé\nHäuser\nHaus\nHäuser\nfoo-bar\n123\n")
        self.fixture("spiel", "jsonl", "\n".join(json.dumps(x) for x in [
            {"word": "häuser", "base": "haus", "source": "morphology"},
            {"word": "Maß"}, {"word": "läufst", "base": "laufen"}
        ]) + "\n")

    def fixture(self, name, fmt, content):
        path = self.directory / name
        path.write_text(content, encoding="utf-8")
        self.sources.append(dict(id=name, filename=name, format=fmt,
                                 revision="fixture", url="https://example.invalid",
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                 license="fixture", license_file="fixture"))

    def test_normalization(self):
        self.assertEqual(wk.key("STRAẞE"), "straße")
        self.assertNotEqual(wk.key("Maß"), wk.key("Mass"))
        self.assertEqual(wk.key("Cafe\u0301"), "café")
        self.assertNotEqual(wk.key("Häuser"), wk.key("Hauser"))

    def test_import_lookup_and_stats(self):
        wk.build(self.sources, self.directory, self.output)
        db = wk.query_db(self.output)
        self.addCleanup(db.close)
        self.assertEqual(len(wk.lookup(db, "HÄUSER")), 3)
        self.assertEqual(len(wk.lookup(db, "Maß")), 2)
        self.assertEqual(len(wk.lookup(db, "Mass")), 1)
        self.assertEqual(len(wk.lookup(db, "Café")), 2)
        self.assertEqual(wk.lookup(db, "Café")[0]["game_alphabet"], 0)
        self.assertEqual(wk.lookup(db, "läufst")[0]["base_claim"], "laufen")
        self.assertEqual(wk.lookup(db, "foo-bar"), [])
        self.assertEqual(wk.stats(db)["game_candidates"], 7)
        self.assertEqual(wk.stats(db)["imports"][0]["rows_excluded"], 2)

    def test_rebuild_and_bad_checksum(self):
        wk.build(self.sources, self.directory, self.output)
        original = self.output.read_bytes()
        wk.build(self.sources, self.directory, self.output)
        self.assertEqual(original, self.output.read_bytes())
        (self.directory / "enz").write_text("changed")
        with self.assertRaises(ValueError):
            wk.build(self.sources, self.directory, self.output)
        self.assertEqual(original, self.output.read_bytes())

    def test_cached_download_checks_hash(self):
        wk.download(self.sources, self.directory)
        (self.directory / "enz").write_text("corrupt")
        with self.assertRaises(ValueError):
            wk.download(self.sources, self.directory)


if __name__ == "__main__":
    unittest.main()
