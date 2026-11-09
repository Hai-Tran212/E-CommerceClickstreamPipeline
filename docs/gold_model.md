# Gold model and key lifecycle (Units 3.1–3.4)

One `fact_sales_transactions` row is one accepted, technically deduplicated
source sales-line occurrence from a selected completed Silver release. Two
different source IDs with identical business fields remain two purchases.

```mermaid
erDiagram
    dim_dates ||--o{ fact_sales_transactions : date_key
    dim_channels ||--o{ fact_sales_transactions : channel_key
    dim_customers ||--o{ fact_sales_transactions : customer_key
    dim_articles ||--o{ fact_sales_transactions : article_key
```

| Column | Role and meaning |
|---|---|
| source_record_id | Unique, nonblank lineage identity within the selected source version |
| date_key, channel_key, customer_key, article_key | Warehouse identities, foreign keys to dimensions in the same release |
| transaction_count | Additive integer 1; counts transaction lines |
| sales_value | Additive exact accepted price, DECIMAL(28,21); totals DECIMAL(38,21) |
| customer_id, article_id, sales_channel_id, transaction_date | Original source references for diagnosis and remapping |
| _source_version, _source_file, _source_record_id | Source lineage carried from Silver when present |

Descriptions live in dimensions. Customer/article snapshots describe the selected
snapshot, not historical attributes at purchase time. Known purchasing customers
are a distinct count, never an additive fact column.

Every dimension has a real Unknown row with surrogate `-1` and null business key.
Article and channel labels on that row say `Unknown`. Missing article/customer
lookups map to `-1` through left joins while their original IDs remain in the fact.
Null/blank source lookup IDs are forbidden in known dimension records.

Article/customer keys are sorted-business-key row numbers cast to BIGINT. The
whole star is rebuilt together for each release. Never append facts referring to
keys from another release. A new article sorting before an old one can shift keys;
joining releases on surrogate keys is invalid. Use business keys when comparing
releases. A persisted key registry would be required for incremental loading.

Dates use integer YYYYMMDD and include every day between the minimum and maximum
accepted date, including days with no sales. Attributes are calendar year/month,
quarter and day of month; week attributes are omitted. Empty accepted input has
only the Unknown date and channel rows; no artificial reporting range is inferred.

Channels use the accepted numeric code as the positive BIGINT surrogate. Labels
are `Channel 1` and `Channel 2` with explicit unverified business provenance.
Silver currently rejects other codes. Gold rejects unaccepted codes as well;
uncovered dates/channels are defects and block publication instead of silently
mapping accepted data to Unknown. Changing accepted codes requires an explicit
contract update in both layers.

The builder checks business and surrogate uniqueness, one Unknown per dimension,
positive known keys, calendar gaps and YYYYMMDD consistency before fact joins.
It verifies date/channel coverage and compares event identity multisets, row counts
and exact values after each of the four joins. Duplicate lookups fail before they
can multiply sales. Applying DISTINCT to the fact would conceal the defect and
could remove valid purchases.

A late snapshot is repaired by rebuilding all dimensions and facts from the same
accepted population. The regression test adds the missing article/customer and
checks that Unknown mappings disappear while event identities and values remain.
