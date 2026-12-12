# Engineering decisions

These records describe the implemented behavior and its supporting evidence.
They consolidate the project's current choices; they are not a claim that each
record was written before implementation. Practice assumptions are labelled.

## DEC-001 — Simulate separate SQL and catalog sources

- **Context:** the supplied transactions/customers/articles are static CSV snapshots.
- **Alternatives:** read every CSV directly in Spark; or simulate SQL event/customer extraction and HTTP catalog paging.
- **Decision:** replay transactions/customers into PostgreSQL and serve the article snapshot through FastAPI.
- **Reason:** exercise two acquisition boundaries, permissions, cursors, paging and recovery on reproducible inputs.
- **Consequence:** additional setup is required; synthetic publication timestamps do not establish real source updates or CDC.
- **Evidence:** [ownership](component_ownership.md), [source contract](source_contract.md), [source setup](../scripts/phase4/setup_fixture.py), and [clean-checkout run](phase6_gate.md).
- **Revisit when:** an actual upstream interface and change contract are available.

## DEC-002 — Identify source occurrences, not matching business values

- **Context:** the transaction file has no unique event/order identifier; two equal-looking rows can represent separate occurrences.
- **Alternatives:** hash business values; infer an order from customer/date; or identify file-version/row position.
- **Decision:** hash registered dataset version, logical filename and zero-based parsed row number. Collapse identical technical deliveries by that identity; report conflicting payloads.
- **Reason:** retries reuse identity while distinct original occurrences remain distinct.
- **Consequence:** versions and file ordering must be immutable; changing/reordering bytes requires a new registered version.
- **Evidence:** [identity implementation](../scripts/phase0/source_identity.py), [Silver identity handling](../src/silver/identity.py), and the retained equal-value rows in [lineage](lineage.md).
- **Revisit when:** the source supplies a stable event identifier and correction/deletion semantics.

## DEC-003 — Advance paired cursors only after verified completion

- **Context:** multiple records can share an availability timestamp; a crash can leave partial output.
- **Alternatives:** timestamp-only paging; advance state before writing; or use a stable timestamp/ID pair with completion evidence.
- **Decision:** order extraction by `(available_at, source_record_id)` and publish verified pages before advancing the checkpoint.
- **Reason:** tie-breaking prevents timestamp-boundary loss; incomplete output cannot masquerade as a completed window.
- **Consequence:** the lab commits monotonic replay batches before extraction and runs one worker per state. It does not solve concurrent late commits or genuine CDC.
- **Evidence:** [PostgreSQL extraction](../src/ingestion/postgres.py), [Bronze protocol](../src/ingestion/bronze.py), [source constraints](source_constraints.md), and [retry/state evidence](phase6_gate.md).
- **Revisit when:** source visibility can change behind a saved cursor or distributed workers are required.

## DEC-004 — Join exact string identifiers through unique lookups

- **Context:** an article such as `0007` is an identifier with significant leading zeros.
- **Alternatives:** numeric conversion; fuzzy product matching; or exact text keys with uniqueness checks.
- **Decision:** preserve source IDs as text, require unique lookup identities and validate each join's effect on accepted IDs/count/value.
- **Reason:** numeric coercion can change identity; duplicate lookup rows can multiply sales.
- **Consequence:** unmatched context remains explicit and requires Unknown handling rather than inferred matches.
- **Evidence:** [Silver joins](../src/silver/integration.py), [Gold joins](../src/gold/model.py), [dimension controls](../src/gold/controls.py), and [the lossy-join investigation](failure_investigations.md).
- **Revisit when:** a documented upstream identity migration or approved matching contract exists.

## DEC-005 — Parse strict dates and preserve exact warehouse decimals

- **Context:** raw source price strings can have 21 fractional positions. Invalid dates/prices also occur in controlled fixtures.
- **Alternatives:** floating-point price parsing; early rounding; permissive date inference; or validated exact types.
- **Decision:** retain raw input, parse the accepted price contract to `DECIMAL(28,21)`, size totals to `DECIMAL(38,21)`, and validate strict source dates.
- **Reason:** accepted identities and exact sums must reconcile without hiding rounding or parse failures.
- **Consequence:** representation and arithmetic constraints are explicit. Four-place Power BI fixed decimal is independently adequate only for the tested two-place-price fixture.
- **Evidence:** [source measurement and contract](source_contract.md), [schemas](../src/silver/schemas.py), [classification](../src/silver/transform.py), and [report precision policy](power_bi_validation.md).
- **Revisit when:** a source version exceeds the measured numeric contract or reporting requires higher precision.

## DEC-006 — Separate rejection, identity conflicts and optional warnings

- **Context:** negative/malformed prices affect accepted-event meaning, while an absent optional description does not invalidate a sale.
- **Alternatives:** reject every incomplete row; silently coerce invalid values; or retain separate exception categories.
- **Decision:** quarantine business-invalid events with all rejection reasons, isolate identity/lookup conflicts, and measure optional-attribute warnings separately.
- **Reason:** one rejected event may have multiple reasons; warning counts must not become a false event-rejection denominator.
- **Consequence:** raw receipt, accepted facts and quarantine have different populations. Count/value reconciliation compares the same accepted population, not the raw six-line price sum.
- **Evidence:** [quality rules](dq_rules.md), [Silver report](../src/silver/pipeline.py), [fixture expectations](fixture_expectations.md), and the 6-source/5-accepted/1-rejected [handoff record](phase6_gate.md).
- **Revisit when:** a real consumer supplies different validity/severity rules. Fixture thresholds are practice assumptions.

## DEC-007 — Preserve valid missing lookups with real Unknown members

- **Context:** valid sales can reference a customer/article absent from a selected snapshot.
- **Alternatives:** inner joins, discarded sales or fabricated known members.
- **Decision:** use unique left joins and an actual dimension member with surrogate `-1`; keep original reference IDs in facts and rebuild the complete star per release.
- **Reason:** missing descriptions must not remove valid events or their value. A late lookup can repair a mapping without creating another sale.
- **Consequence:** sorted-key surrogates are release-local and can shift when members change; facts and dimensions from different releases must not be mixed.
- **Evidence:** [key lifecycle](gold_model.md), [Gold builder](../src/gold/model.py), [late-lookup acceptance evidence](phase3_gate.md), and [actual Unknown traces](lineage.md).
- **Revisit when:** incremental dimensions require a persistent key registry or genuine historical attributes are available.

## DEC-008 — Use measures supported by the source and explicit filter scopes

- **Context:** the snapshots do not establish orders, currency or channel business labels.
- **Alternatives:** infer Orders/AOV/revenue labels; use ambiguous share/repeat definitions; or publish bounded neutral metrics.
- **Decision:** report source-unit Sales Value, accepted transaction lines, known customers, all-channel share and selected-period activity on two distinct dates.
- **Reason:** a measure is meaningful only with a defined population, denominator, Unknown policy and empty behavior.
- **Consequence:** distinct customer counts are nonadditive; two lines on one day do not imply repeat dates or two orders. Date/article/customer filters remain in the channel denominator.
- **Evidence:** [metric dictionary](metric_dictionary.md), [implemented measures](../reports/phase5/Ecommerce.SemanticModel/definition/tables/fact_sales_transactions.tmdl), and [100 SQL/DAX checks](power_bi_validation.md).
- **Revisit when:** trustworthy new fields or consumer requirements support another measure contract.

## DEC-009 — Validate a single-worker local deployment

- **Context:** this is a learning/portfolio project with a measured local runtime.
- **Alternatives:** introduce an external orchestrator/cloud before verifying the data contract; or run a fixed, inspectable local DAG first.
- **Decision:** use Docker Compose, locked Python dependencies, local Spark/Delta and a sequential worker with explicit gates, attempts and publication evidence.
- **Reason:** real SQL/API acquisition, scheduled execution, recovery and backfill can be inspected at a bounded scope.
- **Consequence:** the scheduler is one-shot and must stay alive; no distributed lock, cloud deployment or full-data throughput is claimed. The handoff uses a separate Compose project and removes host ports.
- **Evidence:** [operations](phase4_architecture.md), [executed Phase 4 gate](phase4_gate.md), [container definition](../Dockerfile.phase4), and [fresh handoff](phase6_gate.md).
- **Revisit when:** recurring durable scheduling, concurrent writers, object storage or remote deployment is actually required.

## DEC-010 — Import one publication and expose independent audit state

- **Context:** consumers need trusted sales even when a later attempt fails.
- **Alternatives:** discover arbitrary latest files; mix releases; or query a live endpoint that the project has not deployed.
- **Decision:** load checksum-bound, version-pinned Gold tables, export a bounded snapshot for Power BI Import, and expose trusted publication separately from the selected attempted-run audit.
- **Reason:** slicer calculations must share one fact/dimension release; a failed attempt must not replace trusted data or make an old publication appear fresh.
- **Consequence:** exporting and refreshing are separate steps. Audit is a publication-wide snapshot and is disconnected from sales slicers. Numeric conversion has its own report precision policy.
- **Evidence:** [Gold loader](../src/gold/metrics.py), [exporter](../scripts/phase5/export_report.py), [report guide](phase5_reporting.md), and [blocked-attempt recovery](failure_investigations.md).
- **Revisit when:** a supported source endpoint, refresh SLA and tested precision policy justify another connection mode.
