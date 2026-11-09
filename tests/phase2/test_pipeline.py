from decimal import Decimal
from pathlib import Path

import pytest

pytest.importorskip("pyspark")
from pyspark.sql import functions as F

from scripts.phase2.fixture import create_fixture
from src.ingestion.bronze import atomic_json, load_json
from src.silver.inputs import read_inputs, selected_pages
from src.silver.integration import (
    assert_same_sales,
    enrich_sales,
    fraction,
    sales_totals,
)
from src.silver.pipeline import build_silver, run_phase2
from src.silver.storage import merge_events
from tests.phase2.test_transform import deliveries


def test_workbook_oracle_and_late_snapshot(spark, tmp_path):
    config = create_fixture(tmp_path / "bronze", extended=True)
    inputs = read_inputs(spark, config)
    tables, report, caches = build_silver(inputs)
    try:
        assert report["accounting"] == {
            "transaction_deliveries": 11,
            "safe_distinct_events": 10,
            "extra_safe_retry_deliveries": 1,
            "identity_exception_deliveries": 0,
            "accepted_events": 5,
            "quarantined_events": 5,
            "conflicting_event_ids": 0,
        }
        assert sales_totals(tables["sales"]) == {"rows": 5, "value": Decimal(60)}
        assert {
            row.source_record_id
            for row in tables["sales"].select("source_record_id").collect()
        } == {"tx001", "tx002", "tx003", "tx004", "tx007"}
        assert sum(report["rejection_reasons"].values()) == 6
        quality = report["quality"]
        assert quality["missing_article_reference"]["row_fraction"] == "0.2"
        assert quality["missing_article_reference"]["value_fraction"] == "0.25"
        assert (
            quality["missing_customer_reference"]["affected_value"]
            == "20.000000000000000000000"
        )
        assert quality["article_description_completeness"]["fraction"] == "0.5"
        assert (
            tables["sales"]
            .filter(F.array_contains("warning_reasons", "MISSING_DETAIL_DESC"))
            .count()
            == 1
        )
        # Inner join would lose tx003 and 15.00. Presence is independent of description.
        inner = tables["sales"].join(
            tables["articles"].select("article_id"), "article_id", "inner"
        )
        assert sales_totals(inner) == {"rows": 4, "value": Decimal(45)}
        with pytest.raises(ValueError, match="event IDs"):
            assert_same_sales(
                tables["sales"],
                tables["sales"].withColumn(
                    "source_record_id",
                    F.concat(F.lit("wrong-"), F.col("source_record_id")),
                ),
            )
        duplicates = tables["articles"].unionByName(tables["articles"])
        with pytest.raises(ValueError, match="Duplicate"):
            enrich_sales(
                tables["sales"].drop(
                    "prod_name",
                    "detail_desc",
                    "product_type_no",
                    "product_type_name",
                    "product_group_name",
                    "garment_group_no",
                    "colour_group_code",
                    "_catalog_found",
                    "_customer_found",
                    "warning_reasons",
                    "catalog_match_status",
                    "customer_match_status",
                ),
                duplicates,
                tables["customers"],
            )
    finally:
        for frame in caches:
            frame.unpersist()
    late_config = create_fixture(tmp_path / "late", late=True, extended=True)
    late_tables, late_report, caches = build_silver(read_inputs(spark, late_config))
    try:
        assert sales_totals(late_tables["sales"]) == {"rows": 5, "value": Decimal(60)}
        assert (
            late_report["quality"]["missing_article_reference"]["affected_sales"] == 0
        )
        assert (
            late_report["quality"]["missing_customer_reference"]["affected_sales"] == 0
        )
        assert (
            late_tables["sales"]
            .filter(F.array_contains("warning_reasons", "MISSING_DETAIL_DESC"))
            .count()
            == 1
        )
    finally:
        for frame in caches:
            frame.unpersist()


def test_delta_release_rebuild_and_input_binding(spark, tmp_path):
    config = create_fixture(tmp_path / "bronze")
    first = run_phase2(spark, config, tmp_path / "output", "first")
    assert run_phase2(spark, config, tmp_path / "output", "first") == first
    second = run_phase2(spark, config, tmp_path / "output", "second")
    for name in first["tables"]:
        left = spark.read.format("delta").load(first["tables"][name]["path"])
        right = spark.read.format("delta").load(second["tables"][name]["path"])
        assert left.exceptAll(right).limit(1).count() == 0
        assert right.exceptAll(left).limit(1).count() == 0
    changed = create_fixture(tmp_path / "changed", extended=True)
    with pytest.raises(ValueError, match="Run settings changed"):
        run_phase2(spark, changed, tmp_path / "output", "first")


def test_ledger_retry_insert_and_existing_conflict(spark, tmp_path):
    path = tmp_path / "ledger"
    initial = deliveries(spark, [{"source_record_id": "a"}])
    merge_events(spark, initial, path)
    assert merge_events(spark, initial, path).count() == 1
    new = deliveries(spark, [{"source_record_id": "b"}])
    assert merge_events(spark, new, path).count() == 2
    assert merge_events(spark, new, path).count() == 2
    conflict = deliveries(spark, [{"source_record_id": "a", "price": "invalid"}])
    with pytest.raises(ValueError, match="immutable ID conflict"):
        merge_events(spark, conflict, path)
    assert spark.read.format("delta").load(str(path)).count() == 2
    with pytest.raises(ValueError, match="Duplicate"):
        merge_events(spark, initial.unionByName(initial), path)


def test_manifest_corruption_and_snapshot_mixing(tmp_path):
    config = create_fixture(tmp_path / "bronze")
    window = config["windows"]["transactions"][0]
    pages = selected_pages([window], "transactions")
    (pages[0][0] / "part-000.parquet").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        selected_pages([window], "transactions")
    other = create_fixture(tmp_path / "other")
    catalog = other["windows"]["articles"][0]
    summary = load_json(Path(catalog))
    summary["source"] = "customers"
    atomic_json(Path(catalog), summary)
    with pytest.raises(ValueError, match="Expected articles"):
        selected_pages([catalog], "articles")


def test_zero_denominators():
    assert fraction(0, 0) is None
    assert fraction(Decimal(0), Decimal(0)) is None


def test_failed_attempt_is_unpublished_then_recovers(spark, tmp_path, monkeypatch):
    from src.silver import pipeline

    config = create_fixture(tmp_path / "bronze")
    original = pipeline.write_tables

    def fail_after_first_table(tables, directory):
        original({"sales": tables["sales"]}, directory)
        raise RuntimeError("injected failure after first Delta table")

    monkeypatch.setattr(pipeline, "write_tables", fail_after_first_table)
    with pytest.raises(RuntimeError, match="injected failure"):
        run_phase2(spark, config, tmp_path / "output", "recover")
    release_root = tmp_path / "output" / "silver" / "recover"
    assert not (release_root / "completion.json").exists()
    assert (release_root / "attempt-0001" / "sales" / "_delta_log").is_dir()
    monkeypatch.setattr(pipeline, "write_tables", original)
    result = run_phase2(spark, config, tmp_path / "output", "recover")
    assert result["status"] == "COMPLETED"
    assert "attempt-0002" in result["tables"]["sales"]["path"]
    assert result["report"]["accounting"]["accepted_events"] == 5
