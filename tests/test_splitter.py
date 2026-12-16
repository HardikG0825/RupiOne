import unittest
from splitter import compute_balances, settle


class TestSplitter(unittest.TestCase):

    def test_balances_sum_to_zero(self):
        entries = [("A", 900), ("B", 300)]
        participants = ["A", "B", "C"]

        balances = compute_balances(entries, participants)

        self.assertAlmostEqual(sum(balances.values()), 0, places=2)

    def test_abc_example(self):
        entries = [("A", 900), ("B", 300)]
        participants = ["A", "B", "C"]

        balances = compute_balances(entries, participants)
        result = settle(balances)

        expected = [
            ("C", "A", 400.0),
            ("B", "A", 100.0)
        ]

        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
    
