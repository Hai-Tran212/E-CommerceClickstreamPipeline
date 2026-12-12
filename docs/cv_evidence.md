# Evidence-backed CV drafts

These bullets describe verified project capabilities. The repository and this
handoff include AI-assisted implementation and writing. Use a personal-authorship
claim only for work you actually performed and can explain; running assisted code
is not independent implementation experience or production operation.

## Three concise drafts

- Built a local retail data-engineering lab with Python, PostgreSQL, FastAPI,
  PySpark and Delta Lake, replaying SQL/API source snapshots into validated
  Bronze/Silver/Gold outputs with stable source-occurrence identities.
- Verified six synthetic source events through quality classification into five
  accepted sales lines and one quarantine; recovered controlled acquisition and
  join failures while preserving accepted identities and exact Sales Value 40.
- Delivered two editable Power BI report pages and independently validated ten
  measures under ten filter contexts, with all 100 SQL/DAX comparisons passing.

## Evidence and what each claim establishes

| Claim | Inspectable evidence | Boundary |
|---|---|---|
| Executed SQL/API and Spark/Delta stack | [Container definition](../Dockerfile.phase4), [source setup](../scripts/phase4/setup_fixture.py), [fresh-checkout gate](phase6_gate.md) | Local Docker; simulated interfaces over static snapshots |
| Six source occurrences, five accepted, one rejected | [Synthetic inputs](../tests/fixtures/phase4/transactions.csv), [lineage](lineage.md), [measured controls](phase6_validation.json) | The 6/5/1 counts refer to this fixture, not the full H&M dataset |
| Exact accepted value and recovery | [Two investigations](failure_investigations.md), [verification script](../scripts/phase6/verify_handoff.py), [saved evidence](phase6_validation.json) | Exact comparison within the accepted population; injected lab faults |
| Two report pages and 100 comparisons | [Power BI project](../reports/phase5/Ecommerce.pbip), [Phase 5 validation](power_bi_validation.md), [fresh report verification](phase6_gate.md) | Bounded fixture Import model and stated numeric policy |
| Real-source sample validation, if discussed | [Historical real H&M sample results](real_sample_validation.md) | Separate 1,000-transaction sample, 302 customers, 815 articles; no full-dataset execution claim |

The source's full-file profiling measurements are not a claim that the warehouse
processed all source rows. Likewise, saved PBIX bytes are not in-memory engine
size, and a single refresh duration is not a throughput or improvement benchmark.

## Prepare to defend a bullet

For each chosen bullet, name the component you personally changed or verified,
explain one alternative from [the decisions](decisions.md), and reproduce a small
case from [the demo route](demo.md). Describe the contribution accurately before
using the draft on a CV. No personal rehearsal, independent authorship or external
reviewer feedback is asserted by this automated handoff.
