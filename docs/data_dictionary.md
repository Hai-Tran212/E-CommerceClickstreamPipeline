# Data Dictionary

This dictionary covers the 37 source columns: 5 transaction, 7 customer, and 25 article columns. Original column names are preserved. Planned synthetic metadata is documented in a separate section.

Target types describe the **planned validated representation**. Raw source values are preserved before conversion. These entries document design decisions; they do not mean the conversions or validation rules have already been implemented.

See the [source profile](source_profile.md) for measurements and the [source contract](source_contract.md) for row meaning and identity.

## How to read this dictionary

- **Origin:** `Source` means the field is supplied by a CSV; `Synthetic` means the pipeline creates it.
- **Raw → target type:** how source text is intended to be represented after validation.
- **Nullable:** the proposed target representation permits a missing value.
- **Observed:** a result measured during profiling, rather than a business requirement.
- **Proposed rule:** a practice policy to implement and test later. Unless labelled as an observation, validation rules below are proposed policies.
- **Not verified:** a meaning or rule still needs confirmation. A plausible interpretation is not sufficient evidence.

Identifiers and category codes remain strings, even when they contain only digits. Preserve their exact values, including leading zeros. Repeated category codes and transaction references are expected; uniqueness applies only where explicitly stated.

## Transactions

**Source:** `transactions_train.csv`  
**Grain:** one supplied source sales-line occurrence.

| Column | Origin | Raw → target type | Meaning | Proposed rule / uncertainty |
| --- | --- | --- | --- | --- |
| `t_dat` | Source | Text → date | Date associated with the source sales line; no time of day supplied | Required; must parse as `YYYY-MM-DD` |
| `customer_id` | Source | Text → string | Reference to a customer | Required; preserve exact identifier; values may repeat |
| `article_id` | Source | Text → string | Reference to an article | Required; preserve leading zeros; values may repeat |
| `price` | Source | Text → DECIMAL(22, 21) | Source sales-line value; currency not verified | Required, parseable, finite, and nonnegative; measured representation fits this snapshot without rounding |
| `sales_channel_id` | Source | Text → string | Code identifying the sales channel | Observed codes: `1` and `2`; meanings and treatment of unexpected codes not verified |

**Finite** excludes `NaN` and infinity. **Nonnegative** means greater than or equal to zero.

The CSV does not supply a unique event identifier. The planned synthetic `source_record_id` is defined in the source contract and documented in [Planned Synthetic Metadata](#planned-synthetic-metadata).

### Price representation evidence

- Scope: complete `transactions_train.csv`, 31,788,324 rows; results reported from the learner's run.
- Script: [measure_price_precision.py](../scripts/phase0/measure_price_precision.py).
- Command from `ecommerce/`: `uv run python scripts/phase0/measure_price_precision.py`
- Maximum integer positions reserved: 1.
- Maximum fractional positions: 21.
- Unparseable or nonfinite values excluded: 0.
- Proposed target: `DECIMAL(22, 21)`, preserving measured source values without rounding.
- Currency remains unverified.

**Precision** is the total digit capacity; **scale** is the number of fractional positions. The measurement reserves at least one integer position. Here, precision is `1 + 21 = 22` and scale is `21`. The script measures finite Decimal values directly from raw strings, including scientific notation.

This type is selected for individual values in the measured snapshot. A new source version must be checked again; out-of-range or extra-scale values must not be silently rounded. Exact aggregate sums need a separately sized accumulator and output type because totals can require more integer positions than individual prices.

The target applies after validation. The planned Phase 1 source table and Bronze preserve raw price text so invalid fixture values can still be inspected and classified later.

## Customers

**Source:** `customers.csv`  
**Grain:** one customer record in the supplied customer snapshot.

| Column | Origin | Raw → target type | Meaning | Proposed rule / uncertainty |
| --- | --- | --- | --- | --- |
| `customer_id` | Source | Text → string | Identifier of a customer in the supplied snapshot | Required; unique within this snapshot, as observed in the full-file profile |
| `FN` | Source | Text → string | Meaning not verified | Preserve raw values; observed values are blank and `1.0`; blank meaning not verified |
| `Active` | Source | Text → string | Source field named Active; exact meaning not verified | Preserve raw values; observed values are blank and `1.0`; do not assume blank means false |
| `club_member_status` | Source | Text → string | Source membership-status label | Blanks observed; preserve raw values; missing-value policy pending |
| `fashion_news_frequency` | Source | Text → string | Source label for fashion-news frequency | Blanks observed; preserve original spelling and case; normalization policy pending |
| `age` | Source | Text → nullable integer | Customer age recorded by the source | Blanks observed; allow null; require an integer when present; valid age range not verified |
| `postal_code` | Source | Text → string | Source field labelled postal code | Preserve source text; format and encoding not verified |

Literal values such as `NONE` and `None` in `fashion_news_frequency` are source categories. Their spelling alone does not establish that they should become null. Similarly, blank flags must not automatically become `False`.

## Articles

**Source:** `articles.csv`  
**Grain:** one article record in the supplied catalog snapshot.

Code/name pairs describe a source category and its label. The descriptions below follow the supplied field names; detailed category definitions and relationships between category levels are not verified.

| Column | Origin | Raw → target type | Meaning | Proposed rule / uncertainty |
| --- | --- | --- | --- | --- |
| `article_id` | Source | Text → string | Identifier of an article in the supplied snapshot | Required; unique within this snapshot, as observed in the full-file profile; preserve leading zeros |
| `product_code` | Source | Text → string | Source product code associated with the article | Preserve exact code; relationship to article identity and uniqueness not verified |
| `prod_name` | Source | Text → string | Source product name | Preserve source label; do not use the name as a unique identifier |
| `product_type_no` | Source | Text → string | Source product-type code | Preserve exact code; detailed code definitions not verified |
| `product_type_name` | Source | Text → string | Source label for the product type | Preserve source label |
| `product_group_name` | Source | Text → string | Source product-group label | Preserve source label; grouping rules not verified |
| `graphical_appearance_no` | Source | Text → string | Source graphical-appearance code | Preserve exact code; detailed code definitions not verified |
| `graphical_appearance_name` | Source | Text → string | Source label for graphical appearance | Preserve source label |
| `colour_group_code` | Source | Text → string | Source colour-group code | Preserve exact code; detailed code definitions not verified |
| `colour_group_name` | Source | Text → string | Source label for the colour group | Preserve source label |
| `perceived_colour_value_id` | Source | Text → string | Source perceived-colour-value category code | Preserve exact code; classification meaning not verified |
| `perceived_colour_value_name` | Source | Text → string | Source label for perceived colour value | Preserve source label; classification meaning not verified |
| `perceived_colour_master_id` | Source | Text → string | Source perceived-colour-master category code | Preserve exact code; classification meaning not verified |
| `perceived_colour_master_name` | Source | Text → string | Source label for perceived colour master | Preserve source label; classification meaning not verified |
| `department_no` | Source | Text → string | Source department code | Preserve exact code; detailed code definitions not verified |
| `department_name` | Source | Text → string | Source department label | Preserve source label |
| `index_code` | Source | Text → string | Source index-category code | Preserve exact code; category meaning not verified |
| `index_name` | Source | Text → string | Source label for the index category | Preserve source label; category meaning not verified |
| `index_group_no` | Source | Text → string | Source index-group code | Preserve exact code; category meaning not verified |
| `index_group_name` | Source | Text → string | Source label for the index group | Preserve source label; category meaning not verified |
| `section_no` | Source | Text → string | Source section code | Preserve exact code; detailed code definitions not verified |
| `section_name` | Source | Text → string | Source section label | Preserve source label |
| `garment_group_no` | Source | Text → string | Source garment-group code | Preserve exact code; detailed code definitions not verified |
| `garment_group_name` | Source | Text → string | Source label for the garment group | Preserve source label |
| `detail_desc` | Source | Text → nullable string | Detailed article description | Observed: 416 blanks in the complete file; allow missing description with a warning |

Only `detail_desc` contained blanks in the complete article profile. This observation does not establish that every other descriptive field must always be present. Their future missing-value policies remain open; preserve raw evidence rather than silently filling or rejecting values.

## Planned Synthetic Metadata

These fields are created or assigned by the pipeline and are absent from the source CSVs. They describe provenance and simulated publication, rather than additional source business facts.

**Provenance** means where a record came from. A **batch** is a group processed together. A **cursor** is the last position read when extracting ordered pages.

| Field | Origin | Applies to | Target type | Purpose | Rule |
| --- | --- | --- | --- | --- | --- |
| `source_record_id` | Synthetic | Transactions | String | Identify one source sales-line occurrence | Required; generated by `source_id(dataset_version, source_file, source_row_number)`; unchanged on retry; unique per stored occurrence |
| `dataset_version` | Synthetic | Transaction replay configuration or source-version manifest | String | Identify the fixed source version used for identity generation | Required identity input; keep unchanged on retry; register a new version when source content or record order changes |
| `source_file` | Synthetic | Transactions | String | Identify the logical source file | Required; use a consistent name such as `transactions_train.csv`; exclude machine-specific directory paths |
| `source_row_number` | Synthetic | Transactions | Nonnegative integer; PostgreSQL BIGINT | Locate the parsed record within its fixed file version | Required; zero-based; exclude the header; continue across chunks; a quoted multiline record counts once |
| `replay_batch_id` | Synthetic | Transactions and Customers | String | Identify the controlled replay batch that published a record | Required; shared by records in the same batch; retain the batch identity when retrying that batch; not an event ID or order ID |
| `available_at` | Synthetic | Transactions | Timestamp with timezone | Record simulated replay availability for transaction extraction | Required; record an unambiguous instant using UTC; preserve the original value for an already published immutable occurrence; order pages by `(available_at, source_record_id)` |
| `updated_at` | Synthetic | Customers | Timestamp with timezone | Record the simulated customer update time used for extraction | Required; record an unambiguous instant using UTC; an identical retry does not create a new update; order pages by `(updated_at, customer_id)` |

`dataset_version` must be retained in replay configuration or a source-version manifest so IDs can be reproduced. Documenting it here does not require adding a new column to the Phase 1 teaching schema.

`t_dat` is the source sales date. `available_at` is simulated publication time. Customer `updated_at` is also simulated; the CSV snapshot does not provide a true customer change history. Publication ordering and timestamp ties are exercised in Unit 0.5 and implemented in Phase 1.

## Open business questions

- What do `FN`, `Active`, and blank flags mean?
- What do the channel codes mean, and how should unexpected codes be classified?
- What are the valid age range, customer missing-value policies, and category definitions?
- What is the price currency or unit, and are corrections, refunds, or other source changes possible?

These questions remain explicit rather than being filled with assumptions. Supported metrics and the immutable replay assumption are documented in the [source contract](source_contract.md).
