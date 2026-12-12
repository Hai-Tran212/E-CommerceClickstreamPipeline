# Reproduce the local project from a fresh checkout

This path uses the committed synthetic fixtures. It needs no downloaded H&M data
and does not reuse another checkout's `.env`, database, checkpoints or warehouse.
The consumer is a reviewer checking sales-line metrics and the reliability of the
pipeline that publishes them. See [the measured handoff record](phase6_gate.md)
for the actual run and scope.

## Architecture and supported questions

```mermaid
flowchart LR
    CSV[Immutable synthetic CSV snapshots] --> SQL[PostgreSQL sales and customers]
    CSV --> API[FastAPI product catalog]
    SQL --> B[Bronze files and completion manifests]
    API --> B
    B --> S[Silver accepted sales and quarantine]
    S --> G[Gold sales fact and four dimensions]
    G --> P[Reconciled publication pointer]
    P --> E[Bounded CSV export and audit]
    E --> BI[Power BI Import report]
```

A single local Python worker runs acquisition, completeness checks, Silver,
quality gates, Gold, reconciliation, and publication in order. This project
supports Sales Value, sales-line counts, known purchasing customers, channel
share, observed repeat activity, and data-quality exposure. Static snapshots do
not establish orders, currency, genuine customer history or a live H&M feed.

## Prerequisites

- Windows PowerShell, Git and Docker Desktop with its Linux engine running.
- Docker Compose supporting `!reset` in override files. The handoff override
  removes host port bindings so the review can run beside an existing lab.
  See [Docker's merge reference](https://docs.docker.com/reference/compose-file/merge/).
- Internet access for a first image/dependency download. Cached Docker layers
  are acceptable; they do not supply source records or database/runtime state.
- Power BI Desktop for report refresh and DAX verification. The container path
  supplies Python 3.11, Java 11, Spark 3.5.7 and Delta 3.3.2; host Java/Spark are
  unnecessary for this route.

Keep existing project state. Use a new checkout and a unique Compose project
name when repeating the clean-state exercise.

## 1. Clone and create local credentials

From a directory where you keep projects:

```powershell
git clone https://github.com/Hai-Tran212/E-CommerceClickstreamPipeline.git ecommerce-handoff
cd ecommerce-handoff
./scripts/phase6/prepare_local_env.ps1
```

The repository root is the folder containing `docker-compose.yaml`; there is no
additional `ecommerce/` directory inside this clone. The helper copies
`.env.example`, generates three separate passwords, and writes ignored `.env`
without displaying secrets. It refuses to overwrite an existing `.env`.

## 2. Build and start the isolated runtime

The following array stores common Docker arguments. Run the remaining commands
in this same PowerShell session and working directory.

```powershell
$composeArgs = @(
    'compose', '-p', 'ecommerce-handoff',
    '-f', 'docker-compose.yaml', '-f', 'docker-compose.handoff.yaml',
    '--profile', 'phase4'
)
& docker @composeArgs config --quiet
& docker @composeArgs build catalog_api
& docker @composeArgs up -d postgres_phase4 catalog_api
& docker @composeArgs run --rm worker python -m scripts.phase4.setup_fixture
```

Expected: configuration/build succeed, services become healthy, and setup prints
`Fixture ready: six sales, three customers`. The helper sets dedicated writer
and extractor roles in this project's PostgreSQL volume. The worker's database
is `ecommerce_phase4`; each Compose project has its own server and volume.

Check the actual API inside its container, without publishing another host port:

```powershell
& docker @composeArgs exec -T catalog_api python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read().decode())"
& docker @composeArgs run --rm --no-deps worker python -c "import fastapi, psycopg, pyspark, delta; print('Locked runtime imports OK')"
```

Expected: API status `ok` with the three-article snapshot, and successful imports.
The image builds from `pyproject.toml` and `uv.lock` using `uv sync --locked`.

## 3. Run sample, then larger

```powershell
& docker @composeArgs run --rm --no-deps worker python -m scripts.phase4.run_pipeline --config config/phase4_sample.json
Get-Content data/phase4/lab/publication.json
& docker @composeArgs run --rm --no-deps worker python -m scripts.phase4.run_pipeline --config config/phase4_larger.json
Get-Content data/phase4/lab/publication.json
```

The first run publishes three accepted lines/value 25. The second includes that
completed transaction window plus three later arrivals: six distinct source
events, five accepted lines, one quarantine, Gold value 40. The sample has a 5%
quarantine threshold; larger deliberately permits 20%, allowing the fixture's
1/6 rejection fraction. These are documented lab policies.

The nine tasks must finish before publication. Spark/Delta initialization and
small-table controls can take several minutes on Docker/Windows. Successful
manifest/publication files, rather than log silence, establish completion.

```powershell
$run = Get-Content data/phase4/lab/workflow/larger-001/completion.json -Raw | ConvertFrom-Json
$run.status
$run.quality.accounting
$run.reconciliation.status
$run.publication.totals
```

Expected: `COMPLETED`, 6 safe distinct events/5 accepted/1 quarantined,
`PASSED` reconciliation, and 5 rows/value 40. Publication timestamps and file
checksums differ from older runs; stable fixture event identities remain equal.

## 4. Export and validate the report

```powershell
& docker @composeArgs run --rm --no-deps worker python -m scripts.phase5.export_report
```

Expected: five Gold CSVs, audit/reason CSVs, ten independent Spark SQL cases,
and checksummed export metadata in `data/phase4/power_bi/larger-001/`.

Open [the PBIP](../reports/phase5/Ecommerce.pbip) or
[the cached PBIX](../reports/phase5/Ecommerce.pbix). Set `ReportDataRoot` through
**Transform data > Edit parameters** to this checkout's absolute export directory,
apply it, and refresh. The committed PBIX initially contains the earlier Phase 5
fixture snapshot; refresh is needed to inspect this new publication and audit.
The fresh-checkout review also tests setting the same parameter in its copied
TMDL before opening Desktop.

Clear slicers. Expect value 40, lines 5, known customers 2, average 8, one customer
active on two dates, channel shares 70%/30%, and Unknown article/customer rates
20%. A newly published handoff run can meet the 24-hour lab target; the historical
Phase 5 snapshot is correctly stale. Audit age is an export-time snapshot.

Run [the actual-model SQL/DAX comparison](power_bi_validation.md#independent-checks)
after refresh. Counts match exactly; fixture report values/ratios use the recorded
precision policy. The exact Silver/Gold reconciliation is independent.

## 5. Inspect record lineage and two recovered failures

```powershell
Get-Content -Raw scripts/phase6/verify_handoff.py |
    & docker @composeArgs run --rm -T --no-deps worker python -
```

Expected: `Phase 6 lineage, retry and two recovered failures: PASSED` and
`data/phase4/phase6/handoff/evidence.json`. This reads actual SQL rows, verified
Bronze pages, pinned Silver/Gold tables, and repeat-run state. It also runs two
explicit lab faults and recovery in separate state: an arrival-count mismatch
and a lossy inner join. The trusted lab pointer remains unchanged.

This verifier preserves its evidence and refuses an existing output directory.
For another independent run, use another fresh checkout/project; the isolated
arrival experiment also binds its original run identity.

Read [record traces](lineage.md), [failure investigations](failure_investigations.md)
and [decisions](decisions.md) to connect the outputs to the underlying behavior.

## Recovery and troubleshooting

| Symptom | Inspect and act |
|---|---|
| Docker cannot connect | Start Docker Desktop's Linux engine; verify `docker version` has a Server section. |
| `!reset` is rejected | Check the installed Compose version and its merge support; the override must remove both inherited host-port lists. |
| Authentication fails on a fresh setup | Confirm all three nonempty passwords exist in this checkout's `.env` before initial database creation. Do not print them into logs. An existing database volume retains its original owner credentials. |
| Imports or Maven downloads fail | Inspect the build/worker log and network access. The locked image includes Java and Python; Delta's first Spark session may need its pinned jars. |
| A run fails | Read its latest `workflow/<run>/attempt-*/status.json`. Preserve output, use the same bound parameters/run ID for a retry, and remove only deliberate failure flags. |
| Run settings changed | Use a new run ID. Do not delete manifests/checkpoints to bypass immutable input/plan checks. |
| Report shows old data | Re-export, check `ReportDataRoot`, refresh, and compare publication ID/time and filters. A CSV refresh alone does not rerun the pipeline. |
| Report loses leading zeros | Promote CSV headers before type changes; keep source IDs as Text. See the typed Power Query expressions in the project. |
| Need historical replay | Follow the isolated backfill and state checks in [the operational guide](phase4_architecture.md#observability-and-backfill). |

When finished, stop this review's services without deleting its evidence:

```powershell
& docker @composeArgs stop postgres_phase4 catalog_api
```

The [handoff record](phase6_gate.md) distinguishes actual measurements from the
remaining personal interview/demo practice. Real source data, secrets, and
runtime files remain local. Full-dataset performance and remote Databricks/cloud
deployment are outside this completed local MVP.
