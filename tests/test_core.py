import io
import unittest

from creator_metrics import analyze_csv, calculate_metrics


class CalculateMetricsTests(unittest.TestCase):
    def test_rates_and_financial_totals(self):
        result = calculate_metrics({
            "views": 1000, "clicks": 100, "purchases": 10,
            "revenue": "150.00", "refunds": 1, "refund_amount": "10.00",
            "disputes": 1, "ad_spend": "40.00", "processing_fees": "5.00",
        })
        self.assertEqual(result["click_through_rate"], 10.0)
        self.assertEqual(result["click_to_purchase_rate"], 10.0)
        self.assertEqual(result["refund_rate"], 10.0)
        self.assertEqual(result["dispute_rate"], 10.0)
        self.assertEqual(result["average_order_value"], 15.0)
        self.assertEqual(result["return_on_ad_spend"], 3.75)
        self.assertEqual(result["net_revenue"], 140.0)
        self.assertEqual(result["net_after_costs"], 95.0)

    def test_zero_denominators_return_zero(self):
        result = calculate_metrics({})
        for field in ("click_through_rate", "click_to_purchase_rate", "refund_rate",
                      "dispute_rate", "average_order_value", "return_on_ad_spend"):
            self.assertEqual(result[field], 0.0)

    def test_rounding_uses_decimal_half_up(self):
        result = calculate_metrics({"revenue": "10.125"})
        self.assertEqual(result["revenue"], 10.13)

    def test_negative_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Negative values"):
            calculate_metrics({"revenue": -1})

    def test_counts_must_be_whole_numbers(self):
        with self.assertRaisesRegex(ValueError, "whole number"):
            calculate_metrics({"views": 1.5})


class AnalyzeCsvTests(unittest.TestCase):
    def test_aggregates_rows_and_aliases(self):
        source = io.StringIO(
            "date,impressions,link_clicks,orders,gross_revenue,refund_count,refund_amount,chargebacks,spend,fees\n"
            "2026-01-01,1000,100,10,150,1,10,0,40,5\n"
            "2026-01-02,500,50,5,75,0,0,1,10,2\n"
        )
        result = analyze_csv(source)
        self.assertEqual(result["rows_processed"], 2)
        self.assertEqual(result["totals"]["views"], 1500)
        self.assertEqual(result["totals"]["purchases"], 15)
        self.assertEqual(result["totals"]["revenue"], 225.0)
        self.assertEqual(result["totals"]["refund_amount"], 10.0)
        self.assertEqual(result["totals"]["net_after_costs"], 158.0)

    def test_group_by_multiple_columns(self):
        source = io.StringIO(
            "platform,campaign,views,clicks,purchases,revenue\n"
            "TikTok,A,100,10,2,20\n"
            "TikTok,B,200,20,3,30\n"
            "Instagram,A,50,5,1,10\n"
        )
        result = analyze_csv(source, group_by=("platform", "campaign"))
        self.assertEqual(len(result["groups"]), 3)
        self.assertEqual(result["groups"][0]["dimensions"], {"platform": "TikTok", "campaign": "A"})
        self.assertEqual(result["groups"][0]["metrics"]["revenue"], 20.0)

    def test_group_by_is_case_insensitive_and_blank_is_visible(self):
        result = analyze_csv(io.StringIO("Platform,views\nTikTok,10\n,20\n"), group_by=("platform",))
        self.assertEqual(result["groups"][1]["dimensions"]["platform"], "(blank)")

    def test_header_alias_and_case_normalization(self):
        result = analyze_csv(io.StringIO("Video Views,Link Clicks\n100,5\n"))
        self.assertEqual(result["totals"]["views"], 100)
        self.assertEqual(result["totals"]["clicks"], 5)

    def test_missing_columns_and_blank_cells_default_to_zero(self):
        result = analyze_csv(io.StringIO("views,clicks\n100,\n"))
        self.assertEqual(result["totals"]["views"], 100)
        self.assertEqual(result["totals"]["revenue"], 0.0)

    def test_empty_file_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "header row"):
            analyze_csv(io.StringIO(""))

    def test_header_without_rows_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "no non-empty data rows"):
            analyze_csv(io.StringIO("views,clicks\n"))

    def test_unsupported_headers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one supported metric"):
            analyze_csv(io.StringIO("date,title\n2026-01-01,Video\n"))

    def test_invalid_numeric_value_has_row_context(self):
        with self.assertRaisesRegex(ValueError, "CSV row 2"):
            analyze_csv(io.StringIO("views\nnot-a-number\n"))

    def test_non_finite_numeric_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "finite number"):
            analyze_csv(io.StringIO("revenue\nNaN\n"))

    def test_negative_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Negative values"):
            analyze_csv(io.StringIO("views\n-1\n"))

    def test_fractional_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "whole number"):
            analyze_csv(io.StringIO("views\n1.2\n"))

    def test_group_by_missing_column_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "was not found"):
            analyze_csv(io.StringIO("views\n10\n"), group_by=("platform",))

    def test_duplicate_headers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate column"):
            analyze_csv(io.StringIO("views,Views\n10,10\n"))

    def test_ambiguous_aliases_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous columns"):
            analyze_csv(io.StringIO("views,impressions\n10,10\n"))

    def test_extra_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Too many values"):
            analyze_csv(io.StringIO("views,clicks\n10,2,extra\n"))

    def test_blank_lines_are_ignored(self):
        result = analyze_csv(io.StringIO("views\n10\n\n20\n"))
        self.assertEqual(result["rows_processed"], 2)
        self.assertEqual(result["totals"]["views"], 30)

    def test_delimiter_must_be_single_character(self):
        with self.assertRaisesRegex(ValueError, "exactly one character"):
            analyze_csv(io.StringIO("views;clicks\n10;2\n"), delimiter=";;")

    def test_semicolon_delimiter(self):
        result = analyze_csv(io.StringIO("views;clicks\n10;2\n"), delimiter=";")
        self.assertEqual(result["totals"]["clicks"], 2)


if __name__ == "__main__":
    unittest.main()
