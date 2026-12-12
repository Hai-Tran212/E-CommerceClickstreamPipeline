"""Collect real fixture lineage, retry evidence, and two recovered lab failures."""

import argparse
import csv
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pyarrow.parquet as pq
from pyspark.sql import functions as F

from scripts.phase0.source_identity import source_id
from scripts.phase1.checksum_practice import file_sha256
from scripts.phase5.simulate_blocked import main as simulate_blocked
from src.gold import pipeline as gold_pipeline
from src.gold.metrics import load_gold
from src.gold.pipeline import read_table
from src.ingestion.bronze import atomic_json, load_json, verify_window
from src.ingestion.settings import connect_database
from src.orchestration.settings import read_settings
from src.orchestration.workflow import run_workflow
from src.silver.runtime import local_session


def rows_for(frame, event_id):
    return [
        row.asDict(recursive=True)
        for row in frame.filter(F.col("source_record_id") == event_id).collect()
    ]


def population(frame):
    return sorted(
        (row.source_record_id, str(row.sales_value))
        for row in frame.select("source_record_id", "sales_value").collect()
    )


def verify(output):
    output = Path(output)
    if output.exists():
        raise ValueError("Preserve existing evidence; choose a new --output directory")
    output.mkdir(parents=True)
    started = datetime.now(UTC)
    root = Path("data/phase4/lab")
    publication_path = root / "publication.json"
    publication = load_json(publication_path)
    assert publication["run_id"] == "larger-001"
    assert publication["totals"]["rows"] == 5
    assert Decimal(publication["totals"]["value"]) == 40
    trusted_pointer = file_sha256(publication_path)
    trusted_completion = file_sha256(Path(publication["gold_completion"]))
    checkpoint = root / "state/live/transactions.json"
    checkpoint_before = file_sha256(checkpoint)
    with Path("tests/fixtures/phase4/transactions.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        source_rows = list(csv.DictReader(stream))

    # Follow completion manifests, rather than guessing which page files count.
    bronze = {}
    for run in ("sample-001", "larger-001"):
        path = root / "bronze/transactions" / run / "completion.json"
        verify_window(path)
        completion = load_json(path)
        for manifest_name in completion["manifests"]:
            manifest_path = path.parent / manifest_name
            manifest = load_json(manifest_path)
            for reference in manifest["files"]:
                data_path = manifest_path.parent / reference["path"]
                assert file_sha256(data_path) == reference["sha256"]
                for position, record in enumerate(pq.read_table(data_path).to_pylist()):
                    identity = record["source_record_id"]
                    bronze.setdefault(identity, []).append(
                        {
                            "window_completion": str(path),
                            "manifest": str(manifest_path),
                            "data_file": str(data_path),
                            "record_index_in_file": position,
                            "file_sha256": reference["sha256"],
                            "payload": record,
                        }
                    )

    spark = local_session()
    try:
        tables = load_gold(spark, Path(publication["gold_completion"]))
        fact = tables["fact_sales_transactions"]
        baseline = population(fact)
        silver_path = root / "warehouse/silver/larger-001/completion.json"
        silver = load_json(silver_path)
        accepted = read_table(spark, silver["tables"]["sales"])
        quarantine = read_table(spark, silver["tables"]["quarantine"])
        traces = []
        with connect_database("extractor") as connection, connection.cursor() as cursor:
            for row_number in (0, 3, 4, 5):
                identity = source_id(
                    "phase4-fixture-v1", "transactions.csv", row_number
                )
                cursor.execute(
                    "SELECT source_record_id, t_dat, customer_id, article_id, price, "
                    "sales_channel_id, source_file, source_row_number, available_at, "
                    "replay_batch_id FROM source.sales_transactions "
                    "WHERE source_record_id = %s",
                    (identity,),
                )
                record = cursor.fetchone()
                assert record is not None
                sql_record = dict(
                    zip([column.name for column in cursor.description], record)
                )
                for name, value in source_rows[row_number].items():
                    assert sql_record[name] == value
                assert len(bronze[identity]) == 1
                silver_rows = rows_for(accepted, identity)
                rejected_rows = rows_for(quarantine, identity)
                gold_rows = rows_for(fact, identity)
                if row_number == 4:
                    assert not silver_rows and not gold_rows
                    assert len(rejected_rows) == 1
                    assert "NEGATIVE_PRICE" in rejected_rows[0]["violation_reasons"]
                else:
                    assert len(silver_rows) == len(gold_rows) == 1
                    assert not rejected_rows
                    assert Decimal(gold_rows[0]["sales_value"]) == Decimal(
                        source_rows[row_number]["price"]
                    )
                if row_number == 3:
                    assert gold_rows[0]["article_key"] == -1
                if row_number == 5:
                    assert gold_rows[0]["customer_key"] == -1
                traces.append(
                    {
                        "source_row_number": row_number,
                        "source_version": "phase4-fixture-v1",
                        "logical_file": "transactions.csv",
                        "source_record_id": identity,
                        "source_payload": source_rows[row_number],
                        "sql_replay": sql_record,
                        "bronze": bronze[identity],
                        "silver_completion": str(silver_path),
                        "accepted_silver": silver_rows,
                        "quarantine": rejected_rows,
                        "gold_completion": publication["gold_completion"],
                        "gold_fact": gold_rows,
                        "report_contribution": {
                            "transaction_lines": len(gold_rows),
                            "sales_value": str(gold_rows[0]["sales_value"])
                            if gold_rows
                            else "0",
                            "context": "All dates/articles/channels; published fixture population",
                        },
                    }
                )

        # A completed same-ID retry must retain the exact source-to-report trace.
        replay = run_workflow(read_settings("config/phase4_larger.json"), spark=spark)
        assert replay["publication"] == publication
        assert file_sha256(checkpoint) == checkpoint_before
        assert file_sha256(publication_path) == trusted_pointer
        assert (
            population(
                load_gold(spark, Path(publication["gold_completion"]))[
                    "fact_sales_transactions"
                ]
            )
            == baseline
        )

        # Controlled acquisition/completeness fault and a real, newly identified recovery.
        simulate_blocked()
        failure_root = Path("data/phase4/phase5-report-demo")
        arrival_failure = load_json(failure_root / "report_failure_evidence.json")
        recovery_settings = read_settings("config/phase4_larger.json").model_copy(
            update={
                "environment": "phase5-report-demo",
                "run_id": "arrival-recovered",
                "transaction_windows": [
                    str(
                        failure_root
                        / "bronze/transactions/blocked-arrival-demo/completion.json"
                    )
                ],
            }
        )
        arrival_recovered = run_workflow(recovery_settings, spark=spark)
        recovered_fact = load_gold(
            spark, Path(arrival_recovered["publication"]["gold_completion"])
        )["fact_sales_transactions"]
        assert population(recovered_fact) == baseline

        # Controlled transform fault: the actual inner join removes the absent article.
        model_output = output / "model-failure"
        bad_fact = fact.join(
            tables["dim_articles"].filter("article_key <> -1").select("article_id"),
            "article_id",
            "inner",
        )
        with patch.object(
            gold_pipeline,
            "build_gold",
            return_value=({**tables, "fact_sales_transactions": bad_fact}, {}),
        ):
            try:
                gold_pipeline.run_phase3(
                    spark,
                    {"silver_completion": str(silver_path)},
                    model_output,
                    "inner-join",
                )
            except ValueError as error:
                assert "reconciliation failed" in str(error)
            else:
                raise AssertionError("Bad inner-join release must not publish")
        failed_root = model_output / "gold/inner-join"
        loss = load_json(failed_root / "attempt-0001/reconciliation.json")
        assert not (failed_root / "completion.json").exists()
        assert loss["row_difference"] == 1 and Decimal(loss["value_difference"]) == 7
        missing = source_id("phase4-fixture-v1", "transactions.csv", 3)
        assert loss["missing_ids"]["sample"] == [{"source_record_id": missing}]
        same_date_survivor = source_id("phase4-fixture-v1", "transactions.csv", 5)
        assert len(rows_for(bad_fact, same_date_survivor)) == 1
        recovered = gold_pipeline.run_phase3(
            spark, {"silver_completion": str(silver_path)}, model_output, "inner-join"
        )
        assert "attempt-0002" in recovered["tables"]["fact_sales_transactions"]["path"]
        assert (
            population(
                load_gold(spark, failed_root / "completion.json")[
                    "fact_sales_transactions"
                ]
            )
            == baseline
        )
        assert file_sha256(publication_path) == trusted_pointer
        assert file_sha256(Path(publication["gold_completion"])) == trusted_completion
        result = {
            "status": "PASSED",
            "started_at_utc": started.isoformat(),
            "completed_at_utc": datetime.now(UTC).isoformat(),
            "scope": "Fresh local synthetic fixture; read-only source lineage; isolated injected failures",
            "publication": publication,
            "traces": traces,
            "retry": {
                "same_completion": True,
                "checkpoint_unchanged": True,
                "publication_unchanged": True,
                "event_population_and_values_unchanged": True,
            },
            "arrival_failure": arrival_failure,
            "arrival_recovery": {
                "run_id": recovery_settings.run_id,
                "status": arrival_recovered["status"],
                "publication": arrival_recovered["publication"],
                "ids_and_values_match_trusted_population": True,
            },
            "model_failure": {
                "reconciliation": loss,
                "failed_completion_absent": True,
                "same_date_other_event_survives": same_date_survivor,
                "root_cause": "Inner article join removes missing lookup, not a date-window exclusion",
                "recovery_attempt": 2,
                "recovery_ids_and_values_match": True,
            },
            "trusted_lab_pointer_and_completion_unchanged": True,
        }
        # Preserve decimal text and timestamp values in the portable evidence.
        result = json.loads(json.dumps(result, default=str))
        atomic_json(output / "evidence.json", result)
        print("Phase 6 lineage, retry and two recovered failures: PASSED", flush=True)
        return result
    finally:
        spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/phase4/phase6/handoff")
    args = parser.parse_args()
    verify(args.output)
