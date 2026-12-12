# Six-minute project demo route

This is a prepared narration and artifact route with a **planned** duration of
6 minutes 15 seconds. The handoff verifies the artifacts, commands and outcomes.
A person's spoken rehearsal time and another reviewer's understanding are not
measured by automation; record those separately when practicing.

Use the completed synthetic fixture. Run the long setup and verification before
the presentation, following [the handoff guide](handoff.md). Keep the report and
evidence open. Show a saved output as **recorded evidence**, rather than pretending
it is a live execution when the required runtime is unavailable.

| Time plan | Open | Point to demonstrate |
|---|---|---|
| 0:00–0:30 | [README](../README.md), [metric dictionary](metric_dictionary.md) | Consumer question, sales-line grain, source-unit Sales Value |
| 0:30–1:15 | [Six-row input](../tests/fixtures/phase4/transactions.csv), [source identity](../scripts/phase0/source_identity.py) | Stable occurrence identity and the two source interfaces |
| 1:15–2:45 | Completed Bronze window and [retry evidence](phase6_validation.json) | Verified receipt, cursor state, completed same-ID repeat |
| 2:45–4:15 | [Record traces](lineage.md), [two failures](failure_investigations.md) | Quarantine, Unknown preservation, failed gate and actual recovery |
| 4:15–5:45 | [Power BI](../reports/phase5/Ecommerce.pbix), [SQL/DAX results](power_bi_validation.md) | One sales finding and one quality finding under explicit filters |
| 5:45–6:15 | [Decisions](decisions.md), [completion scope](phase6_gate.md) | Current limits and one requirement that would change the design |

## 0:00 — State the problem

“This project builds a reliable path from retail source snapshots to sales
analysis. A reviewer should be able to ask how accepted Sales Value varies by
date, article or channel, and see the quality controls behind that answer.
The fact grain is a sales-line occurrence. Currency and order boundaries are not
established, so I use Sales Value and Transaction Lines rather than revenue or
Orders.”

Point to the source-to-report diagram in the handoff guide. Keep the explanation
connected to a consumer question rather than listing tool names.

## 0:30 — Establish what the source actually supplies

Show the two equal-value rows for customer c1/article 0007 on October 1. Explain
that matching business values do not prove an upstream duplicate. Their parsed
row numbers differ, so their stable source identities differ and both survive.

“The lab replays sales and customers into PostgreSQL and exposes products through
a frozen HTTP catalog. Those are simulated delivery boundaries over snapshots.
Availability timestamps describe the replay, not real customer changes. Product
IDs remain text so leading zeros survive.”

Show `source_id(version, logical_filename, row_number)` and the two actual IDs in
the lineage/validation record. Explain the consequence: changing source bytes or
ordering needs an explicit new immutable version.

## 1:15 — Demonstrate receipt and a safe repeat

In a prepared checkout, open:

```powershell
Get-Content data/phase4/lab/bronze/transactions/larger-001/completion.json
Get-Content data/phase4/lab/publication.json
```

Explain the completed window, referenced page manifests, counts, checksums and
cursor boundaries. A file existing on disk is not sufficient completion evidence.
Only the completed window's verified pages are selected downstream.

If the Docker runtime is available and the handoff commands' `$composeArgs` are
defined, repeat the already completed larger workflow:

```powershell
& docker @composeArgs run --rm --no-deps worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json
```

Show the saved completion and the unchanged-publication/checkpoint checks in the
handoff evidence. “A repeat of this completed identity returns the saved result;
it does not add another set of sales. A change of bound inputs needs a new run
identity.” Use the saved verification result if demonstrating live would consume
the presentation time.

## 2:45 — Follow quality and failure evidence

Show the negative-price record: SQL and Bronze retain it, Silver quarantines it
as `NEGATIVE_PRICE`, and Gold has no fact for it. Then show the missing article
`0999`: its valid value 7 survives with article key `-1` and its raw reference ID.

“There are six distinct source events, five accepted and one quarantined.
Reconciliation compares the same five accepted events in Silver and Gold; their
exact value is 40. The rejected negative-price line is not silently counted in
the reporting population.”

Explain one failure in detail. The inner join candidate has four lines/value 33.
The missing ID belongs to article 0999; another event on the same date survives,
which rules out a whole-date exclusion. The gate prevents publication. Restoring
the left join/Unknown behavior publishes attempt 2 with the original accepted
IDs and values. Briefly point to the arrival-count case and its separately named,
successful recovery. Label both as controlled lab faults.

## 4:15 — Connect a report finding to the checked population

Clear report slicers. Show Sales Value 40, five lines, two known purchasing
customers, average line value 8, and one known customer active on two dates.

Select channel 1: Sales Value is 28 and Channel Share is 70%, because the share's
denominator removes channel filtering while retaining other selections. Select
article 0007: value is 20 across two different source occurrences. A one-day
selection demonstrates that two lines alone do not qualify a repeat customer.

Open the audit page. Explain quarantine 1/6 separately from Unknown article and
customer exposure of 1/5 each. Identify the trusted publication, source window
and audit snapshot time. A fresh handoff export can be within the 24-hour lab
target; the historical Phase 5 preview remains correctly stale.

Point to the SQL/DAX evidence: ten metrics under ten contexts, 100 passed. The
fresh report's publication checksum was checked as well, so equal fixture totals
from an older cached snapshot cannot pass as the new publication.

## 5:45 — Close with limits and a justified next step

“This is a verified local batch lab using static snapshots and a single worker.
The source does not establish order IDs, currency or genuine history. Full-data
performance and remote deployment are unverified. If a consumer required durable
recurring scheduling or concurrent writers, I would revisit orchestration and
state coordination after specifying that requirement.”

End on the evidence-backed result and a specific requirement boundary. Before an
interview, time your own narration, record where you hesitate, and practice
explaining one alternative without reading the document.
