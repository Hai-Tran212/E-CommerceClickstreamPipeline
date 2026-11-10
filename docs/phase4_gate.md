# Phase 4 acceptance evidence and operator runbook

Verified on **2026-11-10** using local Docker Desktop, PostgreSQL 16, Python
3.11.14, Java 11, Spark 3.5.7, Delta 3.3.2 and UTC Spark sessions. The chosen
scheduler is Python's one-shot `sched` process. No Databricks job, VM deployment
or full-data performance is claimed.

A later [real H&M sample validation](real_sample_validation.md) also passed this
pipeline with 1,000 source occurrences, 302 customers and 815 articles. Its input
scope and independent evidence are separate from the synthetic gate below.

`python -m scripts.phase4.verify_phase4` returned **PASSED**. Its immutable report
is `data/phase4/verify-1c432c104d/gate.json`; `data/probes/phase4_latest.json`
locates it. Runtime outputs remain Git-ignored. The verifier generates another
isolated environment on each new invocation, preserving earlier evidence.

Regression finished with **81 passed**, including real PostgreSQL integration,
historical lower/upper boundaries and Spark startup failure attribution. Ruff
passed for the changed application/scripts/tests, excluding EXE002 for executable
Windows bind-mount files. The private curriculum checker also passed: six new
lessons and paired solutions, 21 current function excerpts and eight reference
exercises. Its standard-library examples do not require another pipeline run.

| Unit / gate | Observed evidence |
|---|---|
| 4.1 Dependencies | Nine real sequential tasks. An otherwise valid two-article final page fails independent expected count3 at input_gate; Silver/Gold/publication remain BLOCKED. Checksummed pages, source versions and explicit windows are required. |
| 4.2 Recovery | Exception after completed larger Gold write leaves previous sample pointer unchanged. Same-ID retry succeeds at workflow attempt2; accepted IDs, count5, exact value40 and live checkpoint remain stable. |
| 4.3 Parameters | Sample page_size2/current3 → Gold3/value25. Larger page_size3/current3 plus prior3 → six safe events, five accepted, one quarantine, Gold5/value40. Both run the same implementation. Sanitized settings are saved per run. |
| 4.4 Deployment | `ecommerce-phase4:local` built from locked dependencies; actual API health status ok/count3, first request2 rows plus next token. Worker SQL/API source access and host-visible completion prove output handoff. Dedicated `ecommerce_phase4` database/volume isolates fixtures. |
| Scheduling | Real larger-001 dispatch at 2026-11-10 11:39:40 +07:00, then intentional after_gold failure. A second scheduled dispatch at 11:42:10 +07:00 recovered attempt2 and published at 11:42:17 +07:00. Logs are retained in `data/phase4/runtime/`. |
| 4.5 Observability | JSONL task identity/start/end/duration/status, HTTP request/retry evidence, source counts/pages/cursors/page acquisition time, six-event quarantine denominator1/6, Unknown article1/value7 and Unknown customer1/value8, exact reconciliation and separate publication age/blocked state. |
| HTTP faults | Injected 503/503/200 retries twice and the real SQL/Delta workflow publishes. Invalid schema fails ingest_catalog with bounded validation evidence, no retry. Missing final article fails input_gate with observed2/expected3. |
| Quality/reconciliation | Existing measured Silver report fails a stricter 5% boundary; injected FAILED Gold audit blocks final reconciliation. These are orchestration-boundary experiments; actual persisted reconciliation failures are independently demonstrated by Phase3's gate. |
| 4.6 Backfill | Historical availability day Oct28 is acquired in separate state. Combined9 deliveries → six safe events → five accepted/value40. Full fact rows match in both directions. Outside historical scope, business date Oct3 remains2/value15. Live checkpoint bytes and live publication checksum are unchanged. Same-ID repeat returns the same completion. |

The fixture has stable source row identities for six sales. Row4 has a negative
price and is quarantined; row3 references an absent article, row5 an absent
customer. Original rows0/1 are separate repeated-value purchases and remain two
facts. All observed values above are exact Decimal totals. Lookup snapshots are
deliberately unchanged during backfill; no late dimension repair is implied.

The first deployment image identity was
`sha256:cd37621acc02e6546bb090da984eb1681d859663a0c2e4a1dbef2b53bd6be879`.
`data/phase4/runtime/deployment.json` records health, request, resolved base image
digests and output visibility. Rebuilds produce their own image identity; inspect
the current image with `docker image inspect ecommerce-phase4:local --format '{{.Id}}'`.

The final image used for the backfill CLI and 81-test regression was
`sha256:9348ffbab91fece1765aa6462a422e17e581756dd3d11917f6950208612e1ca3`.
That CLI also preserved the live checkpoint and publication hashes; its evidence
is `data/phase4/runtime/backfill-state-check.json`.

## Failure matrix

| Failure | What retries / stops | Consumer consequence | Recovery check |
|---|---|---|---|
| Transient timeout/503 | CatalogClient retries finite transient errors; downstream waits | Previous publication until all gates pass | Request statuses/retry count, complete window, expected source counts |
| Invalid schema | No automatic retry for invalid payload; ingest_catalog fails | Previous publication; downstream BLOCKED | Redacted reasons, corrected upstream schema/snapshot, explicit new run if plan changes |
| Missing expected page | Valid HTTP completion still fails arrival count | No new publication | Independent expected3 versus observed2; fix source handoff/oracle from evidence |
| Partial output | Incomplete Bronze parts have no consumable manifest; partial Delta attempt has no completion | Previous publication | Verified page/attempt chain and pinned readback on retry; Phase1–3 fault gates cover partial writes |
| Quality threshold | Silver remains inspectable; Gold/publication stop | Previous publication, blocked latest attempt | Event denominator, reason counts, identity exceptions; resolve source or approve a justified new policy/run |
| Failed reconciliation | Gold or workflow gate stops | Previous successful release | Missing/extra/changed IDs and exact value differences; repair logic and rerun |
| After Gold completion | Durable Gold retained, workflow publication not executed | Sample pointer stays trusted | Same-ID retry, stable IDs/count/value and unchanged checkpoint |

## Rerun and backfill commands

Prerequisites and service setup are in [the architecture guide](phase4_architecture.md).
Run sample then larger before the historical example. Before retry, read the
failed attempt and verify its original config/input evidence. Preserve run ID and
parameters; remove only the deliberate failure flag:

```powershell
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json
```

Before backfill, retain `data/phase4/lab/state/live/transactions.json`, the current
`data/phase4/lab/publication.json`, its pinned Gold completion and fact controls.
Backfill config lists both existing transaction windows and bounds availability
to `(2026-10-28T00:00:00Z, 2026-10-28T23:59:59Z]`.

```powershell
Get-FileHash data/phase4/lab/state/live/transactions.json
Get-FileHash data/phase4/lab/publication.json
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_backfill.json
Get-FileHash data/phase4/lab/state/live/transactions.json
Get-FileHash data/phase4/lab/publication.json
```

Historical progress is under `state/backfills/backfill-001/transactions.json`;
historical publication under `workflow/backfill-001/publication.json`. Inspect
its completed reconciliation and five IDs/value40. Hash equality alone does not
prove fact conservation: the verifier also compares full fact multisets in both
directions and the outside-scope subset. Repeating the same backfill is safe.
There is no implicit promotion over live; consumers keep the live pointer unless
an explicitly reviewed later process selects another release.

To repeat the whole acceptance experiment with new isolated output:

```powershell
docker compose --profile phase4 run --rm worker python -m scripts.phase4.verify_phase4
```

Single writer, static replay and accessible local/mounted storage are assumptions.
Do not delete a checkpoint to retry failed work, mix registered source snapshots
inside one SQL source environment, or treat recent publication as proof of recent
business transactions. The scheduler must remain alive until its one-shot dispatch.
