from pathlib import Path

import pytest

pytest.importorskip("pyspark")

from src.gold import pipeline
from src.gold.pipeline import read_table, run_phase3, silver_input
from src.ingestion.bronze import atomic_json, load_json
from src.silver.storage import write_tables
from tests.phase3.test_model import inputs


def silver_fixture(spark, root):
    sales, articles, customers = inputs(spark)
    attempt = root / "attempt-0001"
    references = write_tables(
        {"sales": sales, "articles": articles, "customers": customers}, attempt
    )
    path = root / "completion.json"
    atomic_json(
        path,
        {
            "status": "COMPLETED",
            "scope": "complete_selected_windows",
            "run_id": root.name,
            "input_plan": {"contract": "phase2-v1"},
            "tables": references,
        },
    )
    return {"silver_completion": str(path)}


def test_release_rebuild_binding_gate_failure_and_recovery(
    spark, tmp_path, monkeypatch
):
    config = silver_fixture(spark, tmp_path / "silver")
    output = tmp_path / "output"
    first = run_phase3(spark, config, output, "trusted")
    assert first["report"]["reconciliation"]["status"] == "PASSED"
    assert run_phase3(spark, config, output, "trusted") == first
    original = pipeline.build_gold

    def inner_join_bug(*args):
        tables, report = original(*args)
        tables["fact_sales_transactions"] = tables["fact_sales_transactions"].filter(
            "article_key <> -1"
        )
        return tables, report

    monkeypatch.setattr(pipeline, "build_gold", inner_join_bug)
    with pytest.raises(ValueError, match="reconciliation failed"):
        run_phase3(spark, config, output, "recover")
    failed = output / "gold" / "recover"
    assert not (failed / "completion.json").exists()
    audit = load_json(failed / "attempt-0001" / "reconciliation.json")
    assert audit["missing_ids"]["sample"] == [{"source_record_id": "c"}]
    assert read_table(spark, first["tables"]["fact_sales_transactions"]).count() == 5
    monkeypatch.setattr(pipeline, "build_gold", original)
    recovered = run_phase3(spark, config, output, "recover")
    for name in first["tables"]:
        left, right = (
            read_table(spark, release["tables"][name]) for release in (first, recovered)
        )
        assert left.exceptAll(right).count() == 0
        assert right.exceptAll(left).count() == 0
    assert "attempt-0002" in recovered["tables"]["fact_sales_transactions"]["path"]
    path = Path(config["silver_completion"])
    changed = load_json(path)
    changed["run_id"] = "changed"
    atomic_json(path, changed)
    with pytest.raises(ValueError, match="Run settings changed"):
        run_phase3(spark, config, output, "trusted")


def test_partial_table_write_stays_unpublished(spark, tmp_path, monkeypatch):
    config = silver_fixture(spark, tmp_path / "silver")
    original = pipeline.write_tables

    def crash(tables, attempt):
        original({"dim_dates": tables["dim_dates"]}, attempt)
        raise RuntimeError("injected partial write")

    monkeypatch.setattr(pipeline, "write_tables", crash)
    with pytest.raises(RuntimeError, match="partial write"):
        run_phase3(spark, config, tmp_path, "partial")
    root = tmp_path / "gold" / "partial"
    assert not (root / "completion.json").exists()
    assert (root / "attempt-0001" / "dim_dates" / "_delta_log").is_dir()
    assert load_json(root / "attempt-0001" / "failure.json")["status"] == "FAILED"


def test_incomplete_silver_is_rejected(tmp_path):
    path = tmp_path / "completion.json"
    atomic_json(path, {"status": "FAILED"})
    with pytest.raises(ValueError, match="completed"):
        silver_input(path)
