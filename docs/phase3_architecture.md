# Phase 3: scoped Gold warehouse

Units 3.1–3.7 build on the completed Phase 2 Silver contract. Read the
[star model and key lifecycle](gold_model.md), then the
[metric dictionary](metric_dictionary.md). Runtime is the existing pinned
Spark 3.5.7 / Delta 3.3.2 `silver` extra. No PostgreSQL/Spark dialect equivalence
is assumed.

## Input and population

`config/phase3.json` selects exactly one Silver `completion.json`. The loader
requires a completed `phase2-v1` release and reads `sales`, `articles` and
`customers` at the recorded Delta `versionAsOf`. A release can contain multiple
Bronze transaction windows already selected in Phase 2; Phase 3 always rebuilds
that entire accepted population. No comparison to Bronze physical delivery counts
or a different historical scope is made.

The run plan binds the Silver completion checksum, run ID, complete upstream input
plan (source/window checksums), table paths, versions and key lifecycle. Reusing
a Gold run ID with another plan fails. Moving a whole Silver release tree is
supported: table paths are resolved as `attempt-NNNN/<table>` beside its completion.
Retain all referenced Delta versions; this is a single-writer, local/mounted-file
protocol, not a distributed publication service.

```text
run_gold → run_phase3 → silver_input → read_table(versionAsOf)
  → build_gold → build_dimensions → build_fact
  → dimension uniqueness and date/channel coverage gates
  → join-by-join ID/count/value controls
  → reconcile → reconciliation.json
  → actual foreign-key and mapping validation
  → write_tables (5 independent Delta transactions)
  → pinned readback → repeat reconciliation/reference gates
  → quality.json → completion.json
```

## Audit and publication

Every attempt lives under `data/phase3/gold/<run-id>/attempt-NNNN/`. The
`reconciliation.json` records UTC check time, exact source/window plan, Silver and
Gold row/value totals, differences, missing/extra ID counts and bounded samples,
per-event payload differences, key defects and invalid line counts. Values are
exact decimal strings. The audit records observed transaction source versions;
mixed source versions block publication. Empty populations have no observed
version; their exact upstream release remains bound by the input plan. Per-event
comparisons also catch swapped prices or source
references that totals and identity-set comparisons alone would miss.

Failed reconciliation is written before raising. Earlier failures, such as
duplicate dimension keys, and partial writes produce `failure.json` and no
completion. Retry takes a new attempt. Nothing overwrites a completed release;
consumers only follow `completion.json` and pinned table versions. There is no
mutable global "latest" data pointer or cross-table Delta transaction. A consumer
keeps its previous successful completion until explicitly selecting another.

The deliberate inner-join regression removes the missing-article event, measures
one missing ID and value 15, blocks publication and verifies that the trusted
five-row release remains readable. Recovery without the injected bug rebuilds all
five tables under `attempt-0002`. A separate injected crash writes the first Delta
table and proves that partial output stays unpublished.

## Run

From `ecommerce/`, on a supported native Java 11/17 and Python setup:

```powershell
uv sync --extra silver --group dev
uv run --extra silver python -m scripts.phase3.run_gold --config config/phase3.json --run-id gold-fixture-001
```

Change `silver_completion` to the actual completed Silver release. The sample
configuration selects the previously verified Phase 1 Bronze → Phase 2 release.
No source API or PostgreSQL process is needed to consume that release.

For the Windows host, reuse the Phase 2 Linux image (build it as documented in
[Phase 2 setup](phase2_architecture.md) if absent):

```powershell
docker run --rm --mount "type=bind,source=D:/tranh/Documents/Study/PersProject,target=/workspace" --mount "type=volume,source=ecommerce-phase2-ivy,target=/root/.ivy2" -w /workspace/ecommerce ecommerce-phase2:local python -m scripts.phase3.run_gold --config config/phase3.json --run-id gold-fixture-001
docker run --rm --mount "type=bind,source=D:/tranh/Documents/Study/PersProject,target=/workspace" --mount "type=volume,source=ecommerce-phase2-ivy,target=/root/.ivy2" -w /workspace/ecommerce -e RUN_SPARK_TESTS=1 ecommerce-phase2:local python -m pytest -q tests/phase3
docker run --rm --mount "type=bind,source=D:/tranh/Documents/Study/PersProject,target=/workspace" --mount "type=volume,source=ecommerce-phase2-ivy,target=/root/.ivy2" -w /workspace/ecommerce ecommerce-phase2:local python -m scripts.phase3.verify_phase3
```

Adapt the host mount path to the checkout. The verification command creates its
own synthetic Bronze and real Silver/Gold Delta releases; it never edits existing
source data. `data/probes/phase3_latest.json` points to its immutable `gate.json`.
This probe is verification evidence, not a warehouse publication pointer.

The test suite covers empty populations, calendar gaps, unexpected/missing
channels, duplicate lookups, Unknown repair, identity/value corruption,
publication failure, retries and metric/ranking examples. On Databricks supply
the existing managed `spark` and accessible `/Volumes` paths to `run_phase3`;
do not start the OSS local session. Local fixtures establish no remote execution
or full-dataset performance claim.
