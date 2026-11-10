# Phase 4: local orchestration and recovery

Phase 4 uses one Python worker and a fixed sequential DAG. It calls the existing
Phase 1 acquisition, Phase 2 Silver and Phase 3 Gold implementations. There is no
new transformation framework or orchestration dependency.

```mermaid
flowchart TD
    R[Committed fixture replay] --> T[ingest_transactions]
    T --> C[ingest_customers]
    C --> A[ingest_catalog]
    A --> I[input_gate: all expected arrivals]
    I --> S[Silver completion]
    S --> Q[quality_gate]
    Q --> G[Gold: build, reconcile, write, readback]
    G --> V[reconcile: inspect successful persisted audit]
    V --> P[publish: consumer pointer]
```

Acquisition runs sequentially to keep this single-worker lab easy to inspect.
Any failed task leaves subsequent tasks `BLOCKED`. Compose health checks establish
service readiness; they do not replace data completeness or quality checks.

| File | Responsibility |
|---|---|
| `src/orchestration/settings.py` | Validate nonsecret parameters, aware availability bounds and separate state paths |
| `src/orchestration/gates.py` | Check independent arrival expectations, quality policy and publication age |
| `src/orchestration/workflow.py` | Execute dependencies, retain attempts, call existing phases and publish |
| `scripts/phase4/run_pipeline.py` | Run now or schedule one execution with `--at` |
| `scripts/phase4/setup_fixture.py` | Populate the dedicated lab database using stable source IDs |
| `scripts/phase4/verify_phase4.py` | Run the recovery/backfill/failure experiments |
| `Dockerfile.phase4`, `docker-compose.yaml` | Package and run the actual API, PostgreSQL and worker |

## Task contracts

| Task | Required input | Output and success condition |
|---|---|---|
| ingest_transactions | Committed replay; version; availability upper bound; live or historical state | Verified Bronze window; checkpoint advances only after completed pages |
| ingest_customers | Frozen customer snapshot available by upper bound | Full snapshot in its own per-run state, not an accidental empty incremental lookup |
| ingest_catalog | Ready API and frozen catalog bytes | Validated pages, raw responses and verified final window |
| input_gate | All three completed arrivals; independently configured expected counts/versions | Checksums, counts, source/window evidence; zero sales is allowed only when explicitly expected |
| silver | Explicit complete Bronze windows | Identity-deduplicated accepted events, quarantine, lookup snapshots and quality report |
| quality_gate | Completed Silver report | No identity/lookup exceptions; quarantine fraction within configured practice threshold |
| gold | Completed Silver with pinned Delta references | Entire star rebuilt; reconciliation and persisted readback pass before Gold completion |
| reconcile | Gold persisted reconciliation audit | Audit status is PASSED; detailed ID/payload/count/exact-value checks remain owned by Phase 3 |
| publish | All preceding tasks succeeded | Atomic pointer to one checksum-bound Gold completion |

The final workflow pointer is the consumer handoff. A Silver or Gold completion
inside a failed workflow is retained intermediate evidence; consumers use the
workflow publication pointer. Each Delta table still has its own transaction.

## Run the fixture

Run from `ecommerce/`. Keep the existing `.env` with owner, writer and extractor
credentials configured as in Phase 1. The worker receives it at runtime; the build
excludes `.env`, data, docs, caches and virtual environments.

```powershell
docker compose --profile phase4 config --quiet
docker compose --profile phase4 build catalog_api
docker compose --profile phase4 up -d postgres_phase4 catalog_api
docker compose --profile phase4 run --rm worker python -m scripts.phase4.setup_fixture
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_sample.json
```

The lab database is `ecommerce_phase4`, separate from the Phase 1 database and
volume. Fixture setup refuses another database name. Sample selects three sales
available on October 28, 2026. Larger adds three available on October 29 and
explicitly includes the prior transaction window. These availability dates differ
from the source transaction dates, October 1–3. Both use one registered six-row
synthetic source, the same code and the same catalog/customer snapshots.

```powershell
Invoke-RestMethod http://127.0.0.1:8004/health
Invoke-RestMethod 'http://127.0.0.1:8004/v1/articles?page_size=2'
docker compose --profile phase4 logs --tail 20 catalog_api
```

The API sees its read-only CSV at `/inputs/articles.csv`. Worker outputs are
mounted at `/workspace/ecommerce/data/phase4` and visible at host `data/phase4`.
Inside Compose, PostgreSQL is `postgres_phase4:5432` and the API is
`http://catalog_api:8000`. Host ports are loopback 5544 and 8004. These are actual
settings consumed by the application, not illustrative unused environment keys.

## Parameters, attempts and recovery

`config/phase4_sample.json` and `config/phase4_larger.json` supply run identity,
source versions, expected acquisition counts, page size, availability scope and
prior completed transaction windows. Secrets remain in the environment. A run ID
binds the sanitized config and previous completion checksums in `run.json`.
Changing those requires a new run ID. Retain prior page files and Delta versions.

```powershell
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json --fail-at after_gold
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json
```

The first command intentionally exits with failure after durable Gold completion.
It retains diagnostics and the previous successful consumer pointer. The second
reuses completed source/Silver/Gold evidence under the same run ID and publishes
without inserting facts again. Repeating a completed workflow returns its saved
completion. Run one worker per environment/state; there is no distributed lock.

The sample practice threshold is 5% quarantine; larger explicitly permits 20%.
These are lab assumptions. Unknown article/customer exposure is measured separately
and remains accepted under the Phase 2–3 contract.

## One real scheduled execution

After the successful manual sample, schedule larger a few seconds ahead:

```powershell
$scheduledAt = [DateTimeOffset]::UtcNow.AddSeconds(20).ToString('o')
docker compose --profile phase4 run --rm worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json --at $scheduledAt
```

Use a fresh run/config if larger has already completed; a completed identity
returns its existing result. `--at` requires a future timestamp with a timezone.
Python's [`sched.enterabs`](https://docs.python.org/3.11/library/sched.html)
dispatches the workflow at that absolute time. This is a one-shot local scheduler;
the process must stay alive until dispatch. It has no recurring calendar, durable
scheduler queue or remote Databricks job. Task dependencies run inside the worker
and depend on successful evidence, regardless of dispatch time.

## Observability and backfill

Each workflow attempt retains `events.jsonl`, per-task JSON and `status.json`.
Events include UTC check time, run/task/attempt, source version, upper bound,
duration and status. `http_requests.json` retains actual request statuses and retry
count, including failed acquisitions; schema diagnostics are bounded and redacted.
Input evidence records pages, expected/observed counts and cursor context.
Quality evidence carries the distinct-event denominator, quarantine reasons and
Unknown row/value exposure. Gold carries exact reconciliation differences.

`freshness` distinguishes the last successful publication time from the latest
failed attempt and the simulated source availability window. A failed run marks
itself blocked without refreshing the successful pointer. The 24-hour publication
age target is a practice assumption, not evidence of current retail source data.
Freshness values are snapshots at attempt time, not a continuously running monitor.

Backfill settings select `mode=backfill`, explicit exclusive/inclusive availability
bounds `(window_start, window_end]` and all previously selected live transaction
windows. SQL reads historical deliveries into `state/backfills/<run-id>`; live
uses `state/live`. Silver deduplicates the combined population by the original
source identity, then Gold rebuilds all dimensions and facts together. Backfill
gets its own publication pointer. It does not automatically promote over live.
The runbook and measured before/after checks are in [the gate](phase4_gate.md).

Compose readiness follows Docker's documented
[`service_healthy` dependency behavior](https://docs.docker.com/compose/how-tos/startup-order/).
The [build context rules](https://docs.docker.com/build/concepts/context/) explain
why local datasets and credentials are excluded before `COPY`.

## Checks and learning docs

The regression command mounts tests read-only and installs the locked dev group
inside a disposable worker container. It uses the dedicated lab database:

```powershell
docker compose --profile phase4 run --rm --volume "${PWD}/tests:/workspace/ecommerce/tests:ro" -e RUN_POSTGRES_TESTS=1 worker uv run --locked --extra silver --group dev python -m pytest -q tests/phase0 tests/phase1 tests/phase4
```

Private Vietnamese study docs start at `docs/private/phase4/README.md`, following
the earlier phases' local/Git-ignored convention. Six lessons have paired A/B/C
solutions, 21 actual function references and eight coding exercises. They explain
callbacks, closures, time bounds, task evidence and the underlying trade-offs.
Their checker validates source excerpts, local links and marked toy examples;
it does not replace the real pipeline gate.

```powershell
uv run python docs/private/phase4/build_function_guide.py
uv run python docs/private/build_study_guides.py
uv run python docs/private/_authoring/expand_sources.py
uv run python docs/private/check_curriculum.py
```
