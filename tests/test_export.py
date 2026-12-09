import sqlite3
import unittest
import export

class ExportTest(unittest.TestCase):
    def test_acceptance_and_puzzles(self):
        db=sqlite3.connect(":memory:")
        db.row_factory=sqlite3.Row
        db.execute("ATTACH DATABASE ':memory:' AS grammar")
        db.execute("CREATE TABLE word_forms(search_key,spelling,length,game_alphabet)")
        db.execute("CREATE TABLE frequencies(search_key,rank)")
        db.execute("CREATE TABLE grammar.evidence(search_key,spelling,game_alphabet,pos,tags)")
        db.executemany("INSERT INTO word_forms VALUES (?,?,?,?)",[
            ("augen","Augen",5,1),("augen","augen",5,1),("leben","Leben",5,1),
            ("café","Café",4,0),("xyzzy","xyzzy",5,1)])
        db.executemany("INSERT INTO frequencies VALUES (?,?)",[("augen",2),("leben",1)])
        db.executemany("INSERT INTO grammar.evidence VALUES (?,?,?,?,?)",[
            ("augen","Augen",1,"noun","[]"),("augen","Augen",1,"noun","[]"),
            ("leben","Leben",1,"noun",'["obsolete"]')])
        self.assertEqual(export.accepted(db,5,5),["augen","leben","xyzzy"])
        self.assertEqual(export.puzzles(db,5,5,10),[{"key":"augen","rank":2,"spellings":["Augen"]}])
        db.close()
