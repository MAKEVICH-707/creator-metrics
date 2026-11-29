import io
import unittest

from creator_metrics import analyze_csv, calculate_metrics


class CalculateMetricsTests(unittest.TestCase):
    def test_rates_and_financial_totals(self):
        result = calculate_metrics({
            "views": 1000, "clicks": 100, "purchases": 10,
            "revenue": 150, "refunds": 1, "disputes": 1, "ad_spend": 40,
        })
        self.assertEqual(result["click_through_rate"], 10.0)
        self.assertEqual(result["click_to_purchase_rate"], 10.0)
        self.assertEqual(result["refund_rate"], 10.0)
        self.assertEqual(result["dispute_rate"], 10.0)
        self.assertEqual(result["revenue_after_ad_spend"], 110.0)

    def test_zero_denominators_return_zero(self):
        result = calculate_metrics({})
        self.assertEqual(result["click_through_rate"], 0.0)
        self.assertEqual(result["click_to_purchase_rate"], 0.0)
        self.assertEqual(result["refund_rate"], 0.0)


class AnalyzeCsvTests(unittest.TestCase):
    def test_aggregates_multiple_rows(self):
        source = io.StringIO(
            "date,views,clicks,purchases,revenue,refunds,disputes,ad_spend\n"
            "2026-01-01,1000,100,10,150,1,0,40\n"
            "2026-01-02,500,50,5,75,0,1,10\n"
        )
        result = analyze_csv(source)
        self.assertEqual(result["views"], 1500.0)
        self.assertEqual(result["purchases"], 15.0)
        self.assertEqual(result["revenue"], 225.0)
        self.assertEqual(result["disputes"], 1.0)
        self.assertEqual(result["revenue_after_ad_spend"], 175.0)

    def test_missing_columns_default_to_zero(self):
        result = analyze_csv(io.StringIO("views,clicks\n100,5\n"))
        self.assertEqual(result["views"], 100.0)
        self.assertEqual(result["revenue"], 0.0)

    def test_invalid_numeric_value_has_row_context(self):
        with self.assertRaisesRegex(ValueError, "CSV row 2"):
            analyze_csv(io.StringIO("views\nnot-a-number\n"))

    def test_negative_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Negative values"):
            analyze_csv(io.StringIO("views\n-1\n"))

    def test_empty_file_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "header row"):
            analyze_csv(io.StringIO(""))

    def test_unsupported_headers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one supported column"):
            analyze_csv(io.StringIO("date,title\n2026-01-01,Video\n"))


if __name__ == "__main__":
    unittest.main()
