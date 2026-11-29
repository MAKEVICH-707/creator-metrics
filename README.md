# Creator Metrics

A small, dependency-free Python toolkit for turning creator campaign and storefront CSV exports into useful performance metrics.

Creator Metrics is an early-stage open-source utility. It currently supports CSV aggregation for views, clicks, purchases, revenue, refunds, disputes, and ad spend. It does not connect to social platforms or payment providers.

## Features

- Import a CSV file with a header row
- Aggregate common creator and digital-product metrics
- Calculate click-through, click-to-purchase, refund, and dispute rates
- Calculate gross revenue, ad spend, and revenue after ad spend
- Export a JSON or CSV summary from the command line
- Python API with no third-party runtime dependencies

## Install

Requires Python 3.9 or newer.

```bash
python -m pip install .
```

## Input format

The CSV file must have a header row. Supported columns are:

| Column | Meaning | Default |
| --- | --- | ---: |
| `views` | Impressions or video views | 0 |
| `clicks` | Link or landing-page clicks | 0 |
| `purchases` | Completed purchases | 0 |
| `revenue` | Gross revenue in a single currency | 0 |
| `refunds` | Refunded orders | 0 |
| `disputes` | Payment disputes or chargebacks | 0 |
| `ad_spend` | Advertising spend in the same currency | 0 |

Each row represents one reporting unit (for example, one video, campaign, or day). Numeric values are summed across rows. Use one currency per input file.

## Example

```csv
date,views,clicks,purchases,revenue,refunds,disputes,ad_spend
2026-01-01,10000,250,12,179.88,1,0,30
2026-01-02,8000,180,8,119.92,0,1,25
```

Run:

```bash
creator-metrics report.csv
creator-metrics report.csv --format csv
```

Or use the library:

```python
from creator_metrics import analyze_csv

with open("report.csv", encoding="utf-8", newline="") as file:
    metrics = analyze_csv(file)

print(metrics["revenue"])
print(metrics["click_through_rate"])
```

## Metric definitions

- **Click-through rate (CTR):** clicks / views × 100
- **Click-to-purchase rate:** purchases / clicks × 100
- **Refund rate:** refunds / purchases × 100
- **Dispute rate:** disputes / purchases × 100
- **Revenue after ad spend:** revenue − ad spend

A rate is returned as `0.0` when its denominator is zero. Rates are percentages, not fractions.

## Development

```bash
python -m unittest discover -s tests -v
```

## Limitations

- The tool expects consistent column names and numeric values.
- Revenue and ad spend must use the same currency.
- It reports arithmetic totals; it does not attribute conversions or deduplicate events.
- It is not affiliated with TikTok, Instagram, YouTube, Gumroad, or any payment processor.

## License

MIT. See [LICENSE](LICENSE).
