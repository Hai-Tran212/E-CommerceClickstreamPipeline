# Fixture Expectations

This document is the Phase 0, Unit 0.7 oracle: the expected answer calculated from small, controlled inputs before implementing the validation and warehouse pipeline. Results below are expectations, not claims that Silver or Gold has been built.

**Vocabulary:** a fixture is controlled test input; an oracle is an independently known answer; a delivery is one arrival; an event is the occurrence identified by a source ID. Quarantine preserves rejected events and their reasons. Unknown mapping preserves valid sales whose descriptive lookup is missing.

## Inputs and scope

All files are synthetic practice data, not H&M source records. Read IDs as exact strings so article `0001` remains `0001`.

| Scenario | Transaction deliveries | Customer lookup | Article lookup |
| --- | --- | --- | --- |
| Baseline | [transactions.csv](../tests/fixtures/phase2/transactions.csv) | [customers.csv](../tests/fixtures/phase2/customers.csv) | [articles.csv](../tests/fixtures/phase2/articles.csv) |
| Extended quality cases | Baseline plus [transactions_extra.csv](../tests/fixtures/phase0/transactions_extra.csv), appended in file order | Baseline customer lookup | Baseline article lookup |
| Late lookup arrival | Same extended deliveries | [customers_after_arrival.csv](../tests/fixtures/phase0/customers_after_arrival.csv) | [articles_after_arrival.csv](../tests/fixtures/phase0/articles_after_arrival.csv) |

The late-arrival files are complete replacement practice snapshots for the lookup refresh experiment. Reprocess the existing events against them; they are not additional sales deliveries. Keep the supplied baseline files unchanged.

## Baseline rules

These are practice rules, not verified H&M business requirements.

1. Require nonempty source event and article IDs, a date that strictly parses as `YYYY-MM-DD`, and a finite, nonnegative Decimal price.
2. Count the first delivery of an immutable event once. A repeated ID with an identical payload is a technical retry. Different IDs remain separate events even when business values match.
3. Preserve otherwise valid sales with missing customer or article lookup records. Map their descriptive context to Unknown and retain the raw reference ID.
4. An existing article with a blank `detail_desc` produces a completeness warning. It does not invalidate a sale.
5. For this extended exercise, accept channel codes `1` and `2`; quarantine other codes as `UNEXPECTED_CHANNEL`. This is an explicit practice policy. The observed codes alone do not establish a real business rule or their meanings.
6. Preserve raw input and all applicable rejection reasons. One event failing two rules is one quarantined event with two reasons.
7. Accepted Sales Value sums only accepted distinct events, using exact Decimal arithmetic and no assumed currency. Accepted Transaction Lines count those same events.

The accounting below assumes nonblank stable IDs and identical payloads on retries. Missing IDs and conflicting payloads require additional policies; the Unit 0.6 `keep_first()` function does not validate or resolve them.

## Baseline delivery classification

Customer keys are `c001` and `c002`; article keys are `0001` and `0002`. Article `0002` exists but has a blank description. `c999` and `0999` are nonblank references missing from their respective lookups.

Mappings for quarantined events describe lookup observations only. Quarantined events contribute no Gold fact row or Sales Value.

| Delivery | Source ID | Outcome | Reasons / warnings | Customer mapping | Article mapping | Added lines | Added Sales Value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `tx001` | Accepted | None | `c001` | `0001` | 1 | 10.00 |
| 2 | `tx002` | Accepted | Different ID from `tx001`, despite matching business values | `c001` | `0001` | 1 | 10.00 |
| 3 | `tx001` | Retry | Identical repeat of delivery 1 | Same event as delivery 1 | Same event as delivery 1 | 0 | 0.00 |
| 4 | `tx003` | Accepted | `MISSING_ARTICLE_LOOKUP` | `c001` | Unknown; raw ID `0999` retained | 1 | 15.00 |
| 5 | `tx004` | Accepted | `MISSING_CUSTOMER_LOOKUP` | Unknown; raw ID `c999` retained | `0001` | 1 | 20.00 |
| 6 | `tx005` | Quarantine | `INVALID_DATE`: raw date is `not-a-date` | `c002` | `0001` | 0 | 0.00 |
| 7 | `tx006` | Quarantine | `INVALID_PRICE`: raw price is `not-a-number`; also `MISSING_DETAIL_DESC` warning | `c002` | `0002` | 0 | 0.00 |
| 8 | `tx007` | Accepted | `MISSING_DETAIL_DESC` warning | `c002` | `0002` | 1 | 5.00 |

### Baseline totals

| Measurement | Expected answer |
| --- | --- |
| Deliveries, excluding header | 8 |
| Distinct event IDs | 7 |
| Extra retry deliveries | 1 |
| Accepted distinct events | 5: `tx001`, `tx002`, `tx003`, `tx004`, `tx007` |
| Quarantined distinct events | 2: `tx005`, `tx006` |
| Expected Gold fact rows | 5 |
| Accepted Sales Value | 60.00 |
| Accepted events mapped to Unknown customer | 1: `tx004` |
| Accepted events mapped to Unknown article | 1: `tx003` |
| Accepted events with missing-description warning | 1: `tx007` |
| Known Purchasing Customers | 2: `c001`, `c002`; exclude Unknown |

The known-customer count is a supplementary workbook measure, distinct from Transaction Lines. Do not count quarantined events or Unknown as additional known purchasers.

Hand calculation:

```text
Deliveries:       8 = 7 distinct events + 1 extra delivery
Distinct events:  7 = 5 accepted + 2 quarantined
Gold rows:        5 = 5 accepted events
Sales Value:      10.00 + 10.00 + 15.00 + 20.00 + 5.00 = 60.00
```

`tx002` contributes another 10.00 because it is a separate occurrence. The retry of `tx001` contributes nothing extra. Missing descriptive lookups do not remove the 15.00 or 20.00 sales.

## Extended quality cases

Append the three records from `transactions_extra.csv` after the eight baseline deliveries. Their source IDs are new and nonblank. This extension has no conflicting-ID cases.

| Delivery | Source ID | Raw date | Raw price | Channel | Expected outcome | Rejection reasons | Added lines | Added Sales Value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | `tx008` | `2026-10-01` | Empty string | `1` | Quarantine | `MISSING_PRICE`; distinguish blank from malformed price | 0 | 0.00 |
| 10 | `tx009` | `not-a-date` | `not-a-number` | `2` | Quarantine | Both `INVALID_DATE` and `INVALID_PRICE`; one rejected event | 0 | 0.00 |
| 11 | `tx010` | `2026-10-01` | `7.00` | `99` | Quarantine under the chosen practice policy | `UNEXPECTED_CHANNEL` | 0 | 0.00 |

These three records use known customer `c001` and article `0001`. Their rejections are independent of lookup completeness.

### Extended totals before lookup arrival

| Measurement | Expected answer |
| --- | --- |
| Deliveries | 11 |
| Distinct event IDs | 10 |
| Extra retry deliveries | 1 |
| Accepted distinct events | 5; same accepted IDs as baseline |
| Quarantined distinct events | 5: `tx005`, `tx006`, `tx008`, `tx009`, `tx010` |
| Rejection reasons across quarantined events | 6; `tx009` has two reasons |
| Expected Gold fact rows | 5 |
| Accepted Sales Value | 60.00 |
| Accepted events mapped to Unknown customer | 1 |
| Accepted events mapped to Unknown article | 1 |
| Accepted events with missing-description warning | 1 |
| Known Purchasing Customers | 2 |

```text
11 deliveries = 10 distinct events + 1 extra delivery
10 distinct events = 5 accepted + 5 quarantined
5 accepted events = 5 expected Gold fact rows
Accepted Sales Value = 60.00
```

The number of rejection reasons is not the number of rejected events. Warnings are counted separately from rejection reasons.

## Late customer and article arrival

Refresh the lookups with the complete after-arrival snapshots. The article snapshot adds `0999` with a description; the customer snapshot adds `c999`. Existing records remain, including article `0002` with its blank description.

Reprocess or rebuild the affected mappings using the same event identities. The existing `tx003` fact resolves from Unknown article to `0999`; `tx004` resolves from Unknown customer to `c999`. Do not insert another sale for either lookup arrival.

| Measurement | Before refresh | Expected after refresh |
| --- | --- | --- |
| Accepted distinct events | 5 | 5 |
| Quarantined distinct events | 5 | 5 |
| Gold fact rows | 5 | 5 |
| Accepted Sales Value | 60.00 | 60.00 |
| Facts mapped to Unknown article | 1 | 0 |
| Facts mapped to Unknown customer | 1 | 0 |
| Accepted missing-description warnings | 1 | 1; article `0002` is unchanged |
| Known Purchasing Customers | 2 | 3; `c999` is now known |

This is a lookup-refresh expectation for later implementation. An unchanged transaction extraction cursor alone does not refresh existing fact mappings; the later pipeline must explicitly rebuild or update affected facts.

## Required-case coverage

| Unit 0.7 case | Evidence in this oracle |
| --- | --- |
| Separate occurrences with matching business values | `tx001` and `tx002` both retained |
| Identical technical retry | Third baseline delivery of `tx001` |
| Missing article lookup | `tx003` remains accepted with Unknown article |
| Missing customer lookup | `tx004` remains accepted with Unknown customer |
| Empty and unparseable price | `tx008` versus `tx006` |
| Invalid date | `tx005` |
| Multiple rejection reasons on one event | `tx009` |
| Unexpected channel and explicit severity | `tx010`, quarantine practice policy |
| Existing article missing optional description | Article `0002`; accepted `tx007` has a warning |
| Late dimension arrival | After-arrival lookup snapshots resolve `tx003` and `tx004` without changing lines or value |

## Later implementation checks

Compare the future pipeline output with these precomputed classifications and totals. Preserve raw values and all rejection reasons, compare event IDs as well as counts, and verify that rerunning the same inputs does not add fact rows or value. Keep the oracle independent of the implementation being checked.
