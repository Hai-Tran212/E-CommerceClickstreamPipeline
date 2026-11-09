"""Sequential Phase 2 orchestration; publication happens after every table write."""

import hashlib
import json
import platform
from pathlib import Path

from pyspark.sql import functions as F

from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.bronze import atomic_json, load_json, start_attempt
from src.silver.identity import resolve_identity
from src.silver.inputs import read_inputs, selected_pages
from src.silver.integration import (
    assert_same_sales,
    enrich_sales,
    hierarchy_metrics,
    quality_metrics,
)
from src.silver.runtime import configure_session
from src.silver.schemas import (
    ARTICLE_FIELDS,
    CUSTOMER_FIELDS,
    PRICE_TYPE,
    TRANSACTION_FIELDS,
)
from src.silver.storage import write_tables
from src.silver.transform import classify_transactions, type_customers


def build_silver(inputs):
    """Return output tables, the gate report, and caches to release in finally."""
    cached = []
    try:
        events, identity_errors = resolve_identity(
            inputs["transactions"], "source_record_id", TRANSACTION_FIELDS
        )
        events = events.persist()
        cached.append(events)
        articles, article_errors = resolve_identity(
            inputs["articles"], "article_id", ARTICLE_FIELDS
        )
        customers, customer_errors = resolve_identity(
            inputs["customers"], "customer_id", CUSTOMER_FIELDS
        )
        # Both lookups are explicitly selected frozen snapshots. Conflicting
        # keys are excluded with evidence, never chosen by ingestion recency.
        articles = articles.persist()
        customers = type_customers(customers).persist()
        checked = classify_transactions(events).persist()
        cached.extend([articles, customers, checked])
        accepted = checked.filter(F.size("violation_reasons") == 0)
        quarantine = checked.filter(F.size("violation_reasons") > 0)
        enriched = enrich_sales(accepted, articles, customers).persist()
        cached.append(enriched)
        conserved = assert_same_sales(accepted, enriched)
        deliveries = inputs["transactions"].count()
        event_count = events.count()
        exception_count = identity_errors.count()
        retries = events.agg(F.sum(F.col("_delivery_count") - 1)).first()[0] or 0
        rejected = quarantine.count()
        if deliveries != event_count + retries + exception_count:
            raise ValueError("Delivery accounting failed")
        if event_count != conserved["rows"] + rejected:
            raise ValueError("Event accounting failed")
        reasons = (
            quarantine.select(F.explode("violation_reasons").alias("reason"))
            .groupBy("reason")
            .count()
        )
        report = {
            "accounting": {
                "transaction_deliveries": deliveries,
                "safe_distinct_events": event_count,
                "extra_safe_retry_deliveries": retries,
                "identity_exception_deliveries": exception_count,
                "accepted_events": conserved["rows"],
                "quarantined_events": rejected,
                "conflicting_event_ids": identity_errors.filter(
                    F.array_contains("violation_reasons", "IMMUTABLE_ID_CONFLICT")
                )
                .select("source_record_id")
                .distinct()
                .count(),
            },
            "rejection_reasons": {
                row["reason"]: row["count"] for row in reasons.collect()
            },
            "quality": quality_metrics(enriched, articles, customers),
            "hierarchy": hierarchy_metrics(articles),
            "lookup_exception_deliveries": {
                "articles": article_errors.count(),
                "customers": customer_errors.count(),
            },
            "join_conservation": {
                "ids_equal": True,
                "rows": conserved["rows"],
                "value": str(conserved["value"]),
            },
            "price_type": PRICE_TYPE,
        }
        tables = {
            "sales": enriched,
            "quarantine": quarantine,
            "identity_exceptions": identity_errors,
            "articles": articles,
            "customers": customers,
            "article_exceptions": article_errors,
            "customer_exceptions": customer_errors,
        }
        return tables, report, cached
    except Exception:
        for frame in cached:
            frame.unpersist()
        raise


def input_plan(config, selections=None):
    """Bind a release to exact completion AND page-manifest bytes."""
    evidence = []
    for source in ("transactions", "customers", "articles"):
        pages = (
            selections[source]
            if selections is not None
            else selected_pages(config["windows"][source], source)
        )
        for name in config["windows"][source]:
            path = Path(name).resolve()
            evidence.append({"path": str(path), "sha256": file_sha256(path)})
        for directory, _ in pages:
            path = directory / "manifest.json"
            evidence.append({"path": str(path.resolve()), "sha256": file_sha256(path)})
    encoded = json.dumps(evidence, sort_keys=True).encode()
    return {
        "contract": "phase2-v1",
        "evidence": evidence,
        "sha256": hashlib.sha256(encoded).hexdigest(),
    }


def run_phase2(spark, config, output_root, run_id):
    configure_session(spark)
    selections = {
        source: selected_pages(config["windows"][source], source)
        for source in ("transactions", "customers", "articles")
    }
    plan = input_plan(config, selections)
    attempt, _ = start_attempt(output_root, "silver", run_id, plan)
    completion = attempt.parent / "completion.json"
    if completion.exists():
        return load_json(completion)
    inputs = read_inputs(spark, config, selections)
    tables, report, cached = build_silver(inputs)
    try:
        versions = write_tables(tables, attempt)
        report["runtime"] = {
            "spark": spark.version,
            "python": platform.python_version(),
            "timezone": spark.conf.get("spark.sql.session.timeZone"),
            "storage": str(attempt.resolve()),
            "master": spark.sparkContext.master,
        }
        atomic_json(attempt / "quality.json", report)
        result = {
            "status": "COMPLETED",
            "scope": "complete_selected_windows",
            "run_id": run_id,
            "input_plan": plan,
            "tables": versions,
            "report": report,
        }
        # Each table has its own Delta transaction. This completion record is
        # the cross-table publication boundary; failed attempts stay unpublished.
        atomic_json(completion, result)
        return result
    finally:
        for frame in cached:
            frame.unpersist()
