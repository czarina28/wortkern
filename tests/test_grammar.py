import io
import json
import unittest
import grammar

class GrammarTest(unittest.TestCase):
    def test_case_and_language(self):
        rows = [
            {"lang_code":"de","word":"Macht","pos":"noun","tags":["feminine"]},
            {"lang_code":"de","word":"macht","pos":"verb","senses":[{"form_of":[{"word":"machen"}],"tags":["form-of"]}]},
            {"lang_code":"en","word":"Haus","pos":"noun"},
            {"lang_code":"de","word":"Café","pos":"noun","tags":["neuter"]},
        ]
        result = list(grammar.records(io.StringIO("\n".join(map(json.dumps,rows)))))
        self.assertEqual([r[2] for r in result],["Macht","macht","Café"])
        self.assertEqual(result[0][3],result[1][3])
        self.assertEqual(json.loads(result[0][5]),["feminine"])
        self.assertEqual(json.loads(result[1][6]),[{"word":"machen"}])
        self.assertEqual(result[2][-1],0)
