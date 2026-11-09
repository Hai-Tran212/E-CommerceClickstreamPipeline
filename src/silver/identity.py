"""One immutable payload per source identity; never guess a conflicting winner."""

from pyspark.sql import Window
from pyspark.sql import functions as F


def blank(name):
    return F.trim(F.coalesce(F.col(name), F.lit(""))) == ""


def reason_array(*conditions):
    return F.filter(F.array(*conditions), lambda reason: reason.isNotNull())


def resolve_identity(deliveries, key, payload_fields):
    """Return unique safe rows and ALL deliveries with missing/conflicting IDs."""
    missing = deliveries.filter(blank(key)).withColumn(
        "violation_reasons", F.array(F.lit("MISSING_ID"))
    )
    known = deliveries.filter(~blank(key))
    versions = known.groupBy(key).agg(
        F.countDistinct(F.struct(*payload_fields)).alias("_payload_versions"),
        F.count("*").alias("_delivery_count"),
    )
    tagged = known.join(versions, key, "inner")
    conflicts = tagged.filter(F.col("_payload_versions") > 1).withColumn(
        "violation_reasons", F.array(F.lit("IMMUTABLE_ID_CONFLICT"))
    )
    safe = tagged.filter(F.col("_payload_versions") == 1)
    # Raw timestamp strings are not chronological across different UTC offsets.
    # Final JSON tie-breaker orders every remaining field. Completely equal
    # records may tie, but selecting either produces exactly the same output.
    full_row = F.to_json(F.struct(*[F.col(c) for c in sorted(safe.columns)]))
    order = Window.partitionBy(key).orderBy(
        F.expr("try_cast(_ingested_at AS timestamp)").desc_nulls_last(),
        F.col("_run_id").desc_nulls_last(),
        F.col("_bronze_file").asc(),
        F.col("_row_offset").asc(),
        full_row.asc(),
    )
    unique = (
        safe.withColumn("_position", F.row_number().over(order))
        .filter(F.col("_position") == 1)
        .drop("_position", "_payload_versions")
    )
    exceptions = missing.unionByName(
        conflicts.drop("_payload_versions", "_delivery_count")
    )
    return unique, exceptions


def assert_unique(frame, key):
    if frame.filter(blank(key)).limit(1).count():
        raise ValueError(f"Blank lookup/event key: {key}")
    if frame.groupBy(key).count().filter(F.col("count") > 1).limit(1).count():
        raise ValueError(f"Duplicate lookup/event key: {key}")
