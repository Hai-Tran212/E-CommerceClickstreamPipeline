"""Compare the bounded real sample with Bronze, Gold and existing metric SQL."""

import csv
import hashlib
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from itertools import islice
from pathlib import Path, PureWindowsPath

import httpx
import pyarrow.parquet as pq

from scripts.phase0.source_identity import source_id
from scripts.phase1.checksum_practice import file_sha256
from src.gold.metrics import load_gold, query_metrics
from src.ingestion.bronze import atomic_json, load_json, verify_window
from src.ingestion.settings import project_path
from src.orchestration.settings import read_settings
from src.orchestration.workflow import run_workflow
from src.silver.runtime import local_session


def main():
    sample_root = project_path("data/real_sample/head-1000-v1")
    settings = read_settings(sample_root / "workflow.json")
    sample = load_json(sample_root / "sample.json")
    csv_rows = {}
    for source in ("transactions", "customers", "articles"):
        path = sample_root / f"{source}.csv"
        assert file_sha256(path) == sample["sample_sha256"][source]
        with path.open(encoding="utf-8", newline="") as stream:
            csv_rows[source] = list(csv.DictReader(stream))
    transactions = csv_rows["transactions"]
    assert len(transactions) == 1000, (
        "This validation is deliberately bounded to 1000 rows"
    )
    with project_path("data/raw/transactions_train.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        assert list(islice(csv.DictReader(stream), 1000)) == transactions

    # Check raw field preservation at the actual SQL and HTTP acquisition boundaries.
    pages = {}
    for source, expected_rows in csv_rows.items():
        path = settings.root / "bronze" / source / settings.run_id / "completion.json"
        window = verify_window(path)
        delivered = []
        for relative in window["manifests"]:
            directory = (path.parent / Path(*PureWindowsPath(relative).parts)).parent
            if source == "articles":
                delivered.extend(load_json(directory / "response.json")["items"])
            else:
                delivered.extend(
                    pq.read_table(directory / "part-000.parquet").to_pylist()
                )
        fields = tuple(expected_rows[0])
        assert Counter(
            tuple(row[field] for field in fields) for row in delivered
        ) == Counter(tuple(row[field] for field in fields) for row in expected_rows), (
            f"Raw {source} fields changed across source/Bronze"
        )
        pages[source] = len(window["manifests"])

    completion = settings.root / "workflow" / settings.run_id / "completion.json"
    workflow = load_json(completion)
    assert workflow["status"] == "COMPLETED"
    assert set(workflow["tasks"].values()) == {"COMPLETED"}
    assert workflow["quality"]["accounting"]["quarantined_events"] == 0
    assert workflow["quality"]["accounting"]["identity_exception_deliveries"] == 0
    assert workflow["reconciliation"]["status"] == "PASSED"
    response = httpx.get(f"{settings.catalog_base_url}/health", timeout=10)
    response.raise_for_status()
    health = response.json()
    assert health["article_count"] == sample["counts"]["articles"]
    assert health["snapshot_version"] == settings.catalog_version
    customers = {row["customer_id"] for row in csv_rows["customers"]}
    articles = {row["article_id"] for row in csv_rows["articles"]}
    with localcontext() as context:
        context.prec = 50
        expected = {
            source_id(settings.source_version, "transactions.csv", offset): (
                datetime.strptime(row["t_dat"], "%Y-%m-%d").date(),
                row["customer_id"],
                row["article_id"],
                row["sales_channel_id"],
                Decimal(row["price"]),
            )
            for offset, row in enumerate(transactions)
        }
        expected_total = sum((payload[-1] for payload in expected.values()), Decimal(0))
        assert expected_total == Decimal(sample["expected_sales_value"])
        expected_known_customers = len(
            {
                row["customer_id"]
                for row in transactions
                if row["customer_id"] in customers
            }
        )
        expected_unknown = {
            "article_rows": sum(
                row["article_id"] not in articles for row in transactions
            ),
            "customer_rows": sum(
                row["customer_id"] not in customers for row in transactions
            ),
            "article_value": sum(
                (
                    Decimal(row["price"])
                    for row in transactions
                    if row["article_id"] not in articles
                ),
                Decimal(0),
            ),
            "customer_value": sum(
                (
                    Decimal(row["price"])
                    for row in transactions
                    if row["customer_id"] not in customers
                ),
                Decimal(0),
            ),
        }
        spark = local_session()
        try:
            tables = load_gold(spark, Path(workflow["publication"]["gold_completion"]))
            # collect is bounded to this 1000-row validation; production transforms stay unchanged.
            facts = tables["fact_sales_transactions"].collect()
            actual = {
                row.source_record_id: (
                    row.transaction_date,
                    row.customer_id,
                    row.article_id,
                    row.sales_channel_id,
                    row.sales_value,
                )
                for row in facts
            }
            assert len(facts) == len(actual) == len(expected)
            assert actual == expected, (
                "Gold changed identities or per-event business payload"
            )
            assert all(row.transaction_count == 1 for row in facts)
            assert {row._source_version for row in facts} == {settings.source_version}
            assert (
                sum(row.article_key == -1 for row in facts)
                == expected_unknown["article_rows"]
            )
            assert (
                sum(row.customer_key == -1 for row in facts)
                == expected_unknown["customer_rows"]
            )
            assert (
                sum(
                    (row.sales_value for row in facts if row.article_key == -1),
                    Decimal(0),
                )
                == expected_unknown["article_value"]
            )
            assert (
                sum(
                    (row.sales_value for row in facts if row.customer_key == -1),
                    Decimal(0),
                )
                == expected_unknown["customer_value"]
            )
            summary = query_metrics(spark, tables, "summary").first()
            assert summary.transaction_lines == len(expected)
            assert summary.sales_value == expected_total
            assert summary.known_purchasing_customers == expected_known_customers
            grouped = {}
            for name, source_field, result_field in (
                ("daily", "t_dat", "full_date"),
                ("channel", "sales_channel_id", "channel_code"),
            ):
                expected_groups = {}
                for row in transactions:
                    key = row[source_field]
                    group = expected_groups.setdefault(
                        key, {"rows": 0, "value": Decimal(0)}
                    )
                    group["rows"] += 1
                    group["value"] += Decimal(row["price"])
                actual_groups = {
                    str(row[result_field]): {
                        "rows": row.transaction_lines,
                        "value": row.sales_value,
                    }
                    for row in query_metrics(spark, tables, name).collect()
                }
                assert actual_groups == expected_groups, (
                    f"{name} SQL differs from raw CSV oracle"
                )
                grouped[name] = {
                    key: {"rows": value["rows"], "value": str(value["value"])}
                    for key, value in actual_groups.items()
                }
        finally:
            spark.stop()

    checkpoint = settings.state_root / "transactions.json"
    checkpoint_before = checkpoint.read_bytes()
    completion_before = file_sha256(completion)
    publication_before = file_sha256(settings.root / "publication.json")
    assert run_workflow(settings) == workflow
    assert checkpoint.read_bytes() == checkpoint_before
    assert file_sha256(completion) == completion_before
    assert file_sha256(settings.root / "publication.json") == publication_before
    report = {
        "status": "PASSED",
        "checked_at": datetime.now(UTC).isoformat(),
        "sample": str(sample_root / "sample.json"),
        "counts": sample["counts"],
        "business_date_start": sample["business_date_start"],
        "business_date_end": sample["business_date_end"],
        "bronze_raw_fields_equal": True,
        "api_health": health,
        "pages": pages,
        "gold_rows": len(expected),
        "exact_sales_value": str(expected_total),
        "known_purchasing_customers": expected_known_customers,
        "quarantined_events": 0,
        "identity_exception_deliveries": 0,
        "warnings": {
            "article_description_completeness": workflow["quality"]["quality"][
                "article_description_completeness"
            ],
            "customer_age_warnings": workflow["quality"]["quality"][
                "customer_age_warnings"
            ],
        },
        "gold_runtime": load_json(Path(workflow["publication"]["gold_completion"]))[
            "report"
        ]["runtime"],
        "unknown": {
            name: str(value) if isinstance(value, Decimal) else value
            for name, value in expected_unknown.items()
        },
        "repeated_business_value_occurrences": sample[
            "repeated_business_value_occurrences"
        ],
        "expected_id_set_sha256": hashlib.sha256(
            "\n".join(sorted(expected)).encode()
        ).hexdigest(),
        "per_event_gold_payload_equal": True,
        "metric_sql": grouped,
        "same_id_retry_checkpoint_completion_publication_unchanged": True,
        "workflow_completion": str(completion),
        "scope": "First 1000 real transactions and matching lookup rows; bounded local smoke test, no full-data or performance claim.",
    }
    atomic_json(sample_root / "verification.json", report)
    print(
        "Real sample:",
        report["status"],
        "Gold rows:",
        len(expected),
        "exact value:",
        str(expected_total),
    )


if __name__ == "__main__":
    main()
