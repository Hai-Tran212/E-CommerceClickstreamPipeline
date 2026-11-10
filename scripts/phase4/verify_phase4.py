"""Real SQL/HTTP/Delta workflow recovery and backfill, with independent fixture oracles."""

import argparse
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from apps.catalog_api.repository import CatalogRepository
from scripts.phase0.source_identity import source_id
from scripts.phase1.checksum_practice import file_sha256
from src.gold.controls import totals
from src.gold.metrics import load_gold
from src.ingestion.bronze import atomic_json, load_json
from src.ingestion.settings import project_path
from src.orchestration.settings import read_settings
from src.orchestration.workflow import run_workflow
from src.silver.runtime import local_session


def expect_failure(settings, task, spark, **kwargs):
    try:
        run_workflow(settings, spark=spark, **kwargs)
    except (ValueError, RuntimeError, httpx.HTTPError):
        pass
    else:
        raise AssertionError(f"{settings.run_id}: expected workflow failure")
    directory = settings.root / "workflow" / settings.run_id
    attempts = sorted(directory.glob("attempt-*"))
    status = load_json(attempts[-1] / "status.json")
    assert status["failed_task"] == task
    assert status["tasks"]["publish"] == "BLOCKED"
    assert not (directory / "completion.json").exists()
    return attempts[-1]


def verify(spark, environment):
    sample = read_settings("config/phase4_sample.json").model_copy(
        update={"environment": environment}
    )
    root = sample.root
    baseline = run_workflow(sample, spark=spark)
    assert baseline["publication"]["totals"]["rows"] == 3
    assert Decimal(baseline["publication"]["totals"]["value"]) == 25
    publication = root / "publication.json"
    trusted = file_sha256(publication)
    larger = read_settings("config/phase4_larger.json").model_copy(
        update={
            "environment": environment,
            "transaction_windows": [
                str(root / "bronze/transactions/sample-001/completion.json")
            ],
        }
    )
    failed = expect_failure(larger, "gold", spark, fail_at="after_gold")
    assert (root / "warehouse/gold/larger-001/completion.json").exists()
    assert file_sha256(publication) == trusted
    live_checkpoint = root / "state/live/transactions.json"
    after_failed_acquisition = live_checkpoint.read_bytes()
    recovered = run_workflow(larger, spark=spark)
    assert recovered["attempt"] == 2
    assert live_checkpoint.read_bytes() == after_failed_acquisition
    assert recovered["quality"]["quarantine_fraction"] == 1 / 6
    assert recovered["quality"]["accounting"]["accepted_events"] == 5
    assert run_workflow(larger, spark=spark) == recovered
    fact = load_gold(spark, Path(recovered["publication"]["gold_completion"]))[
        "fact_sales_transactions"
    ].persist()
    try:
        expected = {
            source_id(sample.source_version, "transactions.csv", n)
            for n in (0, 1, 2, 3, 5)
        }
        assert {row[0] for row in fact.select("source_record_id").collect()} == expected
        assert totals(fact, "sales_value") == {
            "rows": 5,
            "value": "40.000000000000000000000",
        }
        unknown = {
            "article": totals(fact.filter("article_key = -1"), "sales_value"),
            "customer": totals(fact.filter("customer_key = -1"), "sales_value"),
        }
        assert unknown["article"]["rows"] == unknown["customer"]["rows"] == 1
        assert Decimal(unknown["article"]["value"]) == 7
        assert Decimal(unknown["customer"]["value"]) == 8
        live_cursor = live_checkpoint.read_bytes()
        live_pointer = file_sha256(publication)
        backfill = read_settings("config/phase4_backfill.json").model_copy(
            update={
                "environment": environment,
                "transaction_windows": [
                    str(root / f"bronze/transactions/{run}/completion.json")
                    for run in ("sample-001", "larger-001")
                ],
            }
        )
        historical = run_workflow(backfill, spark=spark)
        assert run_workflow(backfill, spark=spark) == historical
        after = load_gold(spark, Path(historical["publication"]["gold_completion"]))[
            "fact_sales_transactions"
        ]
        assert not fact.exceptAll(after).limit(1).count()
        assert not after.exceptAll(fact).limit(1).count()
        # The historical availability day contains business dates Oct 1 and 2.
        # Oct 3 is outside the backfill: verify the full rows as well as totals.
        outside = fact.filter("transaction_date = DATE '2026-10-03'")
        after_outside = after.filter("transaction_date = DATE '2026-10-03'")
        assert not outside.exceptAll(after_outside).limit(1).count()
        assert not after_outside.exceptAll(outside).limit(1).count()
        assert live_checkpoint.read_bytes() == live_cursor
        assert file_sha256(publication) == live_pointer
        assert (backfill.state_root / "transactions.json").exists()
        assert historical["quality"]["accounting"]["transaction_deliveries"] == 9
        assert historical["quality"]["accounting"]["safe_distinct_events"] == 6
        backfill_evidence = {
            "live_checkpoint_unchanged": True,
            "live_publication_unchanged": True,
            "fact_rows_equal_both_directions": True,
            "outside_scope": totals(outside, "sales_value"),
            "historical_state": str(backfill.state_root / "transactions.json"),
            "historical_completion": str(
                root / "workflow/backfill-001/completion.json"
            ),
            "transaction_deliveries": 9,
            "safe_distinct_events": 6,
            "late_dimension_repairs": "None: deliberately identical lookup snapshots",
        }
    finally:
        fact.unpersist()

    # Faults use another environment so they cannot touch trusted live progress.
    repository = CatalogRepository(project_path("tests/fixtures/phase1/articles.csv"))
    fault_settings = sample.model_copy(update={"environment": f"{environment}-faults"})
    failure_evidence = {}
    for name in ("transient", "invalid-schema", "missing-page"):
        config = fault_settings.model_copy(update={"run_id": name})
        if name != "transient":
            # After the first fault the SQL checkpoint already covers day one.
            config = config.model_copy(
                update={
                    "expected_rows": {"transactions": 0, "customers": 3, "articles": 3}
                }
            )
        responses = iter((503, 503, 200))

        def respond(request, name=name, responses=responses):
            if name == "invalid-schema":
                return httpx.Response(200, json={"items": "bad"})
            page = repository.page(
                int(request.url.params["page_size"]),
                request.url.params.get("page_token"),
            ).model_dump(mode="json")
            if name == "missing-page":
                page["next_page_token"] = None
            return httpx.Response(
                next(responses, 200) if name == "transient" else 200, json=page
            )

        with httpx.Client(
            base_url="http://fixture", transport=httpx.MockTransport(respond)
        ) as http:
            if name == "transient":
                # The actual worker must continue through publication after HTTP recovery.
                result = run_workflow(config, spark=spark, http=http)
                attempt = config.root / "workflow/transient/attempt-0001"
                assert result["status"] == "COMPLETED"
                assert load_json(attempt / "http_requests.json")["retry_count"] == 2
            else:
                attempt = expect_failure(
                    config,
                    "ingest_catalog" if name == "invalid-schema" else "input_gate",
                    spark,
                    http=http,
                )
                assert (
                    load_json(attempt / "status.json")["freshness"][
                        "last_successful_publication"
                    ]["run_id"]
                    == "transient"
                )
            failure_evidence[name] = str(attempt)

    # Use immutable completed releases to exercise the real orchestration gates
    # without doing another expensive build. Both must retain the trusted pointer.
    from src.gold import pipeline as gold_pipeline
    from src.silver import pipeline as silver_pipeline

    policy = larger.model_copy(
        update={
            "run_id": "quality-failure",
            "expected_rows": {"transactions": 0, "customers": 3, "articles": 3},
            "max_quarantine_fraction": 0.05,
        }
    )
    existing_silver = load_json(root / "warehouse/silver/larger-001/completion.json")
    with patch.object(silver_pipeline, "run_phase2", return_value=existing_silver):
        attempt = expect_failure(policy, "quality_gate", spark)
    failure_evidence["quality"] = str(attempt)
    policy = policy.model_copy(
        update={"run_id": "reconciliation-failure", "max_quarantine_fraction": 0.2}
    )
    bad_gold = {"report": {"reconciliation": {"status": "FAILED"}}}
    with (
        patch.object(silver_pipeline, "run_phase2", return_value=existing_silver),
        patch.object(gold_pipeline, "run_phase3", return_value=bad_gold),
    ):
        attempt = expect_failure(policy, "reconcile", spark)
    assert file_sha256(publication) == live_pointer
    failure_evidence["reconciliation-boundary"] = str(attempt)

    report = {
        "status": "PASSED",
        "checked_at": datetime.now(UTC).isoformat(),
        "environment": environment,
        "spark_version": spark.version,
        "sample": baseline["publication"]["totals"],
        "larger": recovered["publication"]["totals"],
        "accepted_ids": sorted(expected),
        "quarantine_fraction": 1 / 6,
        "unknown": unknown,
        "recovery": {
            "failed_attempt": str(failed),
            "successful_attempt": 2,
            "prior_publication_unchanged_during_failure": True,
            "checkpoint_unchanged_on_retry": True,
        },
        "backfill": backfill_evidence,
        "failure_attempts": failure_evidence,
        "scope": "Real local PostgreSQL/HTTP/Spark/Delta fixture; HTTP faults and final boundary audits injected. No cloud/full-data claim.",
    }
    target = root / "gate.json"
    atomic_json(target, report)
    atomic_json(
        project_path("data/probes/phase4_latest.json"),
        {"status": "PASSED", "report": str(target)},
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", default=f"verify-{uuid4().hex[:10]}")
    args = parser.parse_args()
    spark = local_session()
    try:
        result = verify(spark, args.environment)
        print("Phase 4 gate:", result["status"], "environment:", args.environment)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
