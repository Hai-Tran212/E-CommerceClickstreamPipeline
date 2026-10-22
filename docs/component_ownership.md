# Component Ownership

This is a planned architecture note for the learning project. Folder existence and a proposed executable name do not mean a production component has been implemented. Phase 0 scripts are learning probes; Phase 1 builds replay and ingestion.

**Vocabulary:** a component is a part with one responsibility; an interface is how another component communicates with it; a boundary is where that communication happens.

## Data flow and planned executables

```text
transaction/customer CSVs
    -> src/replay/load_transactions.py and load_customers.py [planned]
    -> PostgreSQL source tables
    -> src/ingestion/extract_transactions.py and extract_customers.py [planned]
    -> completed Bronze file batches

articles.csv
    -> apps/catalog_api/main.py [planned simulated HTTP API]
    -> src/ingestion/extract_catalog.py [planned HTTP client]
    -> completed Bronze file batches

Bronze -> notebooks/ Silver validation -> SQL/Spark Gold model -> Power BI
```

Names above are proposed entry points; reconcile them with Phase 1 when implementing. SQL and HTTP provide different source interfaces even though both simulations start from static CSVs.

## Ownership table

| Component | Input | Responsibility | Output / interface |
| --- | --- | --- | --- |
| Replay | Transaction and customer CSV snapshots | Publish records to PostgreSQL in controlled batches with stable identity and simulated metadata | PostgreSQL source tables; SQL interface |
| Catalog API | Frozen article CSV snapshot | Serve article details and ordered pages through HTTP | Validated HTTP responses |
| Ingestion | PostgreSQL queries and Catalog HTTP responses | Extract pages, preserve raw evidence, and track completed progress | Completed Bronze batches and checkpoints |
| Silver | Bronze records | Parse, validate, separate retries/rejections, and record lookup warnings | Accepted events, quarantine, quality evidence |
| Gold | Accepted events and descriptive lookups | Build the reporting grain and preserve accepted sale counts/value through joins | Facts, dimensions, reconciled measures |
| Power BI | Gold reporting model | Present agreed metrics and filters | Reports for the proposed consumer |
| Phase 0 probes | Small inputs or source files | Teach profiling, identity, SQL connectivity, and technical deduplication | Measurements and learning tests |

Reading the CSV directly in ingestion would bypass the SQL extraction boundary: source constraints, network connectivity, transaction visibility, and composite cursor pagination would no longer be exercised. Price-quality rules belong in the documented validation boundary for this simulation; replay preserves raw text.

## Practice purpose assumptions

These are proposals to give the exercise a consumer, not facts from the CSVs:

- Consumer: a retail analyst reviewing daily activity by sales date, article, and channel.
- Questions: how do Transaction Lines and Sales Value change by date; which articles contribute value; how does activity differ by channel code?
- Measures: accepted source sales-line count and sum of accepted source prices, without assuming currency or order boundaries.
- Freshness: daily reporting is the practice assumption. Publication deadline, timezone, source cutoff, and acceptable delay still require agreement before scheduling.

The learner should explain why each boundary exists and identify which component handles a failed HTTP request versus an invalid price. This note supplies an architecture artifact; it does not establish independent understanding.
