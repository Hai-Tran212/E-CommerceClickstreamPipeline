# Power BI validation and refresh evidence

Verified December 12, 2026 for the **synthetic `larger-001`** publication.
**100 of 100 SQL/DAX comparisons passed**, covering ten metrics under ten
filter contexts. All eighteen measures were inspected Ready. Four active
single-direction dimension-to-fact relationships were inspected; exported
dimension keys are unique/nonnull and cover every fact key.

Publication: `larger-001`, source `phase4-fixture-v1`, published
`2026-11-10T04:42:17.489394+00:00`; Gold completion checksum
`b4c8aac3842a014b26693970c41c3c13ca6ce885089129a3e0c83e8b04aec804`.
The five accepted lines total 40. This is a different fixture from the
five-line/value-60 workbook.

## Independent checks

[export_report.py](../scripts/phase5/export_report.py) loads the published,
checksum-verified and version-pinned Delta tables and evaluates Spark SQL.
[validate_power_bi.ps1](../scripts/phase5/validate_power_bi.ps1) evaluates DAX
against the actual running Power BI model using equivalent dimension filters.
These are independent implementations over the same saved population, not
Power BI measures compared with copies of themselves.

Counts match exactly. Before comparison, the report policy was fixed at absolute
tolerance `0.0001` for values/averages and `0.000001` for ratios. Spark decimal
division can round ratios such as 8/13 to its result scale. NULL/BLANK must match.
The fixture prices fit Power BI's four-place fixed decimal without loss.
Exact 21-place Silver/Gold controls remain separate and unchanged.

### Overall, with all slicers cleared

| Metric | Spark SQL | Power BI DAX | Status |
|---|---:|---:|---|
| transaction_lines | 5 | 5 | PASSED |
| sales_value | 40.000000000000000000000 | 40 | PASSED |
| known_customers | 2 | 2 | PASSED |
| average_line_value | 8.00000000000000000000000000000 | 8 | PASSED |
| unknown_article_lines | 1 | 1 | PASSED |
| unknown_article_rate | 0.2 | 0.2 | PASSED |
| channel_share | 1.000000000000000000 | 1 | PASSED |
| repeat_customers | 1 | 1 | PASSED |
| repeat_customer_rate | 0.5 | 0.5 | PASSED |
| unknown_customer_lines | 1 | 1 | PASSED |

### Selection and empty-population checks

| Context | Metric | Spark SQL | Power BI DAX | Status |
|---|---|---:|---:|---|
| Article 0007 | sales_value | 20.000000000000000000000 | 20 | PASSED |
| Article 0008 | sales_value | 13.000000000000000000000 | 13 | PASSED |
| Unknown article | unknown_article_rate | 1.0 | 1 | PASSED |
| Channel 1 | channel_share | 0.700000000000000000 | 0.7 | PASSED |
| Channel 2 | channel_share | 0.300000000000000000 | 0.3 | PASSED |
| One day | repeat_customers | 0 | 0 | PASSED |
| Empty | average_line_value | BLANK / NULL | BLANK / NULL | PASSED |
| Empty | unknown_article_rate | BLANK / NULL | BLANK / NULL | PASSED |
| Article 0008 / Channel 1 | channel_share | 0.615384615384615385 | 0.6153846153846154 | PASSED |

All ten contexts, their actual SQL, DAX filter expressions, differences and
tolerances are in [the machine-readable evidence](phase5_validation.json).
The contexts are overall; articles 0007/0008; Unknown article; each channel;
October 3; October 1 only; empty article selection; and article 0008/channel 1.
Date selections limit both repeat qualification and its known-customer denominator.
Channel share removes only channel-dimension filters from its denominator.

To rerun the checks after opening and refreshing the report, identify its local
model port (it changes with each Desktop session), then run:

```powershell
$report = Get-Process PBIDesktop |
    Where-Object MainWindowTitle -eq 'Ecommerce' |
    Select-Object -First 1
$engine = Get-CimInstance Win32_Process -Filter "name='msmdsrv.exe'" |
    Where-Object ParentProcessId -eq $report.Id |
    Select-Object -First 1
$modelPort = Get-NetTCPConnection -State Listen -OwningProcess $engine.ProcessId |
    Select-Object -ExpandProperty LocalPort -Unique
./scripts/phase5/validate_power_bi.ps1 -Port $modelPort
```

For this verification, the port is discovered from the report's own local
`msmdsrv` listener, not another Analysis Services process. Raw SQL/DAX exports
are retained under ignored `data/phase4/power_bi/larger-001/`.

## Traceable findings

The checked-in [six-line source fixture](../tests/fixtures/phase4/transactions.csv)
is versioned as `phase4-fixture-v1`, logical file `transactions.csv`. Row numbers
below are zero-based parsed data rows, excluding the header. Identity is generated
by [source_id](../scripts/phase0/source_identity.py).

**Sales:** channel 1 contains source rows 0, 1 and 5, worth 10 + 10 + 8 = 28;
28/40 is 70%. Article 0007 retains both equal-value occurrences from rows 0 and 1,
totalling 20. Their different IDs are `ffbf51e3f68214b673044b56b3fbf625f742a7370167f7efaa4361f32849863f` and `71dddaa8466296fa0adf11ef065cc9b940abc5e312220aa6311cef309b5abeb9`.
Customer c1 has accepted sales on October 1 and October 3 and qualifies for
repeat activity. Restricting to October 1 leaves two lines but zero customers
active on two dates.

**Quality:** source row 4 has price -5 and is quarantined as `NEGATIVE_PRICE`.
Its ID `70bc2d22e769fd0cdbf1bf14c8dd2c331ab0374f3dc0dfe938778fee290c0829` is absent from the five-row Gold fact. Source row 3,
ID `e11f44a9139ae56ad460fc8b5a2b5ee00a5c2401800c629d6012a8d144a7582b`, retains value 7 with Unknown article (`article_key=-1`).
Source row 5, ID `91e569169778394fe744bd54e40cefce3a2d475f41a567b44e66feddacf39594`, retains value 8 with Unknown customer
(`customer_key=-1`). Quarantine is 1/6 distinct events (16.7% displayed);
Unknown article and customer exposure are each 1/5 accepted lines (20%).
One of three inspected catalog records lacks optional description (33.3%);
that warning does not reject its otherwise valid sales.

## Refresh, saved size, and freshness

| Measurement | Observed result |
|---|---|
| Connection | Import from seven bounded local CSV exports |
| Desktop version | 2.160.1233.0, 64 bit |
| Refresh action started UTC | 2026-12-12T07:01:23.683371+00:00 |
| Latest table import completion UTC | 2026-12-12T07:01:57.633333+00:00 |
| Time to last table import | 33.95 seconds |
| Completion check | All seven partitions Ready, empty error messages; actual DAX returns five fact rows |
| Imported rows | Fact 5; dates 4; articles 4; customers 4; channels 3; audit 1; reasons 1 |
| Saved PBIX artifact bytes | 122415 |
| In-memory model bytes | Not measured |
| Freshness target | 24-hour publication age, a lab assumption |
| Target met? | No: historical publication is correctly labelled STALE |

The refresh duration is one local measurement from the Desktop action to the last
table's import timestamp, not a throughput benchmark or a prediction for real
data. The publication remains historical after refresh. Audit age is evaluated
when the exporter creates its snapshot; rerun export before refresh to update it.

## Failed-attempt publication behavior

The isolated `blocked-arrival-demo` acquires real SQL/API fixture inputs, then
fails at `input_gate`: three catalog articles observed versus four deliberately
expected. Silver/Gold/publication stay blocked. Its copied trusted pointer is
byte-for-byte unchanged and still selects `larger-001`, five lines/value 40.
The main lab's state is untouched.

Power BI was refreshed with that failed-attempt audit and the unchanged published
Gold. The audit page displays `FAILED`, `input_gate`, blocked `YES`, and the
controlled-experiment scope. Sales still match the trusted publication. This is
an executed failure experiment, not a mocked label or a production incident.

## Visual review and delivered artifacts

Both native report pages were inspected for data, labels, legibility and scope.
The daily chart uses categorical dates and straight line segments, with the
empty Unknown date excluded from that visual. Its sales population is unchanged.
Publication-wide audit is independent of sales slicers.

- [Completed PBIX](../reports/phase5/Ecommerce.pbix)
- [Editable PBIP](../reports/phase5/Ecommerce.pbip)
- [Sales page preview](../reports/phase5/previews/sales.png)
- [Audit page preview](../reports/phase5/previews/audit.png)
- [Open/refresh/reproduction guide](phase5_reporting.md)

No full-dataset report, live H&M integration, production deployment, currency,
orders or AOV is claimed. This closes the [Phase 5 gate](phase5_gate.md) for the
local synthetic scope.
