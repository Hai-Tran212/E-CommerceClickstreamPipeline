# Phase 2: scoped Silver releases

The implementation covers Units 2.1–2.7 using native PySpark transformations and
Delta Lake. See [quality rules](dq_rules.md). The local learner walkthrough is
under the Git-ignored `docs/private/phase2/` directory.

Execution is sequential:

```text
run_silver.main
→ local_session
→ run_phase2
→ selected_pages / input_plan
→ read_inputs → read_sql → read_catalog → expand_catalog
→ build_silver
→ resolve_identity (transactions, then articles, then customers)
→ type_customers → classify_transactions
→ enrich_sales → assert_same_sales
→ quality_metrics → hierarchy_metrics
→ write_tables
→ quality.json → completion.json
```

`selected_pages` verifies the exact window completion chain and checksums using
Phase 1, then reads only the referenced files. Windows-style relative manifest
paths are supported after copying the whole Bronze tree to Linux. Top-level
configured paths must be changed to the actual mounted paths. Orphan/incomplete
pages do not enter the input population. JSON API pages are read as whole text,
parsed with an explicit envelope schema, checked for version/count, then expanded
with `posexplode` to retain their item offset. Expanded rows retain the raw article
fields and page path/offset; the full envelope stays in Bronze, avoiding a copy of
every page for each article. API lineage refers to the original
response file and page completion time; this is not an article business-update
timestamp. SQL lineage retains the original extraction metadata.

The driver inspects small manifests/page metadata and bounded aggregate results.
Spark reads transactions directly; there is no large pandas load, Python UDF or
full-table collect. Identity grouping and winner windows require shuffles and
sorts. Reused event/classification/lookup/enriched frames are persisted and always
unpersisted. Local shuffle counts are deliberately small for fixtures; remote
runtime tuning belongs to the measured workload.

The snapshot policy is explicit frozen selection, not “latest ingestion wins.”
After conflict detection, identical retries choose a deterministic delivery using
the parsed ingestion instant, run ID, file, source/item offset and full-row final
tie-breaker. Completely identical ties produce identical outputs. Separate IDs
with identical business values remain separate purchases.

Lookup keys are checked before exact left joins. Presence markers distinguish
an absent entity from its blank optional attributes. Accepted ID multisets, counts
and exact values are checked before publication. Classification attributes remain
columns on one article row; the candidate product-type/group relationship is
profiled within the selected snapshot. No universal hierarchy is inferred from a
small sample. Gold surrogate keys and Unknown member `-1` belong to Phase 3.

## Write and recovery contract

A release is a **complete rebuild of explicitly selected windows**, stored under
`<root>/silver/<run-id>/attempt-NNNN/`. It never overwrites a previous release or
claims to contain transaction windows absent from its configuration. All seven
tables are Delta. The final `completion.json` is written only after every table
and quality report succeeds. A failed attempt stays unpublished; retry uses a new
attempt. Consumers must follow completion table paths and `versionAsOf` references,
not glob attempt directories. There is no multi-table Delta transaction.

`run.json` binds one release ID to a contract version and completion/page-manifest
checksums. Changing inputs requires a new run ID. Same-ID retries of a completed
release reuse its immutable references. A fresh release ID recomputes everything;
the verification command compares every table in both directions with `exceptAll`.
Retain completed release files and Delta versions while consumers reference them.

`scripts.phase2.merge_events` separately maintains an incremental **raw immutable
event ledger**, including business-invalid events. Incoming identities must be
unique/nonblank; the CLI refuses identity exceptions before inserting. Existing
same-ID raw payloads/version are checked before MERGE, then only unmatched events
are inserted. History is preserved, identical retries add nothing, conflicts
abort. One source version and one writer per ledger. Quarantine is still a Silver
release output, not a reason to erase the raw event from the ledger.

The ledger does not automatically feed the release builder and does not refresh
old lookup attributes. For this phase, select all required Bronze windows and the
replacement complete lookup snapshots, then build a fresh release. This refresh
can resolve missing references without adding sales. Incremental enriched-sales
maintenance, corrections, deletes, SCD history and distributed writers need a
separate contract.

## Run

From `ecommerce/`, a supported Java 11/17 installation is needed for the pinned
Spark 3.5.7 / Delta 3.3.2 OSS runtime:

```powershell
uv sync --extra silver --group dev
uv run --extra silver python -m scripts.phase2.run_silver --config config/phase2.json --run-id silver-fixture-001
uv run --extra silver python -m scripts.phase2.merge_events --config config/phase2.json --ledger data/phase2/event-ledger
$env:RUN_SPARK_TESTS='1'
uv run --extra silver pytest -q tests/phase2
uv run --extra silver python -m scripts.phase2.verify_phase2
```

The verification command creates isolated synthetic Bronze using the existing
completion writer. It does not modify Phase 1 source tables or existing Bronze.
The fixture reproduces the independent Phase 0 oracle: 11 deliveries, 10 safe
events, one retry, five accepted, five quarantined, six rejection reasons, Sales
Value 60. Both missing-reference counts are one; description completeness is 1/2.
It forces fresh Delta rebuilds, demonstrates the inner-join loss, refreshes late
lookups, and verifies incremental retry/insertion/conflict behavior.

On Windows the included Linux container avoids native Hadoop/Java path issues:

```powershell
docker build -f Dockerfile.phase2 -t ecommerce-phase2:local .
docker run --rm --mount "type=bind,source=D:/tranh/Documents/Study/PersProject,target=/workspace" --mount "type=volume,source=ecommerce-phase2-ivy,target=/root/.ivy2" -w /workspace/ecommerce -e RUN_SPARK_TESTS=1 ecommerce-phase2:local python -m pytest -q tests/phase2
docker run --rm --mount "type=bind,source=D:/tranh/Documents/Study/PersProject,target=/workspace" --mount "type=volume,source=ecommerce-phase2-ivy,target=/root/.ivy2" -w /workspace/ecommerce ecommerce-phase2:local
```

Adapt the host mount path to your checkout. The first Spark launch downloads Delta
JARs from Maven; the named volume caches them. Docker build context contains only
the Dockerfile, pyproject and lockfile, excluding data, `.env` and private notes.

For Databricks classic compute, use the existing `spark`, upload source modules
and completed fixture data to an accessible location, configure real `/Volumes`
paths and call `run_phase2(spark, config, output_root, run_id)`. Do not create an OSS
local session or install a competing PySpark over the managed runtime. Driver
Python and Spark must both access the selected mounted storage. This path needs
remote execution evidence before claiming Databricks validation. Local verification
does not establish full-data performance.

Runtime references: [Spark 3.5.7 functions](https://spark.apache.org/docs/3.5.7/api/python/reference/pyspark.sql/functions.html),
[Delta setup](https://docs.delta.io/quick-start/),
[Delta merge contract](https://docs.delta.io/delta-update/).
