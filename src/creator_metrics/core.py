"""CSV parsing, validation, aggregation, and metric calculations.

The module intentionally uses only the Python standard library. Monetary values
are aggregated with Decimal to avoid binary floating-point accumulation errors.
"""

from __future__ import annotations

import csv
import re
from collections import OrderedDict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Dict, List, Mapping, Sequence, TextIO, Tuple

COUNT_FIELDS = ("views", "clicks", "purchases", "refunds", "disputes")
MONEY_FIELDS = ("revenue", "refund_amount", "ad_spend", "processing_fees")
NUMERIC_FIELDS = COUNT_FIELDS + MONEY_FIELDS

ALIASES = {
    "views": {"views", "impressions", "video_views"},
    "clicks": {"clicks", "link_clicks", "link_click"},
    "purchases": {"purchases", "sales", "orders", "conversions"},
    "revenue": {"revenue", "gross_revenue", "sales_revenue"},
    "refunds": {"refunds", "refund_count", "refunds_count", "refunded_orders"},
    "refund_amount": {"refund_amount", "refunded_revenue", "refunds_amount"},
    "disputes": {"disputes", "disputes_count", "chargebacks"},
    "ad_spend": {"ad_spend", "spend", "advertising_spend"},
    "processing_fees": {"processing_fees", "payment_fees", "fees"},
}

_ZERO = Decimal("0")
_CENT = Decimal("0.01")
_RATE = Decimal("0.0001")


def normalize_header(value: str) -> str:
    """Normalize a column label for case- and spacing-insensitive matching."""
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _as_decimal(value: object, field: str) -> Decimal:
    if value is None or str(value).strip() == "":
        return _ZERO
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Invalid number for column {!r}: {!r}".format(field, value)) from exc
    if not number.is_finite():
        raise ValueError("Column {!r} must contain a finite number".format(field))
    if number < 0:
        raise ValueError("Negative values are not supported for column {!r}".format(field))
    return number


def _as_count(value: object, field: str, row_number: int) -> Decimal:
    try:
        number = _as_decimal(value, field)
    except ValueError as exc:
        raise ValueError("{} on CSV row {}".format(exc, row_number)) from exc
    if number != number.to_integral_value():
        raise ValueError(
            "Column {!r} must be a whole number on CSV row {}".format(field, row_number)
        )
    return number


def _round(value: Decimal, quantum: Decimal) -> float:
    return float(value.quantize(quantum, rounding=ROUND_HALF_UP))


def _ratio(numerator: Decimal, denominator: Decimal, multiplier: Decimal = Decimal("100")) -> float:
    if denominator == 0:
        return 0.0
    return _round((numerator / denominator) * multiplier, _RATE)


def _empty_totals() -> Dict[str, Decimal]:
    return {field: _ZERO for field in NUMERIC_FIELDS}


def calculate_metrics(totals: Mapping[str, object]) -> Dict[str, float]:
    """Calculate derived performance metrics from aggregated raw totals.

    Rates are percentages (for example, 2.5 means 2.5%). ROAS is a ratio
    (for example, 3.2 means 3.2x). A zero denominator always produces 0.0.
    """
    values: Dict[str, Decimal] = {}
    for field in NUMERIC_FIELDS:
        number = _as_decimal(totals.get(field, 0), field)
        if field in COUNT_FIELDS and number != number.to_integral_value():
            raise ValueError("Metric {!r} must be a whole number".format(field))
        values[field] = number

    net_revenue = values["revenue"] - values["refund_amount"]
    net_after_costs = net_revenue - values["ad_spend"] - values["processing_fees"]

    result: Dict[str, float] = {}
    for field in COUNT_FIELDS:
        result[field] = int(values[field])
    for field in MONEY_FIELDS:
        result[field] = _round(values[field], _CENT)

    result.update({
        "click_through_rate": _ratio(values["clicks"], values["views"]),
        "click_to_purchase_rate": _ratio(values["purchases"], values["clicks"]),
        "refund_rate": _ratio(values["refunds"], values["purchases"]),
        "dispute_rate": _ratio(values["disputes"], values["purchases"]),
        "average_order_value": _ratio(values["revenue"], values["purchases"], Decimal("1")),
        "revenue_per_1k_views": _ratio(values["revenue"], values["views"], Decimal("1000")),
        "revenue_per_click": _ratio(values["revenue"], values["clicks"], Decimal("1")),
        "return_on_ad_spend": _ratio(values["revenue"], values["ad_spend"], Decimal("1")),
        "net_revenue": _round(net_revenue, _CENT),
        "net_after_costs": _round(net_after_costs, _CENT),
    })
    return result


def _resolve_metric_columns(headers: Sequence[str]) -> Dict[str, str]:
    normalized = [(header, normalize_header(header)) for header in headers]
    resolved: Dict[str, str] = {}
    for field, aliases in ALIASES.items():
        matches = [original for original, key in normalized if key in aliases]
        if len(matches) > 1:
            raise ValueError(
                "Ambiguous columns for {!r}: {}. Keep only one alias for each metric.".format(
                    field, ", ".join(matches)
                )
            )
        if matches:
            resolved[field] = matches[0]
    if not resolved:
        supported = sorted(set().union(*ALIASES.values()))
        raise ValueError(
            "CSV must include at least one supported metric column. Supported names: {}".format(
                ", ".join(supported)
            )
        )
    return resolved


def analyze_csv(
    file: TextIO,
    group_by: Sequence[str] = (),
    delimiter: str = ",",
) -> Dict[str, object]:
    """Validate and aggregate a CSV stream.

    Each non-empty row is one reporting unit, such as a video, campaign, or day.
    Missing metric columns and blank metric cells count as zero. Unknown columns
    are preserved for grouping but otherwise ignored. Group values retain their
    original spelling and are returned in first-seen order.
    """
    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError("Delimiter must be exactly one character")

    try:
        reader = csv.DictReader(file, delimiter=delimiter)
        headers = reader.fieldnames
        if not headers:
            raise ValueError("CSV file must include a header row")
        if any(header is None or not header.strip() for header in headers):
            raise ValueError("CSV contains an empty column name")
        normalized_headers = [normalize_header(header) for header in headers]
        if len(set(normalized_headers)) != len(normalized_headers):
            raise ValueError("CSV contains duplicate column names after normalization")

        columns = _resolve_metric_columns(headers)
        header_lookup = {normalize_header(header): header for header in headers}
        groups_requested: List[str] = []
        for requested in group_by:
            key = normalize_header(requested)
            if not key:
                raise ValueError("Group-by column names cannot be blank")
            if key not in header_lookup:
                raise ValueError("Group-by column {!r} was not found in the CSV".format(requested))
            if key in groups_requested:
                raise ValueError("Group-by column {!r} was specified more than once".format(requested))
            groups_requested.append(key)

        totals = _empty_totals()
        group_totals: "OrderedDict[Tuple[str, ...], Dict[str, object]]" = OrderedDict()
        rows_processed = 0

        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError("Too many values on CSV row {}".format(row_number))
            if not any(value is not None and str(value).strip() for value in row.values()):
                continue
            row_values: Dict[str, Decimal] = {}
            for field in NUMERIC_FIELDS:
                source_column = columns.get(field)
                raw_value = row.get(source_column) if source_column else None
                if field in COUNT_FIELDS:
                    row_values[field] = _as_count(raw_value, field, row_number)
                else:
                    try:
                        row_values[field] = _as_decimal(raw_value, field)
                    except ValueError as exc:
                        raise ValueError("{} on CSV row {}".format(exc, row_number)) from exc
            for field, number in row_values.items():
                totals[field] += number

            if groups_requested:
                key = tuple(
                    (row.get(header_lookup[group]) or "").strip() or "(blank)"
                    for group in groups_requested
                )
                if key not in group_totals:
                    group_totals[key] = {"rows_processed": 0, "totals": _empty_totals()}
                group_entry = group_totals[key]
                group_entry["rows_processed"] = int(group_entry["rows_processed"]) + 1
                group_raw = group_entry["totals"]
                for field, number in row_values.items():
                    group_raw[field] += number
            rows_processed += 1

    except csv.Error as exc:
        raise ValueError("Could not parse CSV: {}".format(exc)) from exc

    if rows_processed == 0:
        raise ValueError("CSV contains a header but no non-empty data rows")

    groups = []
    for key, entry in group_totals.items():
        dimensions = {groups_requested[index]: key[index] for index in range(len(key))}
        groups.append({
            "dimensions": dimensions,
            "rows_processed": entry["rows_processed"],
            "metrics": calculate_metrics(entry["totals"]),
        })

    return {
        "rows_processed": rows_processed,
        "group_by": groups_requested,
        "totals": calculate_metrics(totals),
        "groups": groups,
    }
