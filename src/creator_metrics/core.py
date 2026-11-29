"""Core aggregation and metric calculations."""

from __future__ import annotations

import csv
from typing import Dict, Iterable, Mapping, TextIO

FIELDS = ("views", "clicks", "purchases", "revenue", "refunds", "disputes", "ad_spend")


def _number(value: object, field: str, row_number: int) -> float:
    text = "" if value is None else str(value).strip()
    if not text:
        return 0.0
    try:
        number = float(text.replace(",", ""))
    except ValueError as exc:
        raise ValueError(
            f"Invalid number for '{field}' on CSV row {row_number}: {text!r}"
        ) from exc
    if number < 0:
        raise ValueError(
            f"Negative values are not supported for '{field}' on CSV row {row_number}"
        )
    return number


def calculate_metrics(totals: Mapping[str, float]) -> Dict[str, float]:
    """Calculate rates and financial totals from aggregated input values."""
    values = {field: float(totals.get(field, 0.0)) for field in FIELDS}

    def percentage(numerator: float, denominator: float) -> float:
        return round((numerator / denominator) * 100, 4) if denominator else 0.0

    return {
        **values,
        "click_through_rate": percentage(values["clicks"], values["views"]),
        "click_to_purchase_rate": percentage(values["purchases"], values["clicks"]),
        "refund_rate": percentage(values["refunds"], values["purchases"]),
        "dispute_rate": percentage(values["disputes"], values["purchases"]),
        "revenue_after_ad_spend": round(values["revenue"] - values["ad_spend"], 2),
    }


def analyze_csv(file: TextIO) -> Dict[str, float]:
    """Read a CSV stream and return aggregated creator performance metrics.

    Missing supported columns are treated as zero. Unknown columns are ignored.
    The first row must contain column names.
    """
    reader = csv.DictReader(file)
    if not reader.fieldnames:
        raise ValueError("CSV file must include a header row")

    normalized_headers = {name.strip().lower() for name in reader.fieldnames if name}
    if not normalized_headers.intersection(FIELDS):
        raise ValueError(
            "CSV must include at least one supported column: " + ", ".join(FIELDS)
        )

    totals = {field: 0.0 for field in FIELDS}
    for row_number, row in enumerate(reader, start=2):
        for field in FIELDS:
            raw_value = None
            for key, value in row.items():
                if key and key.strip().lower() == field:
                    raw_value = value
                    break
            totals[field] += _number(raw_value, field, row_number)

    return calculate_metrics(totals)
