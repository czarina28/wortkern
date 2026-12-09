import sqlite3
import unittest
import curate

class CurateTest(unittest.TestCase):
    def test_inheritance_and_case(self):
        db=sqlite3.connect(":memory:")
        db.row_factory=sqlite3.Row
        db.execute("ATTACH DATABASE ':memory:' AS grammar")
        db.execute("CREATE TABLE grammar.evidence(line_no,sense_no,spelling,search_key,pos,genders,form_of,tags,game_alphabet)")
        db.executemany("INSERT INTO grammar.evidence VALUES (?,?,?,?,?,?,?,?,?)",[
            (1,0,"Auge","auge","noun",'["neuter"]','[]','["neuter"]',1),
            (2,0,"Augen","augen","noun",'[]','[{"word":"Auge"}]','["form-of","plural"]',1),
            (2,1,"Augen","augen","noun",'[]','[{"word":"Auge"}]','["form-of","dative","plural"]',1),
            (3,0,"augen","augen","verb",'[]','[]','[]',1)])
        result=curate.entries(db,"augen")
        self.assertEqual(len(result),2)
        self.assertEqual(result[0]["genders"],["neuter"])
        self.assertTrue(result[0]["gender_inherited"])
        self.assertEqual(len(result[0]["analyses"]),2)
        self.assertEqual(result[1]["genders"],[])
        db.close()
