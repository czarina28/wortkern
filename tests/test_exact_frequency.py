import unittest
from exact_frequency import counts

class ExactFrequencyTest(unittest.TestCase):
    def test_case(self):
        self.assertEqual(counts(["101\tdie\t1000\n","102\tDie\t20\n","103\tMaß\t5\n","104\tMass\t2\n","105\tCafé\t4\n"]),{"die":1000,"Die":20,"Maß":5,"Mass":2})
