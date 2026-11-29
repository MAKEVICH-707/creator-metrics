# CSV input schema

Creator Metrics accepts a UTF-8 CSV file with one header row and at least one non-empty data row.

## Rules

1. Use a comma delimiter by default, or pass a one-character custom delimiter with `--delimiter`.
2. Include at least one supported metric column from the table in the README.
3. Counts (`views`, `clicks`, `purchases`, `refunds`, `disputes`) must be non-negative whole numbers.
4. Amounts (`revenue`, `refund_amount`, `ad_spend`, `processing_fees`) must be finite, non-negative numeric values. Use `.` as the decimal separator.
5. Do not include currency symbols or thousands separators in numeric cells.
6. Do not include two aliases for the same metric in one file.
7. Additional descriptive columns are permitted. These can be used for grouping with `--group-by`.
8. Blank metric cells are treated as zero. Empty rows are ignored.
9. If the report includes money, all money columns must use the same currency.

## Recommended structure

```csv
date,platform,campaign,views,clicks,purchases,revenue,refunds,refund_amount,disputes,ad_spend,processing_fees
2026-01-01,TikTok,Example Campaign,10000,250,12,179.88,1,14.99,0,30.00,5.40
```

## Output shape

JSON output includes `rows_processed`, `group_by`, `totals`, and `groups`. CLI JSON output also contains the user-provided `currency` label; no conversion is performed.

All calculated rates are percentages. ROAS is a multiple. Currency amounts are rounded to two decimal places; rates and ratios are rounded to four decimal places.
