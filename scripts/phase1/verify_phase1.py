"""Fixture gate using real PostgreSQL and the running HTTP Catalog API."""

import csv
import json
import os
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pyarrow.parquet as pq
from pydantic import ValidationError

from scripts.phase1 import replay_customers, replay_transactions
from scripts.phase1.check_source_permissions import check_permissions
from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.bronze import atomic_json, completed_manifests, verify_window
from src.ingestion.catalog import extract_catalog
from src.ingestion.catalog_client import CatalogClient
from src.ingestion.postgres import extract_postgres
from src.ingestion.settings import (
    PROJECT_ROOT,
    aware_time,
    connect_database,
    load_environment,
    project_path,
    replay_settings,
)


def fixture_rows(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def sql_deliveries(root):
    rows = []
    for path in completed_manifests(root):
        rows.extend(pq.read_table(path.parent / "part-000.parquet").to_pylist())
    return rows


def verify_retry_policy(root):
    payload = {
        "schema_version": "1",
        "snapshot_version": "fixture",
        "items": [{"article_id": "0007"}],
        "next_page_token": None,
    }
    outcomes = {}
    for name, statuses in (
        ("transient", [503, 503, 200]),
        ("not_found", [404]),
        ("invalid_model", [200]),
    ):
        iterator = iter(statuses)
        body = (
            payload
            if name != "invalid_model"
            else {**payload, "items": [{"article_id": ""}]}
        )
        with httpx.Client(
            base_url="http://fixture.invalid",
            transport=httpx.MockTransport(
                lambda request, outcomes=iterator, data=body: httpx.Response(
                    next(outcomes), json=data
                )
            ),
        ) as http:
            client = CatalogClient(
                http, root / "errors", name, backoff=0.01, sleep=lambda value: None
            )
            try:
                client.page(2)
            except (httpx.HTTPStatusError, ValidationError):
                if name == "transient":
                    raise
            else:
                assert name == "transient", "Expected request failure was hidden"
            observed = [item["status"] for item in client.attempt_log]
            assert observed == statuses
            outcomes[name] = observed
    return outcomes


def main():
    load_environment()
    settings = replay_settings()
    if settings["dataset_version"] != "fixture-v2":
        raise ValueError("This gate is for config/phase1.json's tiny fixture snapshot")
    run_id = datetime.now(UTC).strftime("gate-%Y%m%dT%H%M%S-") + uuid4().hex[:8]
    root = PROJECT_ROOT / "data/probes" / run_id
    root.mkdir(parents=True)
    for name in ("transactions", "customers"):
        entry = settings[name]
        replay_transactions.validate_source_manifest(
            project_path(entry["csv"]),
            project_path(entry["manifest"]),
            settings["dataset_version"],
            entry["logical_filename"],
        )
    with connect_database("writer") as writer:
        transactions = settings["transactions"]
        customers = settings["customers"]
        replay_transactions.replay_csv(
            writer, project_path(transactions["csv"]), 2, settings
        )
        replay_customers.replay_csv(
            writer,
            project_path(customers["csv"]),
            2,
            aware_time(settings["published_at"]),
            settings["batch_id"],
        )
        assert replay_transactions.replay_csv(
            writer, project_path(transactions["csv"]), 1, settings
        ) == (0, 3)
        assert replay_customers.replay_csv(
            writer,
            project_path(customers["csv"]),
            1,
            aware_time(settings["published_at"]),
            settings["batch_id"],
        ) == (0, 3)
    report = {
        "run_id": run_id,
        "scope": "fixture; actual PostgreSQL and local HTTP",
        "retry_policy": verify_retry_policy(root),
        "permissions": check_permissions(),
    }
    with connect_database("extractor") as reader:
        for source in ("transactions", "customers"):
            summary = extract_postgres(
                reader,
                source,
                settings["dataset_version"],
                settings[source]["logical_filename"],
                settings["published_at"],
                2,
                root / "bronze",
                root / "state",
                "fixture-window",
            )
            assert summary["row_count"] == 3
            actual = [
                row
                for row in sql_deliveries(root / "bronze")
                if row["_source"].endswith(
                    "sales_transactions" if source == "transactions" else "customers"
                )
            ]
            expected = fixture_rows(project_path(settings[source]["csv"]))
            if source == "transactions":
                actual.sort(key=lambda row: row["source_row_number"])
            else:
                actual.sort(key=lambda row: row["customer_id"])
            assert [
                {key: row[key] for key in expected[0]} for row in actual
            ] == expected
            report[source] = {"rows": 3, "all_raw_fields_match_fixture": True}
        recovery = []
        for fault in ("before_manifest", "after_manifest"):
            recovery_root = root / fault

            def acquire(failure=None, destination=recovery_root):
                return extract_postgres(
                    reader,
                    "transactions",
                    settings["dataset_version"],
                    transactions["logical_filename"],
                    settings["published_at"],
                    2,
                    destination / "bronze",
                    destination / "state",
                    "recovery",
                    failure,
                )

            try:
                acquire(fault)
            except RuntimeError:
                pass
            else:
                raise AssertionError("Crash injection did not happen")
            assert not (recovery_root / "state/transactions.json").exists()
            resumed = acquire()
            rows = sql_deliveries(recovery_root / "bronze")
            identities = {row["source_record_id"] for row in rows}
            expected_ids = {
                row["source_record_id"]
                for row in sql_deliveries(root / "bronze")
                if "source_record_id" in row
            }
            assert identities == expected_ids and resumed["row_count"] == 3
            assert len(rows) == (3 if fault == "before_manifest" else 5)
            recovery.append(
                {
                    "crash_point": fault,
                    "checkpoint_before_retry": None,
                    "physical_deliveries": len(rows),
                    "distinct_ids": len(identities),
                    "window_rows": resumed["row_count"],
                    "missing_ids": [],
                }
            )
        report["recovery"] = recovery
    with httpx.Client(
        base_url=os.environ.get("CATALOG_BASE_URL", "http://127.0.0.1:8000"),
        timeout=httpx.Timeout(10, connect=3),
    ) as http:
        client = CatalogClient(http, root / "errors", "catalog-window")
        summary = extract_catalog(client, 2, root / "bronze", "catalog-window")
        assert summary["row_count"] == 3
        expected_articles = fixture_rows(
            PROJECT_ROOT / "tests/fixtures/phase1/articles.csv"
        )
        observed = []
        for path in completed_manifests(root / "bronze"):
            if (path.parent / "part-000.jsonl").exists():
                observed.extend(
                    json.loads(line)
                    for line in (path.parent / "part-000.jsonl")
                    .read_text(encoding="utf-8")
                    .splitlines()
                )
        assert [
            {key: row[key] for key in expected_articles[0]} for row in observed
        ] == expected_articles
        assert summary["source_version"] == file_sha256(
            PROJECT_ROOT / "tests/fixtures/phase1/articles.csv"
        )
        report["articles"] = {
            "rows": 3,
            "all_25_raw_fields_match_fixture": True,
            "transport": "HTTP",
            "snapshot_version": summary["source_version"],
        }
    for path in (root / "bronze").glob("*/*/completion.json"):
        verify_window(path)
    report["status"] = "PASSED"
    atomic_json(root / "report.json", report)
    atomic_json(
        PROJECT_ROOT / "data/probes/phase1_latest.json",
        {"report": str(root / "report.json")},
    )
    print("Phase 1 fixture gate PASSED. Evidence:", root / "report.json")


if __name__ == "__main__":
    main()
