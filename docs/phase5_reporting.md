# Phase 5: Power BI reporting

Open [the completed report](../reports/phase5/Ecommerce.pbix), or open
[the editable project](../reports/phase5/Ecommerce.pbip). Both represent the
synthetic `phase4-fixture-v1` / `larger-001` publication: five accepted sales
lines with exact Gold Sales Value 40. This is separate from the five-line,
value-60 workbook and the 1,000-line real H&M sample.

## Report pages

1. **Sales and Channel Performance:** five cards, date/channel/article slicers,
   daily Sales Value, channel values/shares, and known-product dense ranking.
   Repeat activity means a known customer active on at least two distinct dates
   inside the selected period and other selections. Two same-day lines alone do
   not qualify. Product ranking includes known products with selected sales;
   ties share a rank and no Top-N truncation is applied.
2. **Data Quality and Pipeline Audit:** trusted publication and replay window,
   quarantine, Unknown exposure, optional-description completeness, latest
   controlled attempt, rejection-reason occurrences, and reconciliation.
   Publication-wide audit tables are deliberately disconnected from sales
   dimensions. Their denominators are labelled and do not change with sales
   slicers.

The four active relationships run from unique dimension keys to the fact, with
single-direction filtering. Keep source IDs as text and Unknown surrogate `-1`.
Both report pages are native, editable Power BI visuals.

## Open and refresh

Power BI Desktop is required. The tested version is 2.160.1233.0 (64 bit).

The PBIX includes the small synthetic imported data snapshot. To refresh it or
the PBIP on another machine:

1. Generate the CSV exports below from a completed fixture publication.
2. In Power BI, choose **Transform data > Edit parameters** and set
   `ReportDataRoot` to the absolute directory containing all seven CSVs.
3. Apply the parameter, then choose **Home > Refresh** and wait for completion.
4. With slicers cleared, check Sales Value 40, lines 5, known customers 2,
   average line value 8, and customers active on 2+ dates 1. Channel shares are
   70% and 30%; Unknown article/customer rates are both 20%.
5. Save. A report refresh reloads the CSV snapshot; rerun the exporter to acquire
   a new publication or update audit age. Refreshing old data does not make its
   source coverage current.

This is Import mode. No live connector or recurring report refresh is claimed.
In-memory model size was not measured; PBIX bytes are saved artifact size only.
The measured local refresh and artifact size are in [the validation record](power_bi_validation.md).

## Regenerate the exports

Working directory: the repository/application root containing `docker-compose.yaml`.
Start Docker Desktop. Complete the [Phase 4 fixture setup and runs](phase4_architecture.md)
first when the `larger-001` publication does not exist. Source data, `.env`, and
runtime state remain ignored by Git.

```powershell
docker compose --profile phase4 up -d postgres_phase4 catalog_api
Get-Content -Raw scripts/phase5/export_report.py |
    docker compose --profile phase4 run --rm -T --no-deps worker python -
```

The exporter checks the published Gold completion checksum, loads pinned Delta
versions, and writes five Gold tables, `pipeline_audit.csv`,
`quarantine_reasons.csv`, SQL comparisons, and an export manifest under
`data/phase4/power_bi/larger-001/`. Each table is bounded to 10,000 export rows.
It fails rather than silently truncate a larger table. This bound is a reporting
exercise limit, not a full-dataset export solution.

The report/model definitions are under `reports/phase5/`; Desktop-managed caches
and local settings are ignored. To generate a separate editable project from
the checked-in template, choose a new destination:

```powershell
uv run python scripts/phase5/build_report.py --destination data/phase4/power_bi/rebuilt
```

Do not regenerate over a Desktop-managed TMDL project. Edit the existing report
in Desktop, or use a separate destination for a generated variation.

## Reproduce the blocked-attempt demonstration

This controlled experiment uses a separate environment, a copy of the trusted
publication pointer, and its own extraction state. It expects four articles from
the three-article fixture. Real SQL/API acquisition completes; the input gate
then blocks Silver, Gold, and publication. Main lab state is unchanged.

```powershell
Get-Content -Raw scripts/phase5/simulate_blocked.py |
    docker compose --profile phase4 run --rm -T worker python -
```

The experiment refuses to overwrite an existing attempt. When it already exists,
inspect its saved evidence at
`data/phase4/phase5-report-demo/report_failure_evidence.json` instead of deleting
state to rerun it.

Export the trusted publication alongside that explicitly selected attempt:

```powershell
Get-Content -Raw scripts/phase5/export_report.py |
    docker compose --profile phase4 run --rm -T --no-deps worker python - --latest-attempt data/phase4/phase5-report-demo/workflow/blocked-arrival-demo/attempt-0001/status.json
```

Refresh the report. The audit page identifies `blocked-arrival-demo`, `FAILED`,
`input_gate`, and publication blocked `YES`; the sales page still shows five
trusted lines/value 40. The page labels this as an isolated controlled experiment,
not the latest production or main-lab failure.

## Scope and interpretation

- The fact grain is accepted sales lines, not orders or physical-unit quantity.
- Sales Value uses source price units. Currency and audited revenue semantics are
  unverified; the report uses neutral number formatting.
- Report fixed decimal stores four fractional digits. This fixture has two-place
  prices and imports without loss. The 21-place real-source price contract needs
  a separately verified report precision policy before using that dataset.
- Exact Silver/Gold reconciliation is unchanged. Report comparison tolerances
  apply only to report validation, as specified in the validation record.
- Publication freshness has a 24-hour lab target. The historical November 10
  publication is correctly labelled `STALE` at the December 12 audit export.
  Replay availability dates differ from the October 1–3 fixture sales dates.

See [the SQL/DAX checks and findings](power_bi_validation.md) and
[the Phase 5 gate](phase5_gate.md).
