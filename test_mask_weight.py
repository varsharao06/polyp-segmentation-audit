"""Regression checks for the saved benchmark and its weighting assumptions."""

import json
import unittest

from mask_weight import REPORT, audit


class WeightTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(REPORT.read_text(encoding="utf-8"))
        self.report = audit(self.data)
        self.weights = self.report["minimum_weight_percent"]

    def test_test_only(self):
        counts = self.data["manifest_check"]["counts"]
        expected = self.data["saved_cleaning_report"]["total_valid_pairs"]
        self.assertEqual(expected - counts["train"] - counts["validation"], 798)
        self.assertEqual(self.report["test_rows"], 798)

    def test_minimum_rows(self):
        self.assertEqual(self.report["shared_groups"], 59)
        self.assertEqual(self.report["minimum_rows"], 118)

    def test_equal_rows(self):
        result = self.weights["Equal weight per row"]
        self.assertAlmostEqual(result["total"], 100 * 118 / 798)
        self.assertEqual(result["by_split"]["cvc300"], result["by_split"]["colondb"])

    def test_equal_sets(self):
        result = self.weights["Equal weight per test set"]
        self.assertAlmostEqual(result["total"], 20 * (59 / 60 + 59 / 380))
        self.assertAlmostEqual(result["by_split"]["cvc300"], 20 * 59 / 60)

    def test_totals(self):
        for result in self.weights.values():
            self.assertAlmostEqual(sum(result["by_split"].values()), result["total"])

    def test_reject_changed_comparison(self):
        self.data["direct_mask_comparison"]["byte_identical_processed_mask_pairs"] -= 1
        with self.assertRaisesRegex(ValueError, "comparison"):
            audit(self.data)

    def test_reject_impossible_counts(self):
        for n in (0, 58, True, 60.5, -1):
            self.data["manifest_check"]["counts"]["cvc300"] = n
            with self.assertRaises(ValueError):
                audit(self.data)

    def test_reject_changed_within_split_assumption(self):
        self.data["saved_duplicate_report"]["mask"]["within"]["cvc300"] = 1
        with self.assertRaisesRegex(ValueError, "CVC-300"):
            audit(self.data)

    def test_reject_unexpected_split(self):
        self.data["manifest_check"]["counts"].pop("etis")
        with self.assertRaisesRegex(ValueError, "splits"):
            audit(self.data)


if __name__ == "__main__":
    unittest.main()
