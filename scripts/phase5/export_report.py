"""Export one published Gold fixture, scoped audit data, and independent SQL checks."""

import argparse
import csv
import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from src.gold.metrics import load_gold
from src.silver.runtime import local_session


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    Path(path).write_text(
        json.dumps(value, indent=2, default=str) + "\n", encoding="utf-8"
    )


def write_csv(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export(publication_path, output, latest_attempt=None):
    publication = read_json(publication_path)
    if publication["status"] != "COMPLETED":
        raise ValueError("A completed publication is required")
    completion_path = Path(publication["gold_completion"])
    checksum = hashlib.sha256(completion_path.read_bytes()).hexdigest()
    if checksum != publication["gold_completion_sha256"]:
        raise ValueError("Published completion checksum mismatch")
    workflow_root = Path(publication_path).parent / "workflow" / publication["run_id"]
    workflow = read_json(workflow_root / "completion.json")
    statuses = list(
        (Path(publication_path).parent / "workflow").glob("*/attempt-*/status.json")
    )
    status_path = (
        Path(latest_attempt)
        if latest_attempt
        else max(statuses, key=lambda p: p.stat().st_mtime_ns)
    )
    latest = read_json(status_path)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    published_at = datetime.fromisoformat(publication["published_at"])
    quality = workflow["quality"]
    accounting = quality["accounting"]
    audit = {
        "publication_id": publication["run_id"],
        "published_at_utc": publication["published_at"],
        "source_version": publication["source_version"],
        "availability_window_end_utc": publication["availability_window_end"],
        "publication_age_days": (now - published_at).total_seconds() / 86400,
        "freshness_target_hours": workflow["freshness"]["freshness_target_seconds"]
        / 3600,
        "publication_freshness": "STALE"
        if (now - published_at).total_seconds()
        > workflow["freshness"]["freshness_target_seconds"]
        else "WITHIN TARGET",
        "accepted_events": accounting["accepted_events"],
        "distinct_events": accounting["safe_distinct_events"],
        "quarantined_events": accounting["quarantined_events"],
        "quarantine_fraction": quality["quarantine_fraction"],
        "reconciliation_status": workflow["reconciliation"]["status"],
        "row_difference": workflow["reconciliation"]["row_difference"],
        "value_difference": str(
            Decimal(workflow["reconciliation"]["value_difference"])
        ),
        "incomplete_catalog_articles": quality["quality"][
            "article_description_completeness"
        ]["incomplete_articles"],
        "inspected_catalog_articles": quality["quality"][
            "article_description_completeness"
        ]["inspected_articles"],
        "latest_attempt_run": latest["run_id"],
        "latest_attempt_number": latest["attempt"],
        "latest_attempt_status": latest["status"],
        "latest_attempt_failed_task": latest.get("failed_task", "None"),
        "latest_attempt_blocked": "YES"
        if latest.get("freshness", {}).get("blocked")
        else "NO",
        "attempt_scope": "Controlled isolated lab experiment"
        if latest_attempt
        else "Published lab environment",
        "audit_exported_at_utc": now.isoformat(),
        "source_scope": "Synthetic static replay; source price units; currency unverified",
        "gold_completion_sha256": checksum,
    }
    write_csv(output / "pipeline_audit.csv", [audit])
    write_csv(
        output / "quarantine_reasons.csv",
        [
            {
                "publication_id": publication["run_id"],
                "reason": reason,
                "reason_occurrences": count,
            }
            for reason, count in quality["rejection_reasons"].items()
        ],
    )
    spark = local_session()
    try:
        tables = load_gold(spark, completion_path)
        key_checks = {}
        keys = {
            "dim_dates": "date_key",
            "dim_articles": "article_key",
            "dim_customers": "customer_key",
            "dim_channels": "channel_key",
        }
        counts = {}
        for name, frame in tables.items():
            exported = frame.limit(10001).toPandas()
            if len(exported) > 10000:
                raise ValueError(
                    "This report export is bounded to 10,000 rows per table"
                )
            exported.to_csv(output / f"{name}.csv", index=False)
            counts[name] = len(exported)
            if name in keys:
                key = keys[name]
                assert not exported[key].isna().any()
                assert exported[key].is_unique
                fact_keys = {
                    row[key]
                    for row in tables["fact_sales_transactions"].select(key).collect()
                }
                assert fact_keys <= set(exported[key])
                key_checks[name] = {
                    "unique": True,
                    "nonnull": True,
                    "fact_coverage": True,
                }
        fact = tables["fact_sales_transactions"]
        fact.createOrReplaceTempView("phase5_sales")
        cases = [
            ("Overall", "TRUE", "TRUE", ""),
            (
                "Article 0007",
                "article_id = '0007'",
                "TRUE",
                'TREATAS({"0007"}, dim_articles[article_id])',
            ),
            (
                "Article 0008",
                "article_id = '0008'",
                "TRUE",
                'TREATAS({"0008"}, dim_articles[article_id])',
            ),
            (
                "Unknown article",
                "article_key = -1",
                "TRUE",
                "TREATAS({-1}, dim_articles[article_key])",
            ),
            (
                "Channel 1",
                "TRUE",
                "channel_key = 1",
                'TREATAS({"Channel 1"}, dim_channels[channel_label])',
            ),
            (
                "Channel 2",
                "TRUE",
                "channel_key = 2",
                'TREATAS({"Channel 2"}, dim_channels[channel_label])',
            ),
            (
                "October 3",
                "date_key = 20261003",
                "TRUE",
                "TREATAS({20261003}, dim_dates[date_key])",
            ),
            (
                "One day",
                "date_key = 20261001",
                "TRUE",
                "TREATAS({20261001}, dim_dates[date_key])",
            ),
            (
                "Empty",
                "article_id = 'missing-article'",
                "TRUE",
                'TREATAS({"missing-article"}, dim_articles[article_id])',
            ),
            (
                "Article 0008 / Channel 1",
                "article_id = '0008'",
                "channel_key = 1",
                'TREATAS({"0008"}, dim_articles[article_id]), TREATAS({"Channel 1"}, dim_channels[channel_label])',
            ),
        ]
        checks = []
        for name, base_filter, channel_filter, dax_filter in cases:
            query = f"""WITH base AS (SELECT * FROM phase5_sales WHERE {base_filter}),
selected AS (SELECT * FROM base WHERE {channel_filter}),
repeated AS (SELECT customer_key FROM selected WHERE customer_key <> -1
GROUP BY customer_key HAVING COUNT(DISTINCT date_key) >= 2)
SELECT COUNT(*) AS transaction_lines,
COALESCE(SUM(sales_value), 0) AS sales_value,
COUNT(DISTINCT CASE WHEN customer_key <> -1 THEN customer_key END) AS known_customers,
SUM(sales_value) / NULLIF(COUNT(*), 0) AS average_line_value,
COALESCE(SUM(CASE WHEN article_key = -1 THEN 1 ELSE 0 END), 0) AS unknown_article_lines,
SUM(CASE WHEN article_key = -1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS unknown_article_rate,
SUM(sales_value) / NULLIF((SELECT SUM(sales_value) FROM base), 0) AS channel_share,
(SELECT COUNT(*) FROM repeated) AS repeat_customers,
(SELECT COUNT(*) FROM repeated) / NULLIF(COUNT(DISTINCT CASE WHEN customer_key <> -1 THEN customer_key END), 0) AS repeat_customer_rate,
COALESCE(SUM(CASE WHEN customer_key = -1 THEN 1 ELSE 0 END), 0) AS unknown_customer_lines
FROM selected"""
            row = spark.sql(query).first().asDict()
            checks.append(
                {
                    "case": name,
                    "base_filter": base_filter,
                    "channel_filter": channel_filter,
                    "dax_filter": dax_filter,
                    "sql": query,
                    "values": {
                        k: str(v) if isinstance(v, Decimal) else v
                        for k, v in row.items()
                    },
                }
            )
        write_json(
            output / "sql_checks.json",
            {
                "publication": publication,
                "counts": counts,
                "keys": key_checks,
                "cases": checks,
            },
        )
        write_json(
            output / "export_manifest.json",
            {
                "exported_at_utc": now.isoformat(),
                "publication": publication,
                "latest_attempt_path": str(status_path),
                "counts": counts,
                "files": {
                    p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in output.glob("*.csv")
                },
            },
        )
        print(
            json.dumps(
                {
                    "status": "PASSED",
                    "publication": publication["run_id"],
                    "rows": counts,
                    "sql_cases": len(checks),
                    "audit": audit,
                },
                indent=2,
            ),
            flush=True,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publication", default="data/phase4/lab/publication.json")
    parser.add_argument("--output", default="data/phase4/power_bi/larger-001")
    parser.add_argument("--latest-attempt")
    args = parser.parse_args()
    export(args.publication, args.output, args.latest_attempt)
