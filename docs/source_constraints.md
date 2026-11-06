# Source constraint boundary

The Phase 1 PostgreSQL source is a replay simulator. Business values remain raw text so ingestion can preserve them and Silver can inspect parse failures. Identity and publication metadata are constrained at the source boundary.

## Tables and schema files

Apply these files in order with `uv run python -m scripts.phase1.apply_source_schema`:

1. `sql/001_source_transactions.sql` creates the raw transactions table.
2. `sql/002_source_customers.sql` creates the raw customer snapshot table.
3. `sql/003_source_cursor_indexes.sql` creates the two extraction access indexes.

Setup is repeatable and does not delete data. `IF NOT EXISTS` skips an existing object; it does not migrate or prove the shape of an existing object. Integration tests inspect the actual customer columns and index definitions. A deliberate schema change needs a new reviewed migration, not silently replacing a populated table.

`customer_id` identifies one customer in this supplied snapshot. `updated_at` is simulated publication metadata; it does not reconstruct historical customer changes. This unit creates the customer table but does not implement the full customer replay loader.

## CSV-to-database names

| CSV field | PostgreSQL column | Source type |
|---|---|---|
| `customer_id` | `customer_id` | TEXT primary key |
| `FN` | `fn` | nullable TEXT |
| `Active` | `active` | nullable TEXT |
| `club_member_status` | `club_member_status` | nullable TEXT |
| `fashion_news_frequency` | `fashion_news_frequency` | nullable TEXT |
| `age` | `age` | nullable TEXT |
| `postal_code` | `postal_code` | nullable TEXT |

The database names are intentionally lowercase. Later extraction can restore the CSV spelling with `SELECT fn AS "FN", active AS "Active" ...`. Quoted aliases preserve the requested case; no flag values are converted to booleans.

## Rule-location decisions

| Rule or condition | Location and policy | Reason / expected probe |
|---|---|---|
| Duplicate stored transaction ID | Source primary key rejects the INSERT | Two stored rows cannot share the event identity; SQLSTATE 23505 |
| Duplicate customer ID | Source primary key rejects the INSERT | One row per customer in the snapshot; SQLSTATE 23505 |
| SQL NULL identity | Source primary key rejects the INSERT | A stored record needs identity; SQLSTATE 23502 |
| SQL NULL availability/update time or replay batch | Source NOT NULL rejects the INSERT | Required publication metadata must exist; SQLSTATE 23502 |
| Same transaction ID and equal business payload on replay | Loader accepts identical retry without another INSERT | Primary key alone does not distinguish a retry from a conflict |
| Same transaction ID and different business payload | Loader reports conflict and rolls back its chunk | Do not overwrite an immutable event or silently ignore the change |
| Raw price/date that fails business parsing | Source/Bronze retain text; Silver applies parse/quality rules | Raw `bad-price` / `not-a-date` remain inspectable |
| Blank customer age | Source preserves `''`; validated Silver age can be nullable | Missing age does not invalidate the identity |
| Nonblank malformed age | Source preserves text; Silver classifies the parse failure | Integer target in the dictionary applies after validation |
| Blank `FN` / `Active` or literal `NONE` / `None` category | Preserve exact raw value; interpretation requires a policy | Blank is not automatically False; category spelling is not SQL NULL |
| Missing article description | Completeness warning under the agreed project policy | Keep an otherwise valid sale |
| Missing article/customer lookup reference | Preserve raw reference; later lookup/quality policy handles it | Snapshots may be incomplete or arrive separately |

There are no source foreign keys to article/customer lookups in this simulation. The catalog API is not a parent table maintained transactionally in PostgreSQL. Even though customers have a PostgreSQL table, synchronizing its snapshot with every sale is not guaranteed by the source contract.

PRIMARY KEY rejects SQL NULL and duplicates; it does not by itself reject an empty string or whitespace. Any additional nonblank identity policy must be explicit. NOT NULL also allows an empty string. Business validation is not fully implemented merely by choosing these constraints.

## Indexes and future SQL extraction

| Index | Table | Ordered columns |
|---|---|---|
| `sales_cursor` | `source.sales_transactions` | `(available_at, source_record_id)` |
| `customers_cursor` | `source.customers` | `(updated_at, customer_id)` |

The timestamp groups publication time; the ID breaks ties deterministically. Unit 1.3 must use matching cursor predicates and `ORDER BY` columns. Customers and transactions will have separate progress state.

These are ordinary B-tree indexes, not new uniqueness constraints. An index costs storage/write work and offers an access path; it does not force PostgreSQL to choose an index scan. A sequential scan can be appropriate for a tiny fixture.

## Inspectable evidence

Run `uv run python -m scripts.phase1.check_source_constraints` after schema setup. It creates two session-local temporary tables with `LIKE ... INCLUDING ALL`, loads the synthetic customer fixture, performs expected failures inside isolated transactions, and checks retained raw values. Temporary tables disappear when the connection closes.

`LIKE` does not copy foreign keys, so the probe also verifies that the actual source tables have no foreign keys before using the clones. It never inserts probe data into the real source tables.

The report is saved under ignored runtime output at `data/probes/source_constraints.json`. It records seven expected database rejections with SQLSTATE and five accepted raw-value cases. Tests also compare the real source rows before and after setup/probes.
