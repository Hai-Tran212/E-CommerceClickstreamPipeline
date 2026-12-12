# Phase 5 completion gate

Scope: the local synthetic `larger-001` publication, not the real H&M sample or
full dataset. Validation was performed on December 12, 2026 using Power BI
Desktop 2.160.1233.0 and the existing Spark 3.5.7 / Delta 3.3.2 Docker worker.

| Requirement | Evidence |
|---|---|
| Unique dimensions and valid fact relationships | Export checks establish unique, nonnull dimension keys and fact coverage. The live Power BI model has four active one-direction relationships on warehouse keys. |
| Metric contracts and selection behavior | Eighteen described measures cover sales, Unknowns, channel share, repeat activity, known-product ranking, and publication-wide audit. See the reporting guide and checked-in semantic model. |
| At least five matching SQL/DAX measures | Ten measures compared under ten contexts: 100 passed, zero failed. The validation record states filters, publication, and tolerances. |
| Exactly two report pages | Sales and Channel Performance; Data Quality and Pipeline Audit. Both use native editable visuals. |
| Traceable sales finding | Channel 1 contributes 28 of 40 (70%); article 0007 contributes 20. Follow the fixture rows and saved SQL/DAX populations in the validation record. |
| Traceable quality finding | One of six distinct source events is quarantined for negative price; accepted Unknown article/customer lines retain values 7 and 8. Reconciliation preserves five accepted lines/value 40. |
| Import, refresh, precision, and freshness | Actual Desktop refresh, saved artifact bytes, and scope are recorded. Four-place report precision is sufficient for this synthetic fixture; real-source precision is not claimed. Historical publication freshness remains visible. |
| A later failed attempt retains trusted data | Isolated `blocked-arrival-demo` fails the expected-arrival gate with three observed/four expected articles. The trusted pointer checksum and five-line/value-40 publication remain unchanged. The report refresh includes that failed attempt and the trusted sales. |
| Honest claims | Static replay, local Docker, sales-line grain, source price units, and bounded fixture scope are explicit. |

Artifacts: [completed PBIX](../reports/phase5/Ecommerce.pbix),
[editable PBIP](../reports/phase5/Ecommerce.pbip),
[run/refresh guide](phase5_reporting.md), and
[measured validation](power_bi_validation.md).

This completes the reporting phase. The broader clean-checkout handoff, decision
records, lineage package, and demo rehearsal belong to Phase 6.
