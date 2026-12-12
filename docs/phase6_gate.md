# Phase 6 handoff completion record

**Engineering handoff: PASSED**, verified December 12, 2026. Scope is the local
synthetic MVP. This record does not claim full-dataset performance, remote
deployment, independent human authorship, or a person's spoken rehearsal.

## What was actually tested

A fresh GitHub clone of `e9b381b` was created, then the candidate Phase 6 setup,
override, verification files and publication-check enhancement were supplied.
Their exact SHA-256 values are recorded in [the evidence](phase6_validation.json).
No existing `.env`, database, checkpoints, warehouse or report cache was copied.
Docker dependency/build caches were reused; fresh project volumes and output
state were created. This distinction matters when reproducing the result.

The tested project was `ecommerce-handoff-20261212`, using Compose
`2.40.0-desktop.1` and image `sha256:cb8d21b622895b8288f1dbb2cd0eac86f2d5e2fdfc79aa4bcd884341a8d2bf06`. PostgreSQL and the catalog
had no published host ports. The API health returned `ok`, three articles and
the expected frozen snapshot checksum. Locked Python/Spark/Delta imports passed.

| Fresh workflow | Result | Published lines | Exact accepted Sales Value | Between recorded task events |
|---|---|---:|---:|---:|
| `sample-001` | COMPLETED | 3 | 25.000000000000000000000 | 123.104 s |
| `larger-001` | COMPLETED | 5 | 40.000000000000000000000 | 117.708 s |

Each workflow completed all nine tasks. Event timing excludes container/build
startup and is one local measurement, not a throughput benchmark. Larger has
six safe distinct source events, five accepted and one quarantined. Both exact
count/value reconciliation and the recorded source identities were checked.

## Instruction review: expected, actual, gap and retest

| Step | Expected | Actual | Gap/fix and retest |
|---|---|---|---|
| Fresh checkout and credentials | No previous credentials needed | Generated three local passwords; `.env` ignored | Existing operations guide assumed configured service accounts. Added a refusing-to-overwrite setup helper; actual fresh role/database setup passed. |
| Coexist with an existing lab | Separate database/state and no conflicting ports | New Compose project and volumes; both port-binding maps empty | Added the handoff override using documented `!reset`; configuration, startup and real acquisition passed. |
| Locked build/imports | Recreate pinned runtime | Image built; FastAPI/psycopg/PySpark/Delta imported | No host Java/Spark was needed; build cache reuse is disclosed. |
| Source replay and acquisition | Six SQL sales, three customers, three API articles | Setup and independent arrival gates passed | No copied raw or generated data; all fixture inputs came from the checkout. |
| Sample and larger publication | 3/value25, then 5/value40 with one rejection | Both nine-task workflows completed and reconciled | Published artifacts, not command success alone, were inspected. |
| Record lineage and retry | Valid/Unknown/rejected traces and repeat safety | Four actual traces; checkpoint/publication/accepted IDs and values unchanged on completed repeat | Recorded precise manifest/file/record locations and raw-to-accepted population distinctions. |
| Ingestion failure and recovery | Block mismatch, preserve trusted data, recover with justified new run | 3 observed/4 expected articles blocked; `arrival-recovered` completed with the same five accepted IDs/value40 | Corrected the expectation and used a new bound plan/run identity; no manifest deletion. |
| Model failure and recovery | Detect lost accepted data and restore it | Inner join produced 4/value33; attempt2 restored 5/value40 | Missing ID and another surviving event on the same date distinguish join loss from a date-window problem. |
| Report from this new publication | Fresh parameter/root, actual model, matching SQL | 100/100 comparisons passed after refresh | Set the copied TMDL parameter to this checkout's own exports. Checked checksum `5831614f7bcd1cf430cfe6b8622a0e6f7451ef68ddfca3a476a7fc6009771b33` and publication time `2026-12-12T08:01:38.700214+00:00`. |
| Guard against an older cached snapshot | Reject different provenance even if totals agree | Mismatched-publication negative check passed | Enhanced the DAX validator to compare completion checksum and publication time as well as numerical results. |
| Self-contained references | Reader can open fixture evidence from this clone | Repo-local workbook fixtures linked | Replaced baseline oracle links that depended on the parent study workspace. |

## Phase 6 deliverables

| Unit | Delivered artifact | Verification |
|---|---|---|
| 6.1 Reproducible entry point | Concise [README](../README.md) plus [tested handoff instructions](handoff.md) | Fresh checkout exercised through SQL/API, Spark/Delta, export and actual Power BI import |
| 6.2 Decisions | [Ten substantive decision records](decisions.md) | Each has context, alternatives, choice, reason, consequences, evidence and revisit condition |
| 6.3 Lineage | [Four real record traces](lineage.md) | Valid, missing article, rejected price and missing customer; actual SQL/manifest/Silver/Gold locations and repeat checks |
| 6.4 Investigations | [Two reproduced failures](failure_investigations.md) | Distinguishing checks, preserved failed artifacts, real recovery and trusted-state checks |
| 6.5 CV evidence | [Three evidence-backed drafts](cv_evidence.md) | Measured scope and assisted-work/personal-contribution boundaries are explicit |
| 6.6 Demo | [Prepared 6:15 route](demo.md) | Artifact links and demonstrated outcomes checked; duration is a speaking plan, not a fabricated personal rehearsal measurement |

The fresh report loaded the new publication checksum and timestamp, rather than
the earlier cached Phase 5 snapshot. Its default latest main-lab attempt is
`COMPLETED`. The controlled failures/recoveries have separate evidence; an old
failed attempt is not mislabelled as the current main-lab state.

## Completion boundaries

The local engineering MVP and its handoff package are complete. The separate
1,000-line real H&M sample remains supported by its historical
[validation record](real_sample_validation.md); it was not silently substituted
for this synthetic fresh-checkout review. Full data scale, cloud/Databricks
execution and real upstream change history remain unverified.

The demo's artifact route and narration are prepared. Personal spoken timing,
independent reviewer feedback and interview understanding require the person's
own practice and are explicitly unmeasured. Optional Phase 7 graph work is not
required for this local MVP.

Runtime logs and full generated outputs remain in the isolated checkout's
ignored `data/` directory. The committed machine record contains bounded
synthetic traces, measured controls and comparisons, with no credentials or real
customer data.
