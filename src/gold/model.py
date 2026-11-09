"""Complete-scope star rebuild: one fact per accepted source sales-line occurrence.

Keys are meaningful only inside one release. Dimensions and dependent facts must
always be rebuilt together; these row numbers are not incremental identities.
"""

from pyspark.sql import Window
from pyspark.sql import functions as F

from src.silver.identity import assert_unique, blank
from src.silver.integration import assert_same_sales
from src.silver.schemas import ARTICLE_FIELDS, CUSTOMER_FIELDS

DIMENSIONS = {
    "dim_articles": ("article_key", "article_id"),
    "dim_customers": ("customer_key", "customer_id"),
    "dim_dates": ("date_key", "full_date"),
    "dim_channels": ("channel_key", "channel_code"),
}


def with_unknown(frame, key, labels=()):
    """Append a real Unknown member, preserving the dimension's exact types."""
    unknown = frame.sparkSession.range(1).select(
        *[
            (
                F.lit(-1)
                if field.name == key
                else F.lit("Unknown")
                if field.name in labels
                else F.lit(None)
            )
            .cast(field.dataType)
            .alias(field.name)
            for field in frame.schema
        ]
    )
    return frame.unionByName(unknown)


def entity_dimension(source, fields, business_key, surrogate, labels):
    assert_unique(source, business_key)
    known = source.select(*fields).withColumn(
        surrogate, F.row_number().over(Window.orderBy(business_key)).cast("long")
    )
    return with_unknown(known, surrogate, labels)


def build_dimensions(sales, articles, customers):
    dates = sales.agg(
        F.min("transaction_date").alias("first_day"),
        F.max("transaction_date").alias("last_day"),
    ).selectExpr("explode(sequence(first_day, last_day, INTERVAL 1 DAY)) AS full_date")
    dates = dates.select(
        F.date_format("full_date", "yyyyMMdd").cast("int").alias("date_key"),
        "full_date",
        F.year("full_date").alias("year"),
        F.month("full_date").alias("month"),
        F.quarter("full_date").alias("quarter"),
        F.dayofmonth("full_date").alias("day_of_month"),
    )
    channels = sales.select(F.col("sales_channel_id").alias("channel_code")).distinct()
    channels = channels.select(
        F.col("channel_code").cast("long").alias("channel_key"),
        "channel_code",
        F.concat(F.lit("Channel "), "channel_code").alias("channel_label"),
        F.lit("Observed source code; business meaning unverified").alias("provenance"),
    )
    return {
        "dim_articles": entity_dimension(
            articles, ARTICLE_FIELDS, "article_id", "article_key", ("prod_name",)
        ),
        "dim_customers": entity_dimension(
            customers, CUSTOMER_FIELDS, "customer_id", "customer_key", ()
        ),
        "dim_dates": with_unknown(dates, "date_key"),
        "dim_channels": with_unknown(channels, "channel_key", ("channel_label",)),
    }


def validate_dimensions(dimensions):
    """Reject ambiguous lookups before any join; never hide fanout with DISTINCT."""
    report = {}
    for name, (key, business) in DIMENSIONS.items():
        frame = dimensions[name]
        assert_unique(frame, key)
        unknown = frame.filter(F.col(key) == -1)
        if unknown.count() != 1 or unknown.filter(F.col(business).isNotNull()).count():
            raise ValueError(f"{name}: require one Unknown with null business key")
        known = frame.filter(F.col(key) != -1)
        assert_unique(known, business)
        if known.filter(F.col(key) <= 0).limit(1).count():
            raise ValueError(f"{name}: known surrogate keys must be positive")
        report[name] = {"known_members": known.count(), "unknown_members": 1}
    dates = dimensions["dim_dates"].filter("date_key <> -1")
    bounds = dates.agg(
        F.min("full_date").alias("first"),
        F.max("full_date").alias("last"),
        F.count("*").alias("days"),
    ).first()
    if bounds.days and bounds.days != (bounds.last - bounds.first).days + 1:
        raise ValueError("Date dimension has calendar gaps")
    if (
        dates.filter(
            F.col("date_key") != F.date_format("full_date", "yyyyMMdd").cast("int")
        )
        .limit(1)
        .count()
    ):
        raise ValueError("Date keys must use YYYYMMDD")
    report["dim_dates"].update(
        {
            "first_day": str(bounds.first) if bounds.first else None,
            "last_day": str(bounds.last) if bounds.last else None,
            "calendar_days": bounds.days,
        }
    )
    return report


def validate_sales(sales):
    assert_unique(sales, "source_record_id")
    invalid = (
        F.col("transaction_date").isNull()
        | F.col("price").isNull()
        | (F.col("price") < 0)
        | blank("article_id")
        | ~F.coalesce(F.col("sales_channel_id").isin("1", "2"), F.lit(False))
    )
    if sales.filter(invalid).limit(1).count():
        raise ValueError("Gold requires accepted typed Silver sales")


def build_fact(sales, dimensions):
    """Add one key at a time, proving IDs/count/value at every join boundary."""
    validate_sales(sales)
    dimension_report = validate_dimensions(dimensions)
    joined = sales
    boundaries = []
    lookups = [
        ("dim_dates", "transaction_date", "full_date", "date_key", True),
        ("dim_channels", "sales_channel_id", "channel_code", "channel_key", True),
        ("dim_customers", "customer_id", "customer_id", "customer_key", False),
        ("dim_articles", "article_id", "article_id", "article_key", False),
    ]
    for name, source, business, key, required in lookups:
        lookup = (
            dimensions[name]
            .filter(F.col(key) != -1)
            .select(F.col(business).alias(source), key)
        )
        if required and sales.join(lookup, source, "left_anti").limit(1).count():
            raise ValueError(f"Uncovered accepted {source}; publication blocked")
        joined = joined.join(lookup, source, "left").withColumn(
            key, F.coalesce(F.col(key), F.lit(-1))
        )
        total = assert_same_sales(sales, joined)
        boundaries.append(
            {
                "dimension": name,
                "rows": total["rows"],
                "value": str(total["value"]),
                "ids_equal": True,
            }
        )
    # Identity: source_record_id, source references and warehouse keys.
    # Additive: transaction_count and sales_value. Descriptions live in dimensions.
    lineage = [
        name
        for name in ("_source_version", "_source_file", "_source_record_id")
        if name in sales.columns
    ]
    fact = joined.select(
        "source_record_id",
        "date_key",
        "customer_key",
        "article_key",
        "channel_key",
        "customer_id",
        "article_id",
        "sales_channel_id",
        "transaction_date",
        *lineage,
        F.lit(1).alias("transaction_count"),
        F.col("price").alias("sales_value"),
    )
    return fact, {"dimensions": dimension_report, "join_boundaries": boundaries}


def build_gold(sales, articles, customers):
    validate_sales(sales)
    dimensions = build_dimensions(sales, articles, customers)
    fact, report = build_fact(sales, dimensions)
    return {**dimensions, "fact_sales_transactions": fact}, report
