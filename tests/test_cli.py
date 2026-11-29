import contextlib
import io
import json
import os
import tempfile
import unittest

from creator_metrics.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.temp.name, "input.csv")
        with open(self.csv_path, "w", encoding="utf-8") as handle:
            handle.write("platform,views,clicks,purchases,revenue\nTikTok,100,10,2,20\nInstagram,50,5,1,10\n")

    def tearDown(self):
        self.temp.cleanup()

    def test_text_report(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["report", self.csv_path])
        self.assertEqual(code, 0)
        self.assertIn("CREATOR METRICS REPORT", output.getvalue())
        self.assertIn("Click-through rate", output.getvalue())

    def test_json_report_and_grouping(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["report", self.csv_path, "--group-by", "platform", "--format", "json", "--currency", "eur"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["currency"], "EUR")
        self.assertEqual(len(result["groups"]), 2)

    def test_csv_report(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["report", self.csv_path, "--format", "csv", "--group-by", "platform"])
        self.assertEqual(code, 0)
        self.assertIn("scope,rows_processed,currency,platform", output.getvalue())
        self.assertIn("TikTok", output.getvalue())

    def test_output_file_is_created(self):
        output_path = os.path.join(self.temp.name, "reports", "result.json")
        code = main(["report", self.csv_path, "--format", "json", "--output", output_path])
        self.assertEqual(code, 0)
        with open(output_path, encoding="utf-8") as handle:
            self.assertIn("totals", json.load(handle))

    def test_validate_command(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["validate", self.csv_path, "--group-by", "platform"])
        self.assertEqual(code, 0)
        self.assertIn("Valid CSV: 2 data rows", output.getvalue())

    def test_invalid_currency_is_rejected_by_parser(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main(["report", self.csv_path, "--currency", "US"])

    def test_missing_file_returns_error_code(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main(["report", os.path.join(self.temp.name, "missing.csv")])
        self.assertEqual(code, 2)
        self.assertIn("error:", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
