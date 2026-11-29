# Creator Metrics

**A local-first CSV analytics tool for creators, marketers, and digital-product sellers.** Turn platform, campaign, and storefront exports into a consistent performance report — without spreadsheets, external services, API keys, or third-party Python dependencies.

[![Tests](https://github.com/MAKEVICH-707/creator-metrics/actions/workflows/tests.yml/badge.svg)](https://github.com/MAKEVICH-707/creator-metrics/actions/workflows/tests.yml)

## What it does

- Reads CSV exports from your own workflow and combines supported metric columns.
- Calculates click-through rate, click-to-purchase rate, refund rate, dispute rate, average order value, revenue per 1,000 views, revenue per click, and return on ad spend (ROAS).
- Calculates net revenue after refunds and net results after ad spend and processing fees.
- Breaks results down by any column in the source file, including platform, campaign, content type, product, or date.
- Validates input before generating a report and explains malformed or ambiguous data.
- Prints readable terminal reports or exports JSON/CSV files.
- Runs locally. Your CSV data is not uploaded anywhere by this tool.

## Requirements

- Python 3.9 or newer
- No third-party runtime dependencies

## Install

From the repository directory:

```bash
python -m pip install .
```

Check the installation:

```bash
creator-metrics --version
creator-metrics --help
```

## Quick start

The repository includes a sample export at `examples/sample.csv`.

```bash
creator-metrics report examples/sample.csv
creator-metrics report examples/sample.csv --group-by platform
creator-metrics report examples/sample.csv --group-by platform campaign --format text
creator-metrics report examples/sample.csv --group-by platform --format json --output reports/platforms.json
creator-metrics report examples/sample.csv --group-by platform --format csv --output reports/platforms.csv
creator-metrics validate examples/sample.csv --group-by platform campaign
```

You can also pipe data into the program:

```bash
cat examples/sample.csv | creator-metrics report - --format json
```

Use `--delimiter ';'` for semicolon-separated files. Use `--currency EUR` to label monetary output in another currency. **The currency option is only a label; it does not perform exchange-rate conversion.**

## Input columns

Each data row represents one reporting unit, such as one video, campaign, product, or day. Column matching is case-insensitive and accepts common aliases.

| Metric | Preferred column | Accepted aliases | Type |
| --- | --- | --- | --- |
| Views / impressions | `views` | `impressions`, `video_views` | Whole number |
| Clicks | `clicks` | `link_clicks`, `link_click` | Whole number |
| Purchases | `purchases` | `sales`, `orders`, `conversions` | Whole number |
| Gross revenue | `revenue` | `gross_revenue`, `sales_revenue` | Amount |
| Refund count | `refunds` | `refund_count`, `refunds_count`, `refunded_orders` | Whole number |
| Refunded amount | `refund_amount` | `refunded_revenue`, `refunds_amount` | Amount |
| Disputes / chargebacks | `disputes` | `disputes_count`, `chargebacks` | Whole number |
| Ad spend | `ad_spend` | `spend`, `advertising_spend` | Amount |
| Processing fees | `processing_fees` | `payment_fees`, `fees` | Amount |

At least one supported metric column is required. Other columns are allowed and can be used with `--group-by`. Missing metric columns and blank metric cells are treated as zero. Use plain numeric values with a period for decimals (for example, `129.95`), not currency symbols. Do not mix currencies in one input file.

If a file includes two aliases for the same metric (for example, both `views` and `impressions`), the tool stops and asks you to remove the ambiguity rather than silently choosing one.

## Metric definitions

| Metric | Formula |
| --- | --- |
| Click-through rate | clicks / views × 100 |
| Click-to-purchase rate | purchases / clicks × 100 |
| Refund rate | refund count / purchases × 100 |
| Dispute rate | disputes / purchases × 100 |
| Average order value | gross revenue / purchases |
| Revenue per 1,000 views | gross revenue / views × 1,000 |
| Revenue per click | gross revenue / clicks |
| ROAS | gross revenue / ad spend |
| Net revenue | gross revenue − refunded amount |
| Net after costs | net revenue − ad spend − processing fees |

Rates are percentages (for example, `2.5` means 2.5%). ROAS is a multiple (for example, `3.2` means 3.2x). A metric with a zero denominator returns `0.0`. All rows are aggregated before rates are calculated; the tool does not average row-level percentages.

## Python API

```python
from creator_metrics import analyze_csv

with open("examples/sample.csv", encoding="utf-8-sig", newline="") as source:
    report = analyze_csv(source, group_by=("platform", "campaign"))

print(report["totals"]["click_through_rate"])
for group in report["groups"]:
    print(group["dimensions"], group["metrics"]["revenue"])
```

`analyze_csv()` returns `rows_processed`, `group_by`, `totals`, and `groups`. The `calculate_metrics()` function is also available for applications that already have aggregated totals.

## Privacy and limitations

- Data is processed locally; no network connection or platform login is used.
- Creator Metrics does not connect to TikTok, Instagram, YouTube, Gumroad, Stripe, or other platforms. Export your data from those services and prepare a CSV using the supported column names.
- Metric names and definitions differ between providers. Check that your source data uses comparable definitions before combining exports.
- Revenue, refunded amount, ad spend, and fees must all use the same currency. No tax, attribution, cohort, exchange-rate, or profit-accounting logic is inferred.
- The tool does not deduplicate transactions or attribute conversions across channels.
- Refund and dispute rates use the counts supplied in the CSV and the total purchase count in the same report period. They are descriptive ratios, not cohort-adjusted rates.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m creator_metrics report examples/sample.csv --group-by platform
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines and [docs/INPUT_SCHEMA.md](docs/INPUT_SCHEMA.md) for the data contract.

## Project status

Version 1.0.0 provides a stable first release of the local CSV reporting workflow. It is intentionally small and dependency-free. Contributions that add tested import adapters, clearer reporting, and additional documented metrics are welcome.

## License

MIT. See [LICENSE](LICENSE).
