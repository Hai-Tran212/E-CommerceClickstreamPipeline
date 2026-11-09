"""Execute the workbook oracle, fresh rebuilds, late lookups and Delta MERGE."""

import argparse
import json
from pathlib import Path
from uuid import uuid4

from pyspark.sql import functions as F

from scripts.phase2.fixture import create_fixture
from src.ingestion.bronze import atomic_json
from src.silver.identity import resolve_identity
from src.silver.inputs import read_inputs
from src.silver.integration import sales_totals
from src.silver.pipeline import run_phase2
from src.silver.runtime import local_session
from src.silver.schemas import TRANSACTION_FIELDS
from src.silver.storage import merge_events


def read_release_table(spark, release, name):
    table = release["tables"][name]
    return (
        spark.read.format("delta")
        .option("versionAsOf", table["version"])
        .load(table["path"])
    )


def verify_phase2(spark, root):
    root = Path(root)
    config = create_fixture(root / "bronze", extended=True)
    first = run_phase2(spark, config, root / "output", "first")
    # A different run ID forces genuine recomputation and independent writes.
    second = run_phase2(spark, config, root / "output", "rebuilt")
    for name in first["tables"]:
        left = read_release_table(spark, first, name)
        right = read_release_table(spark, second, name)
        if (
            left.exceptAll(right).limit(1).count()
            or right.exceptAll(left).limit(1).count()
        ):
            raise AssertionError(f"Fresh rebuild changed {name}")
    sales = read_release_table(spark, first, "sales")
    actual_ids = {row[0] for row in sales.select("source_record_id").collect()}
    # Driver collection is deliberately restricted to these five fixture IDs.
    assert actual_ids == {"tx001", "tx002", "tx003", "tx004", "tx007"}
    assert first["report"]["accounting"]["transaction_deliveries"] == 11
    assert first["report"]["accounting"]["quarantined_events"] == 5
    assert sales_totals(sales)["value"] == 60
    assert sum(first["report"]["rejection_reasons"].values()) == 6
    quality = first["report"]["quality"]
    assert quality["missing_article_reference"]["row_fraction"] == "0.2"
    assert quality["missing_article_reference"]["value_fraction"] == "0.25"
    assert quality["missing_customer_reference"]["affected_sales"] == 1
    assert quality["article_description_completeness"]["fraction"] == "0.5"
    articles = read_release_table(spark, first, "articles")
    inner = sales.join(articles.select("article_id"), "article_id", "inner")
    assert sales_totals(inner)["rows"] == 4
    assert sales_totals(inner)["value"] == 45
    late_config = create_fixture(root / "late-bronze", late=True, extended=True)
    late = run_phase2(spark, late_config, root / "output", "late-lookups")
    late_sales = read_release_table(spark, late, "sales")
    assert sales_totals(late_sales) == sales_totals(sales)
    assert late["report"]["quality"]["missing_article_reference"]["affected_sales"] == 0
    assert (
        late["report"]["quality"]["missing_customer_reference"]["affected_sales"] == 0
    )
    assert (
        late_sales.filter(
            F.array_contains("warning_reasons", "MISSING_DETAIL_DESC")
        ).count()
        == 1
    )
    raw = read_inputs(spark, config)["transactions"]
    events, _ = resolve_identity(raw, "source_record_id", TRANSACTION_FIELDS)
    initial = events.filter(F.col("source_record_id") != "tx010")
    addition = events.filter(F.col("source_record_id") == "tx010")
    ledger_path = root / "ledger"
    merge_events(spark, initial, ledger_path)
    assert merge_events(spark, initial, ledger_path).count() == 9
    assert merge_events(spark, addition, ledger_path).count() == 10
    assert merge_events(spark, addition, ledger_path).count() == 10
    conflict = addition.withColumn("price", F.lit("changed"))
    try:
        merge_events(spark, conflict, ledger_path)
    except ValueError as error:
        assert "immutable ID conflict" in str(error)
    else:
        raise AssertionError("Changed immutable payload was accepted")
    report = {
        "status": "PASSED",
        "scope": "synthetic workbook, 11 deliveries; no full-data benchmark or remote Databricks execution",
        "runtime": first["report"]["runtime"],
        "baseline": first["report"],
        "checks": {
            "fresh_rebuild_all_tables": True,
            "left_join_conserved": True,
            "inner_join_loss_rows": 1,
            "inner_join_loss_value": "15",
            "late_lookup_refresh": True,
            "incremental_retry": True,
            "incremental_insert_preserved_history": True,
            "existing_conflict_blocked": True,
        },
        "releases": {"first": first, "rebuilt": second, "late": late},
    }
    atomic_json(root / "gate.json", report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    root = args.root or Path("data/phase2_verification") / uuid4().hex[:12]
    spark = local_session()
    try:
        report = verify_phase2(spark, root)
        atomic_json(
            Path("data/probes/phase2_latest.json"),
            {"report": str((root / "gate.json").resolve()), "status": report["status"]},
        )
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "report": str(root / "gate.json"),
                    "checks": report["checks"],
                },
                indent=2,
            )
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
