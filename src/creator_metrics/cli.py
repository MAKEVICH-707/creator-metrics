"""Command-line interface for Creator Metrics."""

import argparse
import csv
import json
import sys

from .core import analyze_csv


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="creator-metrics",
        description="Summarize creator performance metrics from a CSV file.",
    )
    parser.add_argument("file", help="Path to a CSV file, or '-' to read standard input")
    parser.add_argument(
        "--format", choices=("json", "csv"), default="json",
        help="Output format (default: json)",
    )
    args = parser.parse_args()

    try:
        if args.file == "-":
            metrics = analyze_csv(sys.stdin)
        else:
            with open(args.file, encoding="utf-8-sig", newline="") as source:
                metrics = analyze_csv(source)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"creator-metrics: error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(metrics, indent=2, sort_keys=True))
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(metrics))
        writer.writeheader()
        writer.writerow(metrics)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
