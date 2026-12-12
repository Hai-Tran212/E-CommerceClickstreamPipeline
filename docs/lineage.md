# Record-level lineage from an executed handoff

Verified December 12, 2026 in a fresh, isolated checkout. All rows below are
synthetic fixture records. Dataset version is `phase4-fixture-v1`; logical file
is `transactions.csv`. Row numbers are zero-based parsed records, excluding the
header. Their stable hashes come from [source_id](../scripts/phase0/source_identity.py).

Publication `larger-001` has five accepted lines/value 40. Its fresh Gold
completion checksum is `5831614f7bcd1cf430cfe6b8622a0e6f7451ef68ddfca3a476a7fc6009771b33`.
New receipt/publication timestamps produce different artifact checksums from
the historical Phase 5 run while preserving these source-occurrence identities.

## Four actual traces

| Source row | Stable source ID | Verified Bronze file and zero-based record | Silver / Gold result | Unfiltered report contribution: lines / value |
|---|---|---|---|---|
| 0 | `ffbf51e3f68214b673044b56b3fbf625f742a7370167f7efaa4361f32849863f` | `data/phase4/lab/bronze/transactions/sample-001/attempt-0001/batch-000002/part-000.parquet`; record 0 | Accepted | 1 / 10.000000000000000000000 |
| 3 | `e11f44a9139ae56ad460fc8b5a2b5ee00a5c2401800c629d6012a8d144a7582b` | `data/phase4/lab/bronze/transactions/larger-001/attempt-0001/batch-000001/part-000.parquet`; record 2 | Accepted; Unknown article -1 | 1 / 7.000000000000000000000 |
| 4 | `70bc2d22e769fd0cdbf1bf14c8dd2c331ab0374f3dc0dfe938778fee290c0829` | `data/phase4/lab/bronze/transactions/larger-001/attempt-0001/batch-000001/part-000.parquet`; record 0 | Quarantine: NEGATIVE_PRICE; absent from Gold | 0 / 0 |
| 5 | `91e569169778394fe744bd54e40cefce3a2d475f41a567b44e66feddacf39594` | `data/phase4/lab/bronze/transactions/larger-001/attempt-0001/batch-000001/part-000.parquet`; record 1 | Accepted; Unknown customer -1 | 1 / 8.000000000000000000000 |

The complete SQL row, raw Bronze payload, page checksum, accepted/quarantine
record and Gold fact are retained in [the portable evidence](phase6_validation.json).
These are measured locations, not illustrative filenames. Runtime absolute paths
use `/workspace/ecommerce/`; the corresponding host files live under this
checkout's `data/` directory. Runtime artifacts are intentionally Git-ignored.

## Follow each boundary

1. **Source:** read the actual [fixture](../tests/fixtures/phase4/transactions.csv)
   at the recorded parsed row. Different rows 0 and 1 retain separate identities
   even though their business fields match.
2. **Replay SQL:** query `source.sales_transactions` by the exact recorded ID.
   The verifier checks all original business fields against the CSV, then records
   `source_row_number`, `source_file`, `replay_batch_id` and `available_at`.
   Row 0 is published by the replay at October 28 01:00 UTC; rows 3–5 at October
   29 01:00 UTC. These are synthetic availability dates, not the sales dates.
3. **Bronze:** follow the completed transaction window's manifest list, verify
   each listed file checksum, and locate the ID inside that Parquet file.
   SQL's ID ordering explains why CSV row 0 is the second page's first record.
4. **Silver:** use the pinned tables in
   `data/phase4/lab/warehouse/silver/larger-001/completion.json`. Rows 0/3/5 occur
   once in accepted `sales`. Row 4 occurs once in `quarantine`, with
   `NEGATIVE_PRICE`, and not in accepted sales.
5. **Gold:** use the publication's completed release and pinned Delta versions.
   Row 0 has date/article/customer/channel keys 20261001/1/1/1 and value 10.
   Row 3 keeps raw article `0999`, key -1 and value 7. Row 5 keeps raw customer
   `c999`, key -1 and value 8. Row 4 has no fact or reporting contribution.
6. **Report:** with all selectors cleared, retained records contribute once to
   the five-line/value-40 population. Missing lookup context does not remove
   value. Row 3 contributes one of five lines to Unknown Article Rate (20%);
   row 5 contributes one of five to Unknown Customer Rate (20%) and contributes
   no additional known purchasing customer. Filtering changes the contribution
   context; the trace is not a claim that a whole report card belongs to one row.

## Repeat and recovery checks

The completed same-ID larger workflow was repeated. It returned the same
completion; the live checkpoint, publication checksum, accepted IDs and per-event
values remained unchanged. Reloading the pinned Gold release after that repeat
confirmed the same trace population.

The separate inner-join fault then removed row 3 from a candidate release;
reconciliation blocked it. Recovery attempt 2 retained the same source identity
with Unknown article/value 7, restoring all five accepted IDs and their values.
The main lab's trusted pointer and completion were unchanged. See
[the investigation](failure_investigations.md#incident-2--an-inner-product-join-drops-a-valid-sale).

To reproduce, follow [the handoff guide](handoff.md). The
[verification script](../scripts/phase6/verify_handoff.py) queries actual source
and table artifacts and performs these assertions before writing its evidence.
