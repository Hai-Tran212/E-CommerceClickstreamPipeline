# Ecommerce data engineering lab

Phase 4 coordinates the existing acquisition/Silver/Gold code through a fixed
local DAG with independent arrival expectations, quality/reconciliation gates,
inspectable retries and a consumer publication pointer. A real Compose API/worker,
one-shot scheduled execution and isolated historical backfill are included.
Start with the [Phase 4 run guide](docs/phase4_architecture.md) and
[measured gate and recovery runbook](docs/phase4_gate.md).
Vietnamese learning docs are at `docs/private/phase4/README.md`: six lessons with
paired solutions, a full function reference and eight runnable exercises. Like
the earlier private curricula, they remain local and Git-ignored.

A bounded **real H&M sample** also passed the existing SQL/API → Bronze → Silver
→ Gold path: 1,000 real transaction occurrences, 302 customers and 815 articles.
The independent check preserves all identities/payloads and exact Sales Value.
See [the real-sample results and rerun commands](docs/real_sample_validation.md).
This sample covers one historical day; full-dataset execution is still unverified.

Phase 3 adds a Gold sales star with four dimensions, real Unknown members,
per-join conservation checks, scoped Silver/Gold reconciliation and gated immutable
Delta releases. Its SQL queries implement documented metrics and monthly article
rankings with explicit tie policies. Start with the
[Phase 3 run and verification guide](docs/phase3_architecture.md),
[Gold model](docs/gold_model.md) and [metric dictionary](docs/metric_dictionary.md).
Measured acceptance results are in [the Phase 3 gate](docs/phase3_gate.md).

Phase 2 adds typed PySpark/Delta Silver releases, identity-aware deduplication,
quarantine, exact lookup joins, quality metrics and a safe incremental event ledger.
See [Phase 2 setup, flow and verification](docs/phase2_architecture.md) and
[quality rules](docs/dq_rules.md). Private Vietnamese study notes for phases 0–4
start at `docs/private/README.md`. Each phase's README includes reading order,
interview priorities and practice commands. These notes remain local and Git-ignored.
Phase 3 starts at `docs/private/phase3/README.md`, with seven lessons and paired
solutions, a complete function/SQL reference and eight runnable coding exercises.

Phase 1 implements immutable CSV replay into PostgreSQL, a frozen Catalog HTTP API,
and acquisition into local Bronze with verified files, completion manifests and
independent SQL checkpoints. The source interfaces are simulators built from static
snapshots. Replay is not CDC; customer timestamps do not establish real change history.

The Phase 1 fixture path uses small synthetic inputs; the separate real-sample
check is described above. Full-dataset replay has not been benchmarked. Business
validation and accepted-event deduplication belong to Silver.

Read the Vietnamese [file graph and logic guide](docs/phase1_architecture.md),
[source contract](docs/source_contract.md), and [constraint boundary](docs/source_constraints.md).

## Local setup

Run all commands from `ecommerce/`. Requires Python 3.11+, uv and running Docker Desktop.
Keep an existing `.env`. For a fresh checkout, copy `.env.example` to `.env`, fill in
the PostgreSQL owner credentials, and leave the two service passwords blank for setup
to generate them locally. Raw data, runtime manifests, Bronze, reports and secrets
are ignored by Git.

```powershell
uv sync --group dev
docker compose up -d postgres
uv run python -m scripts.phase1.apply_source_schema
uv run python -m scripts.phase1.setup_source_roles
uv run python -m scripts.phase1.register_sources
uv run python -m scripts.phase1.replay_transactions
uv run python -m scripts.phase1.replay_customers
uv run python -m scripts.phase1.check_source_constraints
uv run python -m scripts.phase1.check_source_permissions
```

Registration is explicit and immutable: rerunning the registration command accepts
identical metadata/checksum, and rejects different bytes under an existing registration.
Do not delete a manifest just to accept unexplained source drift.

## Run acquisition

Start the frozen API in one terminal:

```powershell
uv run uvicorn apps.catalog_api.main:app --host 127.0.0.1 --port 8000
```

In another terminal, after replay has finished committing:

```powershell
uv run python -m scripts.phase1.extract_postgres transactions --run-id fixture-window-001 --window-end 2026-10-28T01:00:00+00:00
uv run python -m scripts.phase1.extract_postgres customers --run-id fixture-window-001 --window-end 2026-10-28T01:00:00+00:00
uv run python -m scripts.phase1.extract_catalog --run-id catalog-fixture-001
uv run python -m scripts.phase1.verify_phase1
```

Default outputs:

```text
data/
  source_manifests/fixture-v2/{transactions,customers}.json
  checkpoints/{transactions,customers}.json
  bronze/<source>/<run-id>/
    run.json
    attempt-0001/
      batch-000001/part-000.parquet   # SQL, or part-000.jsonl for API
      batch-000001/response.json      # API page envelope
      batch-000001/manifest.json      # verified page completion
    completion.json                  # verified entire-window completion
  errors/<run-id>/invalid-*.json
  probes/phase1_latest.json           # points to an immutable gate report
```

Retry the same run with the same arguments. A failure creates another attempt, and
keeps previous evidence. SQL resumes from its source checkpoint. Catalog retries
acquisition from its first page against the same frozen snapshot. Use a new run ID
for another upper window or page size. `--bronze-root` and `--state-root` allow
isolated SQL experiments. SQL `--fail-at before_manifest` and `--fail-at after_manifest`
inject a crash on the first fetched page; omit the option on recovery.

`completed_manifests()` discovers verified physical page deliveries, which may contain
retry copies. `completed_windows()` discovers verified whole-window completion records;
use their referenced pages for subsequent processing. Incomplete output is excluded.

## Checks

Pure tests skip PostgreSQL integration by default:

```powershell
uv run pytest -q tests/phase0 tests/phase1
uv run ruff check src/ingestion apps/catalog_api scripts/phase1 tests/phase1
```

After schema/role setup, run the database tests (PowerShell):

```powershell
$env:RUN_POSTGRES_TESTS='1'
uv run pytest -q tests/phase0 tests/phase1
```

For CMD, use `set RUN_POSTGRES_TESTS=1` on its own line before pytest. Database tests
use temporary tables for replay/extraction and a disposable permission probe table.
The fixture gate uses the local source tables and running HTTP API. It checks raw
field equality, repeated replay, complete IDs, checkpoint ordering, crash/retry,
transient recovery, non-retried failures and read-only permissions.

## Change inputs deliberately

Copy `config/phase1.json` to a local file under ignored `data/`, set CSV/manifest paths,
logical filenames, a newly registered version, batch ID and aware publication time.
Pass `--config data/my-replay.json` to registration, replay and SQL extraction.
Set `CATALOG_CSV` in `.env` before restarting the API; its tokens use the file checksum
as snapshot version. `CATALOG_BASE_URL` controls the client URL.

Use one frozen snapshot in the simulated source tables and separate source/state
environments for different versions. Do not mix snapshots merely by changing the
config label. Run one replay writer and one extractor per source/state. Complete
replay before extraction; later publication timestamps must be above the prior
window's upper boundary. Concurrent late commits, real CDC, customer changes/deletes,
distributed workers and object-storage completion protocols need additional design.
