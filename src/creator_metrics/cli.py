"""Command-line interface for Creator Metrics."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from . import __version__
from .core import analyze_csv


def _currency_code(value: str) -> str:
    code = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", code):
        raise argparse.ArgumentTypeError("currency must be a three-letter code, e.g. USD or EUR")
    return code


def _flatten_groups(values: Optional[List[List[str]]]) -> List[str]:
    return [item for group in (values or []) for item in group]


def _report_rows(report: Dict[str, object], currency: str) -> List[Dict[str, object]]:
    totals = report["totals"]
    dimensions = list(report["group_by"])
    rows: List[Dict[str, object]] = []
    total_row: Dict[str, object] = {
        "scope": "total",
        "rows_processed": report["rows_processed"],
        "currency": currency,
    }
    for dimension in dimensions:
        total_row[dimension] = ""
    total_row.update(totals)
    rows.append(total_row)
    for group in report["groups"]:
        row = {
            "scope": "group",
            "rows_processed": group["rows_processed"],
            "currency": currency,
        }
        for dimension in dimensions:
            row[dimension] = group["dimensions"].get(dimension, "")
        row.update(group["metrics"])
        rows.append(row)
    return rows


def _render_csv(report: Dict[str, object], currency: str) -> str:
    rows = _report_rows(report, currency)
    fields = ["scope", "rows_processed", "currency"] + list(report["group_by"])
    fields += list(report["totals"])
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def _render_text(report: Dict[str, object], currency: str) -> str:
    metrics = report["totals"]
    money = ("revenue", "refund_amount", "ad_spend", "processing_fees", "net_revenue", "net_after_costs", "average_order_value", "revenue_per_1k_views", "revenue_per_click")
    lines = [
        "CREATOR METRICS REPORT",
        "Rows analyzed: {}".format(report["rows_processed"]),
        "Currency: {} (no currency conversion performed)".format(currency),
        "",
        "VOLUME",
        "  Views:      {:,}".format(metrics["views"]),
        "  Clicks:     {:,}".format(metrics["clicks"]),
        "  Purchases:  {:,}".format(metrics["purchases"]),
        "  Refunds:    {:,}".format(metrics["refunds"]),
        "  Disputes:   {:,}".format(metrics["disputes"]),
        "",
        "PERFORMANCE",
        "  Click-through rate:       {:.4f}%".format(metrics["click_through_rate"]),
        "  Click-to-purchase rate:    {:.4f}%".format(metrics["click_to_purchase_rate"]),
        "  Refund rate:               {:.4f}%".format(metrics["refund_rate"]),
        "  Dispute rate:              {:.4f}%".format(metrics["dispute_rate"]),
        "  Return on ad spend (ROAS): {:.4f}x".format(metrics["return_on_ad_spend"]),
        "",
        "FINANCIALS ({})".format(currency),
    ]
    labels = {
        "revenue": "Gross revenue",
        "refund_amount": "Refunded amount",
        "ad_spend": "Ad spend",
        "processing_fees": "Processing fees",
        "net_revenue": "Net revenue",
        "net_after_costs": "Net after costs",
        "average_order_value": "Average order value",
        "revenue_per_1k_views": "Revenue per 1k views",
        "revenue_per_click": "Revenue per click",
    }
    for field in money:
        lines.append("  {:24} {:>12,.2f}".format(labels[field] + ":", metrics[field]))

    if report["groups"]:
        lines += ["", "GROUP BREAKDOWN ({})".format(", ".join(report["group_by"]))]
        for group in report["groups"]:
            label = " / ".join("{}={}".format(key, value) for key, value in group["dimensions"].items())
            gm = group["metrics"]
            lines.append("  {} | {} rows | revenue {} {} | purchases {}".format(
                label, group["rows_processed"], currency, "{:.2f}".format(gm["revenue"]), gm["purchases"]
            ))
    return "\n".join(lines) + "\n"


def _read_input(path: str):
    if path == "-":
        return sys.stdin
    return open(path, "r", encoding="utf-8-sig", newline="")


def _write_output(content: str, path: Optional[str]) -> None:
    if not path or path == "-":
        sys.stdout.write(content)
        return
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="creator-metrics",
        description="Validate and analyze creator, campaign, and digital-product CSV exports.",
        epilog="Example: creator-metrics report examples/sample.csv --group-by platform --format text",
    )
    parser.add_argument("--version", action="version", version="%(prog)s {}".format(__version__))
    subparsers = parser.add_subparsers(dest="command", required=True)

    report = subparsers.add_parser("report", help="Build a performance report from a CSV file")
    report.add_argument("input", help="CSV path, or '-' to read standard input")
    report.add_argument("--group-by", action="append", nargs="+", metavar="COLUMN",
                        help="Group results by one or more CSV columns; may be repeated")
    report.add_argument("--format", choices=("text", "json", "csv"), default="text",
                        help="Report format (default: text)")
    report.add_argument("--currency", type=_currency_code, default="USD",
                        help="Three-letter currency label; no conversion is performed (default: USD)")
    report.add_argument("--delimiter", default=",", help="One-character CSV delimiter (default: comma)")
    report.add_argument("--output", help="Write report to a file instead of standard output")

    validate = subparsers.add_parser("validate", help="Validate CSV structure and metric values")
    validate.add_argument("input", help="CSV path, or '-' to read standard input")
    validate.add_argument("--group-by", action="append", nargs="+", metavar="COLUMN",
                          help="Also validate the requested grouping columns")
    validate.add_argument("--delimiter", default=",", help="One-character CSV delimiter (default: comma)")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    group_by = _flatten_groups(getattr(args, "group_by", None))

    try:
        source = _read_input(args.input)
        try:
            report = analyze_csv(source, group_by=group_by, delimiter=args.delimiter)
        finally:
            if source is not sys.stdin:
                source.close()

        if args.command == "validate":
            print("Valid CSV: {} data rows; {} grouping column(s) checked.".format(
                report["rows_processed"], len(group_by)
            ))
            return 0

        currency = args.currency
        report_with_meta = dict(report)
        report_with_meta["currency"] = currency
        if args.format == "json":
            content = json.dumps(report_with_meta, indent=2, ensure_ascii=False, sort_keys=False) + "\n"
        elif args.format == "csv":
            content = _render_csv(report, currency)
        else:
            content = _render_text(report, currency)
        _write_output(content, args.output)
        return 0
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print("creator-metrics: error: {}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
