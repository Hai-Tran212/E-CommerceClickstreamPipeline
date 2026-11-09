"""Measured reconciliation artifacts, including equal-total identity corruption."""

from datetime import UTC, datetime
from decimal import Decimal, localcontext

from pyspark.sql import functions as F

from src.gold.model import DIMENSIONS
from src.silver.identity import blank
from src.silver.schemas import TOTAL_TYPE


def totals(frame, value):
    row = frame.agg(
        F.count("*").alias("rows"), F.sum(F.col(value).cast(TOTAL_TYPE)).alias("value")
    ).first()
    if row.rows and row.value is None:
        raise ValueError("Exact sales total unavailable or overflowed")
    return {"rows": row.rows, "value": str(row.value or Decimal(0))}


def key_defects(frame, key):
    return {
        "blank": frame.filter(blank(key)).count(),
        "duplicate_groups": frame.groupBy(key).count().filter("count > 1").count(),
    }


def difference(left, right, columns):
    delta = left.select(*columns).exceptAll(right.select(*columns))
    return {
        "count": delta.count(),
        "sample": [row.asDict() for row in delta.limit(10).collect()],
    }


def reconcile(sales, fact, scope):
    """Compare the entire same release; all values stay decimal, including audit math."""
    silver, gold = totals(sales, "price"), totals(fact, "sales_value")
    missing = difference(sales, fact, ["source_record_id"])
    extra = difference(fact, sales, ["source_record_id"])
    # Per-event checks catch swapped values/references even with equal IDs and totals.
    expected = sales.select(
        "source_record_id",
        "transaction_date",
        "customer_id",
        "article_id",
        "sales_channel_id",
        F.col("price").alias("sales_value"),
    )
    payload = difference(expected, fact, expected.columns)
    # Samples contain Decimal/date objects; store readable exact JSON values.
    payload["sample"] = [
        {key: str(value) if value is not None else None for key, value in row.items()}
        for row in payload["sample"]
    ]
    silver_keys = key_defects(sales, "source_record_id")
    gold_keys = key_defects(fact, "source_record_id")
    bad_counts = fact.filter(~F.col("transaction_count").eqNullSafe(F.lit(1))).count()
    with localcontext() as context:
        context.prec = 50
        value_difference = str(Decimal(silver["value"]) - Decimal(gold["value"]))
    passed = (
        silver == gold
        and not missing["count"]
        and not extra["count"]
        and not payload["count"]
        and not any(silver_keys.values())
        and not any(gold_keys.values())
        and not bad_counts
    )
    source_versions = (
        [
            row[0]
            for row in sales.select("_source_version").distinct().limit(2).collect()
        ]
        if "_source_version" in sales.columns
        else []
    )
    if len(source_versions) > 1:
        passed = False
    return {
        "status": "PASSED" if passed else "FAILED",
        "checked_at": datetime.now(UTC).isoformat(),
        "scope": scope,
        "transaction_source_versions": source_versions,
        "silver": silver,
        "gold": gold,
        "row_difference": silver["rows"] - gold["rows"],
        "value_difference": value_difference,
        "missing_ids": missing,
        "extra_ids": extra,
        "changed_events": payload,
        "silver_key_defects": silver_keys,
        "gold_key_defects": gold_keys,
        "invalid_transaction_count": bad_counts,
    }


def validate_fact_references(fact, dimensions):
    """Check actual FKs AND expected mapping, including unnecessary Unknown keys."""
    sources = {
        "dim_dates": "transaction_date",
        "dim_channels": "sales_channel_id",
        "dim_articles": "article_id",
        "dim_customers": "customer_id",
    }
    report = {}
    for name, (key, business) in DIMENSIONS.items():
        frame = dimensions[name]
        missing = fact.join(frame.select(key), key, "left_anti").count()
        lookup = frame.filter(F.col(key) != -1).select(
            F.col(business).alias(sources[name]), F.col(key).alias("_expected_key")
        )
        mapped = fact.join(lookup, sources[name], "left")
        incorrect = mapped.filter(
            ~F.col(key).eqNullSafe(F.coalesce(F.col("_expected_key"), F.lit(-1)))
        ).count()
        report[name] = {
            "missing_foreign_keys": missing,
            "incorrect_mappings": incorrect,
        }
        if missing or incorrect:
            raise ValueError(f"{name}: invalid fact references or mappings")
        if (
            name in ("dim_dates", "dim_channels")
            and fact.filter(F.col(key) == -1).limit(1).count()
        ):
            raise ValueError(f"{name}: accepted fact cannot use Unknown")
    return report
