import unittest

class TestRFMLogic(unittest.TestCase):
    @staticmethod
    def classify_by_total_score(total_score: int) -> str:
        if total_score >= 13:
            return "VIP/Champions"
        if total_score >= 9:
            return "Loyal Customers"
        if total_score >= 5:
            return "At Risk"
        return "Lost Customers"

    def test_segmentation_logic(self):
        cases = [
            (15, "VIP/Champions"),
            (10, "Loyal Customers"),
            (7, "At Risk"),
            (3, "Lost Customers"),
        ]
        for total_score, expected in cases:
            actual = self.classify_by_total_score(total_score)
            self.assertEqual(actual, expected)

if __name__ == '__main__':
    unittest.main()