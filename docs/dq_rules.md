# Silver data-quality contract

Scope: selected completed Bronze windows, one frozen version per source. These
are training policies, not verified retail business rules. IDs remain exact
strings, including leading zeros. No fuzzy matching or implicit trimming of IDs.

| Rule / reason | Condition | Severity / population | Why |
|---|---|---|---|
| `MISSING_ID` | Null, empty or whitespace-only source/entity ID | Identity-exception delivery | No stable identity; keep every affected delivery |
| `IMMUTABLE_ID_CONFLICT` | Same ID has different source business fields | Identity-exception delivery | Preserve all versions; arrival recency does not establish truth |
| `INVALID_DATE` | Missing, invalid calendar date, or spelling other than YYYY-MM-DD | Reject distinct safe event | Cannot report by a valid sales date |
| `MISSING_ARTICLE_ID` | Null/blank article reference | Reject distinct safe event | Required product identity missing |
| `MISSING_PRICE` | Null/blank price | Reject distinct safe event | Cannot calculate Sales Value |
| `INVALID_PRICE` | Malformed or nonfinite numeric text | Reject distinct safe event | No usable exact finite value |
| `PRICE_PRECISION_EXCEEDED` | Value cannot fit DECIMAL(28,21) without changing value, or tolerant cast fails | Reject distinct safe event | Prevent rounding and overflow; raw text retained |
| `NEGATIVE_PRICE` | Typed price < 0 | Reject distinct safe event | This exercise does not model returns/reversals |
| `UNEXPECTED_CHANNEL` | Exact raw channel is not `1` or `2`, including null/blank | Reject distinct safe event | Explicit fixture policy; meanings of codes unverified |
| `MISSING_ARTICLE_LOOKUP` | Accepted sale has no safe article lookup key | Accepted warning | Retain sale and raw reference for later Unknown mapping |
| `MISSING_CUSTOMER_LOOKUP` | Accepted sale has no safe customer lookup key | Accepted warning | Missing customer context must not hide value |
| `MISSING_DETAIL_DESC` | Matched article has null/blank description | Accepted warning / dimension completeness | An existing incomplete article is different from an absent article |
| `MISSING_AGE`, `INVALID_AGE` | Optional age blank or cannot parse as integer | Customer warning | No agreed age range; no sale rejected for this attribute |

Price accepts ordinary decimal and scientific notation, outer whitespace and
insignificant trailing zeros. Meaningful scale is checked with native string
expressions before casting, including exponent adjustment. Seven integer and
21 fractional places fit both the measured source and workbook prices of 10/20.
Totals use DECIMAL(38,21), with ANSI arithmetic and precision-loss disabled.
Overflow fails the run; monetary totals never pass through a float. Currency
and revenue semantics remain unspecified.

Customer flags, postal codes, category labels and article codes stay raw strings.
`NONE`/`None` categories are preserved. Raw metadata timestamps remain available;
UTC typed companions use `_utc` suffixes. Unparseable optional ages do not invent
zero ages or false flags.

Identity comparison includes all five raw transaction business fields, all seven
customer fields, or all 25 article fields. Raw `1.0` and `1.00` under one immutable
ID are treated conservatively as different payloads. For the frozen snapshot
policy, customer/article key conflicts are excluded from safe lookups and retained
in entity exception tables. Sales referencing them survive with missing-lookup
warnings. A lookup refresh selects a complete replacement snapshot in a new
release; synthetic `updated_at` is not genuine customer history.

Every applicable rejection reason survives in an array. An event with two reasons
counts once in quarantine. Identity exceptions are counted as deliveries outside
the accepted/quarantined safe-event population:

```text
deliveries = safe distinct events + extra safe retries + identity exception deliveries
safe distinct events = accepted events + quarantined events
```

Missing-reference row fractions use accepted sales as denominator; value exposure
uses their exact total price. Missing-description fractions use safe article
records, including articles with no sales. A zero denominator yields null. Display
fractions are decimal strings with precision 50; exact counts and values are kept
alongside them. Rejected lookup rows are reported separately and excluded from the
safe-article completeness denominator.
