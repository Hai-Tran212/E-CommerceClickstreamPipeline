# Gold metric contract (Units 3.6–3.7)

Population: accepted, technically deduplicated sales lines in one completed Gold
release, with inclusive transaction date and optional source article ID filters.
The selected Silver release fixes source versions and transaction windows. Measures
use source price units; currency and revenue recognition are unverified. Source
prices remain DECIMAL(28,21), exact sums DECIMAL(38,21); ratios use Spark decimal
division and may be rounded to the engine's result scale. No float conversion is
used in production metrics or reconciliation.

| Name | Formula | Empty / zero policy | Meaning and limitations |
|---|---|---|---|
| Sales Value | SUM(sales_value) | Whole-population empty sum = 0 | Includes missing customer/article context; not audited revenue |
| Transaction Lines | COUNT(*) = SUM(transaction_count) | 0 | Not orders, units or payments |
| Known Purchasing Customers | COUNT(DISTINCT customer_key) excluding -1 | 0 | Snapshot-known customers only; distinct counts cannot be added across dates/channels |
| Average Value per Transaction Line | SUM(sales_value) / NULLIF(COUNT(*),0) | Empty = NULL; positive line count and zero value = 0 | Not AOV |
| Channel share | Channel Sales Value / selected all-channel Sales Value | Zero denominator = NULL; no population = no channel rows | Fraction, not percent; retain date/article filters, remove channel display filter from denominator |

Unknown customer sales contribute to Sales Value and Transaction Lines. Unknown
articles contribute to totals and the article breakdown's Unknown row. Grouped SQL
returns only observed groups; the date dimension can support an explicit visual
date scaffold later. An absent group does not produce a fabricated zero-sales row.

The independent five-line workbook expects Sales Value 60, lines 5, known customers
2 and average 12. Article values: 0001 = 40, 0002 = 5, Unknown = 15. Channel values:
1 = 40, 2 = 20; shares 2/3 and 1/3. Filtering to source article 0001 retains a
denominator of 40; displaying only channel 2 retains the all-channel denominator
60. Customer c999's value 20 is included even though it is excluded from the known
customer count. Separate source IDs tx001/tx002 both count despite equal fields.

## Query use

Checked-in [Spark SQL](../sql/gold/) contains summary, date, channel, article,
channel share and monthly ranking queries. `src.gold.metrics.query_metrics`
registers release-local temporary views and applies date/article selection once.
The function is sequential per Spark session because these view names are shared.
`load_gold` requires a completed phase3-v1 release and uses its pinned Delta versions.
When uploading modules to another runtime, include the `sql/gold` directory.

```powershell
uv run --extra silver python -m scripts.phase3.query_gold --completion data/phase3/gold/gold-fixture-001/completion.json --query summary
uv run --extra silver python -m scripts.phase3.query_gold --completion data/phase3/gold/gold-fixture-001/completion.json --query channel_share --start-date 2026-10-01 --end-date 2026-10-02 --channel-code 2
uv run --extra silver python -m scripts.phase3.query_gold --completion data/phase3/gold/gold-fixture-001/completion.json --query monthly_ranking --top-n 10 --ranking dense
```

The query CLI prints at most `--limit` rows (default 20, maximum 1000). A Linux
container can run the same modules using the mount setup in
[the phase architecture](phase3_architecture.md).

## Monthly article ranking

Aggregate Sales Value at calendar year/month/article grain, then rank within each
month. Known articles only are eligible; excluding Unknown here does not affect
other metrics. `DENSE_RANK` ranks distinct values, so Top N ranks can return more
than N rows. `ROW_NUMBER` gives exactly up to N articles using descending value,
then ascending article surrogate as a deterministic tie-breaker within a release.
Those surrogates follow sorted article business keys; keys may change on rebuild.
The query exposes both `sales_rank` and `row_position`; the wrapper applies the
chosen `dense` or `exact` filter after ranking.

Tie oracle: October article 1 has two lines 10+10, article 2 has 20, article 3 has
10. Dense ranks are 1,1,2; Top 1 rank includes articles 1 and 2, exactly 1 row picks
article 1. November article 3 with value 5 restarts at rank 1. Raw-line ranking
would incorrectly place the individual 20 line above article 1's combined value.
