# Phase 3 acceptance evidence

Verified locally on 2026-11-09 using Spark 3.5.7, Delta 3.3.2, Python 3.11.14,
Java 11 and UTC session time in the existing `ecommerce-phase2:local` container.
Scope is the synthetic workbook and the previously completed local Silver fixture;
full-dataset performance and remote Databricks execution are unverified.

The standalone `python -m scripts.phase3.verify_phase3` returned `PASSED`.
Its complete evidence is retained locally at
`data/phase3_verification/7d424f9edbec/gate.json`; the discoverable pointer is
`data/probes/phase3_latest.json`. Runtime data remains Git-ignored; rerun the
command to regenerate evidence on another checkout.

| Unit / acceptance condition | Measured result and implementation |
|---|---|
| 3.1: accepted event grain | 8 Bronze deliveries, 7 distinct events, 5 accepted, 2 quarantined; 5 Gold IDs and value 60. `src/gold/model.py` retains both repeated-value purchases tx001/tx002. |
| 3.2: Unknown and key lifecycle | Four real Unknown rows; one missing customer and one missing article sale preserved. Complete-star rebuild documented in `docs/gold_model.md`. Late snapshots repair both mappings with unchanged accepted identities/value. |
| 3.3: lookup uniqueness | All business/surrogate keys checked. Duplicating article 0001 predicts and produces 8 joined rows/value 100; publication raises duplicate-key failure. |
| 3.4: date/channel coverage | Calendar bounds, day count, no gaps and YYYYMMDD keys verified. Date/channel anti-joins find no uncovered accepted records. Tests remove coverage and reject channel 3. Labels retain unverified source-code provenance. |
| 3.5: scoped reconciliation | Baseline and persisted readback have zero missing/extra IDs, row difference 0 and exact value difference 0. Audit includes input completion checksum, upstream plan, pinned versions and bounded mismatch samples. |
| 3.5: actual failure gate | Inner article join drops tx003/value 15. Saved FAILED reconciliation blocks completion; trusted baseline remains readable and its completion checksum unchanged. Recovery publishes attempt-0002. A separate test crashes after the first table write and verifies no completion exists. |
| 3.6: metrics | Hand oracle: 5 lines, Sales Value 60, 2 known customers, average line value 12. Channels 40/20; date/article denominator filters, empty input and zero denominators verified. Exact 21-place price sums covered by SQL test. |
| 3.7: aggregate then rank | October totals 20/20/10 rank 1/1/2; November rank restarts at 1. Top 1 rank retains two October articles; exact 1 row picks the lower article key. Unknown remains outside known-product rankings. |
| Rebuild/retry | Same-ID retry returns the immutable completion; a new ID rebuilds identical rows in all five tables, compared in both directions. Changed input under the same run ID is rejected. |

The configured Phase 1 Bronze → Silver release is a separate three-line fixture,
not the five-line workbook. The real `run_gold` CLI published
`data/phase3/gold/gold-fixture-001/completion.json` with 3 rows/value 25 and PASSED
reconciliation. The real `query_gold --query summary` CLI read its pinned versions
and returned 3 lines, value 25, 2 known customers and average 25/3.
The subsequent `gold-fixture-002` release also passed with 3 rows/value 25,
explicitly audited transaction source version `fixture-v2`, and a two-day calendar
covering 2026-10-01 through 2026-10-02.

Spark regression tests live in `tests/phase3/`; run them with `RUN_SPARK_TESTS=1`
as shown in [the phase guide](phase3_architecture.md). All 11 tests in the full
suite passed, followed by the additional source-version audit/mixing test passing
separately: 12 passing Phase 3 tests in total. Ruff passed for `src/gold`,
`scripts/phase3` and `tests/phase3` with EXE002 excluded because Windows bind mounts
mark files executable. Earlier pure phase 0/1
regressions returned 55 passed and 17 PostgreSQL integration tests skipped. No
database-backed phase 1 tests are claimed by this phase's verification.
