"""Complete releases are isolated; the raw immutable event ledger uses MERGE."""

from delta.tables import DeltaTable
from pyspark.sql import functions as F

from src.silver.identity import assert_unique
from src.silver.schemas import TRANSACTION_FIELDS


def merge_events(spark, incoming, path):
    """Insert unique immutable raw events; compare existing payload BEFORE writing.

    One writer per ledger. Includes invalid business events so a later changed
    payload cannot hide a conflict by failing validation or fixing an old error.
    """
    path = str(path)
    assert_unique(incoming, "source_record_id")
    incoming_versions = incoming.select("_source_version").distinct()
    if incoming_versions.count() > 1:
        raise ValueError("Use one source version per immutable event ledger")
    if not DeltaTable.isDeltaTable(spark, path):
        incoming.write.format("delta").mode("errorifexists").save(path)
        return spark.read.format("delta").load(path)
    target = DeltaTable.forPath(spark, path)
    existing = target.toDF()
    assert_unique(existing, "source_record_id")
    if (
        existing.select("_source_version").union(incoming_versions).distinct().count()
        > 1
    ):
        raise ValueError("Ledger belongs to another source version")
    different = F.lit(False)
    for field in TRANSACTION_FIELDS + ["_source_version"]:
        different = different | ~F.col(f"old.{field}").eqNullSafe(F.col(f"new.{field}"))
    matched = existing.alias("old").join(
        incoming.alias("new"), "source_record_id", "inner"
    )
    if matched.filter(different).limit(1).count():
        raise ValueError("Existing ledger immutable ID conflict; no merge performed")
    target.alias("old").merge(
        incoming.alias("new"), "old.source_record_id = new.source_record_id"
    ).whenNotMatchedInsertAll().execute()
    return spark.read.format("delta").load(path)


def write_tables(tables, directory):
    versions = {}
    for name, frame in tables.items():
        path = str(directory / name)
        frame.write.format("delta").mode("errorifexists").save(path)
        version = (
            DeltaTable.forPath(frame.sparkSession, path).history(1).first()["version"]
        )
        versions[name] = {"path": str((directory / name).resolve()), "version": version}
    return versions
