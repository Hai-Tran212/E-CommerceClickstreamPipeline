# Source Profile - Samples and Complete Files

## Sample scope and method

This report records the completed Phase 0, Unit 0.3 measurements. Start with [profile_source.py](../scripts/phase0/profile_source.py), the simplified learning script that prints sample and full-file checks. Historical full-file results, JSON, and fingerprints were produced by an earlier reference implementation that is no longer present in this checkout. The local JSON remains under ignored `data/profile/`; the current learning script does not regenerate that historical report or its fingerprints. The first three sections preserve the earlier sample results. See the [data dictionary](data_dictionary.md) for planned target types and the [source contract](source_contract.md) for identity rules and supported metrics.

Each file was read from `data/raw/` with `nrows=1000`, `dtype="string"`, and `keep_default_na=False`. These are the first 1,000 rows of each file, not random samples or full-file results. All loaded columns have pandas string dtype; date and numeric conversions are separate checks.

| Source | Rows checked | Columns |
| --- | --- | --- |
| `transactions_train.csv` | 1000 | 5 |
| `articles.csv` | 1000 | 25 |
| `customers.csv` | 1000 | 7 |

## How to read the measurements

- **Blank:** an empty string or a value containing only whitespace, checked after trimming spaces.
- **Rate:** count divided by rows in the stated scope, displayed here as a percentage.
- **Repeated value count:** occurrences after the first occurrence of each value within one column. These counts include blank strings and do not mean entire rows are duplicated.
- **Distinct nonblank keys:** different identifier values after excluding blanks.
- **Extra nonblank key occurrences:** repeated identifier occurrences after the first, excluding blanks.
- **Repeated row occurrences:** occurrences after the first of an identical complete row, using every loaded column.
- **Nonblank parse failure:** a nonblank value that could not be interpreted as the requested number or date.

For example, a column containing `A, A, A, B` has two distinct values and two repeated value occurrences. Repeated categories, dates, and foreign keys are often expected.

## 1. Transactions

Source: `data/raw/transactions_train.csv`. Sample: **1,000 rows and 5 columns**.

### Column measurements

| Column | Blank count | Blank rate | Repeated value count | Repeated value rate |
| --- | --- | --- | --- | --- |
| `t_dat` | 0 | 0.0% | 999 | 99.9% |
| `customer_id` | 0 | 0.0% | 698 | 69.8% |
| `article_id` | 0 | 0.0% | 185 | 18.5% |
| `price` | 0 | 0.0% | 871 | 87.1% |
| `sales_channel_id` | 0 | 0.0% | 998 | 99.8% |

### Price and date parsing

| Measurement | Result |
| --- | --- |
| Successfully parsed numeric prices | 1000 |
| Nonblank price parse failures | 0 |
| Minimum parsed price | 0.0031864406779661 |
| Maximum parsed price | 0.1677966101694915 |
| Blank dates | 0 |
| Successfully parsed dates | 1000 |
| Nonblank date parse failures | 0 |
| Earliest parsed date | 2018-09-20 00:00:00 |
| Latest parsed date | 2018-09-20 00:00:00 |
| Repeated complete row occurrences | 94 |

Dates were parsed using `%Y-%m-%d`. The price range is an exploratory numeric measurement; it does not establish a currency, business validity, or exact monetary precision.

### Sales channel frequencies

Distinct channel codes: **2**.

| Channel code | Rows |
| --- | --- |
| `2` | 716 |
| `1` | 284 |

These measurements describe channel codes; their business meanings still need to be confirmed.

### Observations

- The sampled transactions all have the same date: **2018-09-20**. This sample cannot describe the full dataset's date coverage.
- There are **94 extra occurrences of complete repeated rows**. Matching business fields alone do not prove a replay or an invalid purchase; this result does not justify deleting those rows.
- All sampled prices and dates parsed successfully. Successful parsing alone does not prove that values satisfy business rules.

## 2. Articles

Source: `data/raw/articles.csv`. Sample: **1,000 rows and 25 columns**.

### Identifier and row checks

Identifier: `article_id`.

| Measurement | Result |
| --- | --- |
| Blank key count | 0 |
| Distinct nonblank keys | 1000 |
| Extra nonblank key occurrences | 0 |
| Repeated complete row occurrences | 0 |

### Column measurements

| Column | Blank count | Blank rate | Repeated value count | Repeated value rate |
| --- | --- | --- | --- | --- |
| `article_id` | 0 | 0.0% | 0 | 0.0% |
| `product_code` | 0 | 0.0% | 732 | 73.2% |
| `prod_name` | 0 | 0.0% | 679 | 67.9% |
| `product_type_no` | 0 | 0.0% | 954 | 95.4% |
| `product_type_name` | 0 | 0.0% | 955 | 95.5% |
| `product_group_name` | 0 | 0.0% | 988 | 98.8% |
| `graphical_appearance_no` | 0 | 0.0% | 976 | 97.6% |
| `graphical_appearance_name` | 0 | 0.0% | 976 | 97.6% |
| `colour_group_code` | 0 | 0.0% | 958 | 95.8% |
| `colour_group_name` | 0 | 0.0% | 958 | 95.8% |
| `perceived_colour_value_id` | 0 | 0.0% | 993 | 99.3% |
| `perceived_colour_value_name` | 0 | 0.0% | 993 | 99.3% |
| `perceived_colour_master_id` | 0 | 0.0% | 983 | 98.3% |
| `perceived_colour_master_name` | 0 | 0.0% | 983 | 98.3% |
| `department_no` | 0 | 0.0% | 924 | 92.4% |
| `department_name` | 0 | 0.0% | 934 | 93.4% |
| `index_code` | 0 | 0.0% | 991 | 99.1% |
| `index_name` | 0 | 0.0% | 991 | 99.1% |
| `index_group_no` | 0 | 0.0% | 995 | 99.5% |
| `index_group_name` | 0 | 0.0% | 995 | 99.5% |
| `section_no` | 0 | 0.0% | 972 | 97.2% |
| `section_name` | 0 | 0.0% | 972 | 97.2% |
| `garment_group_no` | 0 | 0.0% | 985 | 98.5% |
| `garment_group_name` | 0 | 0.0% | 985 | 98.5% |
| `detail_desc` | 0 | 0.0% | 741 | 74.1% |

### Observations

The sampled article identifiers are nonblank and unique, and no sampled column contains blanks. The full-file checks below confirm identifier uniqueness and reveal blanks that this sample missed. Repeated product attributes do not imply repeated article identifiers.

## 3. Customers

Source: `data/raw/customers.csv`. Sample: **1,000 rows and 7 columns**.

### Identifier and row checks

Identifier: `customer_id`.

| Measurement | Result |
| --- | --- |
| Blank key count | 0 |
| Distinct nonblank keys | 1000 |
| Extra nonblank key occurrences | 0 |
| Repeated complete row occurrences | 0 |

### Column measurements

| Column | Blank count | Blank rate | Repeated value count | Repeated value rate |
| --- | --- | --- | --- | --- |
| `customer_id` | 0 | 0.0% | 0 | 0.0% |
| `FN` | 678 | 67.8% | 998 | 99.8% |
| `Active` | 687 | 68.7% | 998 | 99.8% |
| `club_member_status` | 5 | 0.5% | 997 | 99.7% |
| `fashion_news_frequency` | 11 | 1.1% | 997 | 99.7% |
| `age` | 15 | 1.5% | 938 | 93.8% |
| `postal_code` | 0 | 0.0% | 95 | 9.5% |

### Observations

The sampled customer identifiers are nonblank and unique. However, `Active` is blank in **687 rows (68.7%)**, and `FN` is blank in **678 rows (67.8%)**. Other blanks occur in `age`, `fashion_news_frequency`, and `club_member_status`. The meaning of a blank flag must be confirmed before assigning it a value such as false.

<!-- FULL_PROFILE_START -->
## Full-file measurements

Measured at (UTC): 2026-10-20T09:32:47.525240+00:00.
Runtime: Python 3.11.13; pandas 3.0.6.

Recheck counts, blanks, keys, parsing, ranges, and channel frequencies from `ecommerce/` using the current learning script:

```cmd
uv run python scripts/phase0/profile_source.py
```

The table and JSON below are historical outputs of the earlier reference implementation. The current script prints core measurements; it does not regenerate that JSON, file fingerprints, or the Markdown report automatically.

Chunk size: 100,000 parsed CSV records. Headers are excluded; quoted multiline fields remain one record. All columns are loaded as strings, with `keep_default_na=False`.

Blank means empty or whitespace-only. Rates below are total blank counts divided by total file rows, rather than averages of chunk rates. Raw files are unchanged.

The machine-readable results, including fresh sample checks, are saved in `data/profile/source_profile.json` (ignored source-derived data). An SHA-256 fingerprint identifies each measured file's bytes; the provider's dataset version has not been verified.

| Source | Full parsed record count | Columns |
| --- | --- | --- |
| `transactions_train.csv` | 31,788,324 | 5 |
| `articles.csv` | 105,542 | 25 |
| `customers.csv` | 1,371,980 | 7 |

### Full file: transactions_train.csv

- Size: 3,488,002,253 bytes.
- File modification time (UTC): 2026-10-11T12:54:40.153950+00:00.
- SHA-256: `fff5e3b35c1b26016aa0bf2231be9525bc766eed32c94f1653420b465aef84fa`.
- Loaded dtype: pandas string for every column.

| Column | Blank count | Blank rate |
| --- | --- | --- |
| `t_dat` | 0 | 0.0000% |
| `customer_id` | 0 | 0.0000% |
| `article_id` | 0 | 0.0000% |
| `price` | 0 | 0.0000% |
| `sales_channel_id` | 0 | 0.0000% |

| Transaction measurement | Result |
| --- | --- |
| Parsed dates | 31788324 |
| Nonblank date parse failures | 0 |
| Earliest parsed date | 2018-09-20T00:00:00 |
| Latest parsed date | 2020-09-22T00:00:00 |
| Parsed numeric prices | 31788324 |
| Nonblank price parse failures | 0 |
| Nonfinite parsed prices | 0 |
| Minimum finite parsed price | 1.694915254237288e-05 |
| Maximum finite parsed price | 0.5915254237288136 |
| Maximum written fractional digits (plain decimals) | 20 |
| Numeric prices outside plain decimal notation | 6 |

Dates use `%Y-%m-%d`. Numeric price ranges are exploratory floating-point values, not exact monetary reconciliation. Written fractional digits describe raw decimal strings, not a chosen warehouse precision or scale.

#### Full-file channel frequencies

| Raw channel code | Rows |
| --- | --- |
| `1` | 9,408,462 |
| `2` | 22,379,862 |

Channel meanings and price currency are not established by these measurements. Transaction article/customer IDs may repeat and are not treated as unique transaction keys.

Fresh first-1,000-row check: **94** extra occurrences of identical complete rows. This is sample scope.

### Full file: articles.csv

- Size: 36,127,865 bytes.
- File modification time (UTC): 2026-10-11T12:27:57.378129+00:00.
- SHA-256: `25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b`.
- Loaded dtype: pandas string for every column.

| Column | Blank count | Blank rate |
| --- | --- | --- |
| `article_id` | 0 | 0.0000% |
| `product_code` | 0 | 0.0000% |
| `prod_name` | 0 | 0.0000% |
| `product_type_no` | 0 | 0.0000% |
| `product_type_name` | 0 | 0.0000% |
| `product_group_name` | 0 | 0.0000% |
| `graphical_appearance_no` | 0 | 0.0000% |
| `graphical_appearance_name` | 0 | 0.0000% |
| `colour_group_code` | 0 | 0.0000% |
| `colour_group_name` | 0 | 0.0000% |
| `perceived_colour_value_id` | 0 | 0.0000% |
| `perceived_colour_value_name` | 0 | 0.0000% |
| `perceived_colour_master_id` | 0 | 0.0000% |
| `perceived_colour_master_name` | 0 | 0.0000% |
| `department_no` | 0 | 0.0000% |
| `department_name` | 0 | 0.0000% |
| `index_code` | 0 | 0.0000% |
| `index_name` | 0 | 0.0000% |
| `index_group_no` | 0 | 0.0000% |
| `index_group_name` | 0 | 0.0000% |
| `section_no` | 0 | 0.0000% |
| `section_name` | 0 | 0.0000% |
| `garment_group_no` | 0 | 0.0000% |
| `garment_group_name` | 0 | 0.0000% |
| `detail_desc` | 416 | 0.3942% |

Identifier: `article_id`. Nonblank identifiers are compared exactly; their stored values are not trimmed.

| Identifier measurement | Count |
| --- | --- |
| Blank keys | 0 |
| Distinct nonblank keys | 105,542 |
| Extra nonblank-key occurrences | 0 |

The key set is shared across chunks. A repeated identifier in a later chunk is therefore included in this check.

Fresh first-1,000-row check: **0** extra occurrences of identical complete rows. This is sample scope.

### Full file: customers.csv

- Size: 207,135,859 bytes.
- File modification time (UTC): 2026-10-11T12:27:59.171919+00:00.
- SHA-256: `abf3450c37ee1c16124e0d3379371153f5371148742efdcfe44c97c0445df6b2`.
- Loaded dtype: pandas string for every column.

| Column | Blank count | Blank rate |
| --- | --- | --- |
| `customer_id` | 0 | 0.0000% |
| `FN` | 895,050 | 65.2378% |
| `Active` | 907,576 | 66.1508% |
| `club_member_status` | 6,062 | 0.4418% |
| `fashion_news_frequency` | 16,009 | 1.1669% |
| `age` | 15,861 | 1.1561% |
| `postal_code` | 0 | 0.0000% |

Identifier: `customer_id`. Nonblank identifiers are compared exactly; their stored values are not trimmed.

| Identifier measurement | Count |
| --- | --- |
| Blank keys | 0 |
| Distinct nonblank keys | 1,371,980 |
| Extra nonblank-key occurrences | 0 |

The key set is shared across chunks. A repeated identifier in a later chunk is therefore included in this check.

Fresh first-1,000-row check: **0** extra occurrences of identical complete rows. This is sample scope.

A full-file transaction business-tuple duplicate count is intentionally not computed: storing every transaction tuple would defeat this bounded-chunk exercise. No purchases are deleted or deduplicated.

<!-- FULL_PROFILE_END -->

## Investigation findings

These notes separate measured observations from possible explanations. A remaining business question is documented rather than answered by guessing.

### 1. Did the first sample represent the complete transaction date coverage?

**Observation:** the sample contained only `2018-09-20`. The complete `31,788,324`-record file spans `2018-09-20` through `2020-09-22`. All transaction dates parsed, and none were blank.

**Conclusion:** the first 1,000 records were insufficient to describe date coverage. The full scan establishes the observed endpoints, but does not prove that every date within the interval is present.

**Accepted profiling practice:** label every result with its sample or full-file scope.

### 2. Are the entity identifiers actually nonblank and unique?

**Observation:** the complete article file has `105,542` rows and `105,542` distinct nonblank article IDs. The complete customer file has `1,371,980` rows and `1,371,980` distinct nonblank customer IDs. Both have zero blank IDs and zero extra nonblank-key occurrences.

**Conclusion:** identifiers are nonblank and unique within these measured local snapshots. This does not prove that every transaction reference matches an entity; referential integrity is a separate check.

**Assumption to carry into Unit 0.4:** one article/customer identifier identifies one entity record in each supplied snapshot. The observed uniqueness supports that assumption.

### 3. Does zero missing article data in the sample mean the full file is complete?

**Observation:** the sample had no blank article fields. The complete file contains `416` blank `detail_desc` values, or approximately `0.3942%` of article rows. Other article columns have zero blanks under the stated definition.

**Conclusion:** the first sample missed an actual missing-value pattern.

**Business question still open:** is a description optional, and should missing enrichment affect later presentation or quality reporting? No article is removed during profiling.

### 4. Do blank customer flags mean false?

An additional complete-file pandas `value_counts()` check of the four columns below is saved in `data/profile/source_investigation.json`. It uses the same string loading and missing-value settings as the main scan.

| Column | Exact raw value | Full-file rows |
| --- | --- | --- |
| `FN` | Empty string | 895,050 |
| `FN` | `1.0` | 476,930 |
| `Active` | Empty string | 907,576 |
| `Active` | `1.0` | 464,404 |
| `club_member_status` | `ACTIVE` | 1,272,491 |
| `club_member_status` | `PRE-CREATE` | 92,960 |
| `club_member_status` | Empty string | 6,062 |
| `club_member_status` | `LEFT CLUB` | 467 |
| `fashion_news_frequency` | `NONE` | 877,711 |
| `fashion_news_frequency` | `Regularly` | 477,416 |
| `fashion_news_frequency` | Empty string | 16,009 |
| `fashion_news_frequency` | `Monthly` | 842 |
| `fashion_news_frequency` | `None` | 2 |

**Observation:** only blanks and `1.0` occur in the two flag columns. The full-file blank rates are approximately `65.2378%` for `FN` and `66.1508%` for `Active`.

**Explanation A:** the export may encode false as an empty field.

**Explanation B:** the export may leave unknown or unrecorded values empty.

**Distinguishing check:** obtain the provider's field dictionary or export rules. A data-only frequency check cannot distinguish those meanings.

**Conclusion:** the observed domain is known; the blank semantics remain unverified. Preserve the raw values until an explicit source contract resolves this.

To reproduce an individual column investigation with pandas, use this pattern inside a chunk loop:

```python
from collections import Counter

counts = Counter()
# For each chunk read with the profiler's existing string settings:
counts.update(chunk["FN"].value_counts().to_dict())
```

Keep `counts` outside the loop so frequencies accumulate across the complete file. Repeat for the other columns above. The main profiler's blank counts independently agree with this investigation.

### 5. Are `NONE` and `None` the same category?

**Observation:** `fashion_news_frequency` contains both spellings, alongside actual empty strings. Because `keep_default_na=False` is used, the literal category values remain text rather than being automatically treated as missing.

**Possible explanation:** the capitalization difference may be an export inconsistency. The measurements alone do not confirm equivalent business meanings.

**Distinguishing check:** compare the source's category definitions and approved normalization rules. Preserve both raw spellings during profiling.

### 6. Should the 94 repeated sample transaction rows be deleted?

**Observation:** the first 1,000 transaction records contain `94` extra occurrences of matching complete business rows.

**Explanation A:** a customer may legitimately buy the same article more than once with the same recorded date, price, and channel.

**Explanation B:** an upstream export or delivery process may have copied a purchase.

**Distinguishing check:** examine original transaction identifiers or upstream delivery/export provenance if available. The five supplied business columns cannot distinguish the explanations. Unit 0.4 introduces stable identity for each supplied source-row occurrence; it does not retroactively prove whether an upstream purchase was duplicated.

**Accepted profiling practice:** retain every source row. These 94 occurrences are sample measurements, not a full-file transaction duplicate count.

### 7. Can every price be parsed, and is rounding to two places justified?

**Observation:** all `31,788,324` price values parsed numerically, with zero blanks, zero nonblank parse failures, and zero nonfinite values. Ordinary decimal strings have up to `20` written fractional digits. Six numerically parseable prices use a form outside the profiler's ordinary decimal pattern.

**Conclusion:** numeric parseability is established for these files. It does not establish a currency, business acceptability, or exact financial precision. The finite numeric range is exploratory; raw strings remain available.

**Next-unit implication:** Unit 0.4 must consider exact decimal representation before choosing a warehouse type. A two-place decimal type cannot be assumed to preserve the source values.

## Observation, assumption, and accepted practice

- **Observation:** an outcome measured from these particular source files, such as 416 blank descriptions.
- **Assumption:** a proposed interpretation requiring evidence, such as treating each article ID as one snapshot entity.
- **Accepted profiling practice:** preserve raw source values, keep scope labels, and avoid deleting transactions based on matching business fields. These practices do not establish new business validation rules.

## Unit 0.3 completion

- All three files have sample and complete-file profiles with columns, loaded types, row counts, blank counts, and blank rates.
- Entity-key uniqueness is checked across the complete article and customer files.
- Complete transaction date coverage, parse failures, price range/notation, and channel frequencies are recorded.
- Local file fingerprints, runtime versions, and a reproduction command are recorded.
- Investigation questions have evidence, conclusions or explicit limits, and distinguishing checks for competing explanations.
- Regression checks pass for chunk boundaries, unequal chunk sizes, multiline CSV records, identifier preservation, parse failures, empty files, and nonfinite prices.

The Unit 0.3 profiling work is complete. Unverified business meanings remain documented questions for the source contract; they are not silently converted into cleaning rules.

Next in the phase plan: **Unit 0.4 - Define row meaning and identity**, including the data dictionary and source contract.
