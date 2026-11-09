"""Consume only the pages explicitly referenced by verified whole windows.

The driver verifies local/mounted completion evidence; Spark reads the data.
For Databricks use a mounted /Volumes path visible to both Python and Spark.
"""

from pathlib import Path, PureWindowsPath

from pyspark.sql import functions as F

from src.ingestion.bronze import load_json, verify_window
from src.silver.schemas import (
    CUSTOMER_SCHEMA,
    PAGE_SCHEMA,
    TRANSACTION_SCHEMA,
)


def selected_pages(window_paths, source):
    if not window_paths:
        raise ValueError(f"Select completed {source} windows explicitly")
    pages = []
    versions = set()
    seen = set()
    for name in window_paths:
        path = Path(name).resolve()
        if path in seen:
            raise ValueError("Repeated completion path")
        seen.add(path)
        summary = verify_window(path)
        if summary["source"] != source:
            raise ValueError(f"Expected {source} completion")
        versions.add(summary["source_version"])
        if source == "articles" and summary["cursor_before"] is not None:
            raise ValueError("Catalog must be a complete frozen snapshot")
        for relative in summary["manifests"]:
            manifest_path = path.parent / Path(*PureWindowsPath(relative).parts)
            page = load_json(manifest_path)
            pages.append((manifest_path.parent, page))
    if len(versions) != 1:
        raise ValueError(f"Do not mix {source} snapshot versions")
    return pages


def read_sql(spark, pages, source):
    schema = TRANSACTION_SCHEMA if source == "transactions" else CUSTOMER_SCHEMA
    files = [str(directory / "part-000.parquet") for directory, _ in pages]
    if not files:
        frame = spark.createDataFrame([], schema)
    else:
        frame = spark.read.schema(schema).parquet(*files)
    frame = frame.withColumn("_bronze_file", F.input_file_name())
    offset = (
        F.coalesce(F.col("source_row_number"), F.lit(0))
        if source == "transactions"
        else F.lit(0)
    )
    # Customer IDs are unique within SQL pages; file + ID locate their records.
    frame = frame.withColumn("_row_offset", offset.cast("long"))
    expected = sum(page["row_count"] for _, page in pages)
    if frame.count() != expected:
        raise ValueError("SQL parsed row count differs from completed pages")
    return frame


def expand_catalog(pages):
    parsed = pages.withColumn("page", F.from_json("raw_json", PAGE_SCHEMA))
    invalid = (
        F.col("page").isNull()
        | F.col("page._corrupt_record").isNotNull()
        | F.col("page.items").isNull()
        | ~F.col("page.schema_version").eqNullSafe(F.lit("1"))
        | ~F.col("page.snapshot_version").eqNullSafe(F.col("_source_version"))
        | (F.size("page.items") != F.col("_expected_count"))
    )
    if parsed.filter(invalid).limit(1).count():
        raise ValueError("Invalid catalog envelope/version/count; raw page retained")
    expanded = parsed.select(
        "*", F.posexplode("page.items").alias("_row_offset", "article")
    )
    metadata = [
        "_run_id",
        "_ingested_at",
        "_source",
        "_source_file",
        "_source_version",
        "_schema_version",
        "_bronze_file",
        "_row_offset",
    ]
    return (
        expanded.select(*metadata, "article.*")
        .withColumn("_source_record_id", F.col("article_id"))
        .withColumn("_row_offset", F.col("_row_offset").cast("long"))
    )


def read_catalog(spark, pages):
    # One driver metadata row per page, never one row per large transaction table.
    metadata = []
    for directory, page in pages:
        metadata.append(
            (
                (directory / "response.json").resolve().as_uri(),
                page["run_id"],
                page["completed_at"],
                "catalog_api",
                page["source_file"],
                page["source_version"],
                "1",
                page["row_count"],
            )
        )
    schema = (
        "_bronze_file string, _run_id string, _ingested_at string, _source string, "
        "_source_file string, _source_version string, _schema_version string, _expected_count long"
    )
    if not metadata:
        raise ValueError("Catalog completion must include its empty response evidence")
    index = spark.createDataFrame(metadata, schema)
    # response.json is pretty-printed: wholetext keeps the complete envelope.
    raw = spark.read.text([row[0] for row in metadata], wholetext=True)
    raw = raw.select(
        F.input_file_name().alias("_bronze_file"), F.col("value").alias("raw_json")
    )
    # Spark represents local file URIs as file:///... on Linux and Windows.
    joined = raw.join(index, "_bronze_file", "inner")
    if joined.count() != len(metadata):
        raise ValueError("Catalog file URI/metadata mismatch")
    result = expand_catalog(joined)
    if result.count() != sum(page["row_count"] for _, page in pages):
        raise ValueError("Expanded catalog count differs from Bronze")
    return result


def read_inputs(spark, config, selections=None):
    frames = {}
    for source in ("transactions", "customers", "articles"):
        pages = (
            selections[source]
            if selections is not None
            else selected_pages(config["windows"][source], source)
        )
        frames[source] = (
            read_catalog(spark, pages)
            if source == "articles"
            else read_sql(spark, pages, source)
        )
        frames[source] = frames[source].withColumn(
            "_ingested_at_utc", F.expr("try_cast(_ingested_at AS timestamp)")
        )
    return frames
