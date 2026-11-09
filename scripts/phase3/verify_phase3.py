"""Independent workbook oracle, real Delta releases, faults and SQL evidence."""

import argparse
import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from pyspark.sql import functions as F

from scripts.phase1.checksum_practice import file_sha256
from scripts.phase2.fixture import create_fixture
from src.gold import pipeline
from src.gold.controls import totals
from src.gold.metrics import load_gold, query_metrics
from src.gold.pipeline import run_phase3
from src.ingestion.bronze import atomic_json, load_json
from src.silver.pipeline import run_phase2
from src.silver.runtime import local_session


def checked(condition, message):
    if not condition:
        raise AssertionError(message)


def expect_blocked(spark, config, output, run_id, builder, message):
    with patch.object(pipeline, "build_gold", side_effect=builder):
        try:
            run_phase3(spark, config, output, run_id)
        except ValueError as error:
            checked(message in str(error), f"Unexpected failure: {error}")
        else:
            raise AssertionError(f"{run_id}: invalid Gold was published")
    root = output / "gold" / run_id
    checked(not (root / "completion.json").exists(), "Failed release has completion")
    checked((root / "attempt-0001" / "failure.json").exists(), "Missing failure audit")
    return root / "attempt-0001"


def verify_phase3(spark, root):
    root = Path(root)
    output = root / "output"
    bronze = create_fixture(root / "bronze")
    silver = run_phase2(spark, bronze, output, "silver-baseline")
    config = {
        "silver_completion": str(
            output / "silver" / "silver-baseline" / "completion.json"
        )
    }
    first = run_phase3(spark, config, output, "baseline")
    first_path = output / "gold" / "baseline" / "completion.json"
    trusted_checksum = file_sha256(first_path)
    checked(
        run_phase3(spark, config, output, "baseline") == first, "Same-ID retry drift"
    )
    tables = load_gold(spark, first_path)
    fact = tables["fact_sales_transactions"]
    summary = query_metrics(spark, tables, "summary").first()
    checked(summary.transaction_lines == 5, "Oracle: five transaction lines")
    checked(summary.sales_value == Decimal(60), "Oracle: exact Sales Value 60")
    checked(summary.known_purchasing_customers == 2, "Oracle: two known customers")
    checked(summary.average_line_value == Decimal(12), "Oracle: average line value 12")
    actual_ids = {
        row.source_record_id for row in fact.select("source_record_id").collect()
    }
    checked(
        actual_ids == {"tx001", "tx002", "tx003", "tx004", "tx007"},
        "Oracle: accepted IDs",
    )
    checked(
        fact.filter("article_key = -1").count() == 1, "Missing article must survive"
    )
    checked(
        fact.filter("customer_key = -1").count() == 1, "Missing customer must survive"
    )
    rebuilt = run_phase3(spark, config, output, "rebuilt")
    rebuilt_tables = load_gold(spark, output / "gold" / "rebuilt" / "completion.json")
    for name, frame in tables.items():
        other = rebuilt_tables[name]
        checked(frame.exceptAll(other).limit(1).count() == 0, f"Rebuild changed {name}")
        checked(
            other.exceptAll(frame).limit(1).count() == 0, f"Rebuild added to {name}"
        )

    # Predict first: article 0001 has 3 lines worth 40. Duplicating that lookup
    # adds those same 3 lines and 40 to the correct 5/60 -> inflated 8/100.
    duplicated_lookup = tables["dim_articles"].unionByName(
        tables["dim_articles"].filter("article_id = '0001'")
    )
    multiplied = fact.join(
        duplicated_lookup.filter("article_key <> -1").select("article_id"),
        "article_id",
        "left",
    )
    multiplication = totals(multiplied, "sales_value")
    checked(
        multiplication["rows"] == 8 and Decimal(multiplication["value"]) == 100,
        "Multiplication prediction failed",
    )
    duplicate_attempt = expect_blocked(
        spark,
        config,
        output,
        "duplicate-dimension",
        lambda *_: ({**tables, "dim_articles": duplicated_lookup}, {}),
        "Duplicate",
    )
    # Deliberately use an actual inner join, dropping tx003 worth 15.
    inner = fact.join(
        tables["dim_articles"].filter("article_key <> -1").select("article_id"),
        "article_id",
        "inner",
    )
    inner_attempt = expect_blocked(
        spark,
        config,
        output,
        "inner-join-failure",
        lambda *_: ({**tables, "fact_sales_transactions": inner}, {}),
        "reconciliation failed",
    )
    loss = load_json(inner_attempt / "reconciliation.json")
    checked(
        loss["row_difference"] == 1 and Decimal(loss["value_difference"]) == 15,
        "Inner-join loss must be one line worth 15",
    )
    checked(
        loss["missing_ids"]["sample"] == [{"source_record_id": "tx003"}],
        "Missing-ID evidence",
    )
    checked(file_sha256(first_path) == trusted_checksum, "Trusted completion changed")
    checked(
        load_gold(spark, first_path)["fact_sales_transactions"].count() == 5,
        "Trusted data unavailable after blocked publication",
    )
    recovered = run_phase3(spark, config, output, "inner-join-failure")
    checked(
        "attempt-0002" in recovered["tables"]["fact_sales_transactions"]["path"],
        "Recovery must use a new attempt",
    )

    late_bronze = create_fixture(root / "late-bronze", late=True)
    run_phase2(spark, late_bronze, output, "silver-late")
    late_config = {
        "silver_completion": str(output / "silver" / "silver-late" / "completion.json")
    }
    late = run_phase3(spark, late_config, output, "late-lookups")
    late_tables = load_gold(spark, output / "gold" / "late-lookups" / "completion.json")
    late_fact = late_tables["fact_sales_transactions"]
    checked(
        late_fact.filter("article_key = -1 OR customer_key = -1").count() == 0,
        "Late dimensions did not repair Unknown mappings",
    )
    checked(
        totals(fact, "sales_value") == totals(late_fact, "sales_value"),
        "Late totals changed",
    )
    columns = ["source_record_id", "sales_value"]
    checked(
        fact.select(columns).exceptAll(late_fact.select(columns)).count() == 0,
        "Late rebuild changed event population",
    )

    channel_rows = query_metrics(spark, tables, "channel_share").collect()
    shares = {row.channel_code: row for row in channel_rows}
    checked(
        shares["1"].sales_value == 40 and shares["2"].sales_value == 20,
        "Channel oracle",
    )
    filtered = query_metrics(
        spark, tables, "channel_share", channel_codes=["2"]
    ).first()
    checked(
        filtered.denominator_sales_value == 60,
        "Channel display filter changed denominator",
    )
    article_filter = query_metrics(
        spark, tables, "channel_share", article_ids=["0001"]
    ).first()
    checked(
        article_filter.denominator_sales_value == 40
        and article_filter.channel_share == 1,
        "Article filter must stay in denominator",
    )
    empty = query_metrics(spark, tables, "summary", article_ids=[]).first()
    checked(
        empty.sales_value == 0 and empty.average_line_value is None,
        "Empty metric policy",
    )
    zero_tables = {
        **tables,
        "fact_sales_transactions": fact.withColumn(
            "sales_value", F.lit(0).cast("decimal(28,21)")
        ),
    }
    checked(
        all(
            row.channel_share is None
            for row in query_metrics(spark, zero_tables, "channel_share").collect()
        ),
        "Zero share policy",
    )
    # Independent tie oracle spanning months, with a dominant excluded Unknown.
    ranked_fact = spark.createDataFrame(
        [
            (20261001, 1, Decimal(10)),
            (20261001, 1, Decimal(10)),
            (20261001, 2, Decimal(20)),
            (20261001, 3, Decimal(10)),
            (20261001, -1, Decimal(100)),
            (20261101, 3, Decimal(5)),
        ],
        "date_key int, article_key long, sales_value decimal(28,21)",
    )
    ranking_tables = {
        **tables,
        "fact_sales_transactions": ranked_fact,
        "dim_dates": spark.createDataFrame(
            [(20261001, 2026, 10), (20261101, 2026, 11)],
            "date_key int, year int, month int",
        ),
        "dim_articles": tables["dim_articles"].unionByName(
            tables["dim_articles"]
            .filter("article_key = 1")
            .withColumn("article_key", F.lit(3).cast("long"))
            .withColumn("article_id", F.lit("0003"))
        ),
    }
    ranking = query_metrics(spark, ranking_tables, "monthly_ranking").collect()
    checked(
        [(r.month, r.article_key, r.sales_rank) for r in ranking]
        == [(10, 1, 1), (10, 2, 1), (10, 3, 2), (11, 3, 1)],
        "Dense ranking tie oracle",
    )
    checked(
        query_metrics(spark, ranking_tables, "monthly_ranking", top_n=1).count() == 3,
        "Top distinct rank must retain ties",
    )
    exact = query_metrics(
        spark, ranking_tables, "monthly_ranking", top_n=1, ranking="exact"
    ).collect()
    checked(
        [(r.month, r.article_key) for r in exact] == [(10, 1), (11, 3)],
        "Exact top-N tie break",
    )
    report = {
        "status": "PASSED",
        "scope": "synthetic workbook; no full-data or remote benchmark",
        "runtime": first["report"]["runtime"],
        "baseline": {
            "silver_accounting": silver["report"]["accounting"],
            "transaction_lines": summary.transaction_lines,
            "sales_value": str(summary.sales_value),
            "known_purchasing_customers": summary.known_purchasing_customers,
            "average_line_value": str(summary.average_line_value),
            "gold_report": first["report"],
        },
        "checks": {
            "same_id_retry": True,
            "fresh_star_rebuild": True,
            "unknown_members_preserved_sales": True,
            "late_lookup_repair": True,
            "duplicate_dimension_blocked": True,
            "multiplication": multiplication,
            "inner_join_publication_blocked": True,
            "inner_join_loss": loss,
            "trusted_release_preserved": True,
            "new_attempt_recovery": True,
            "metric_oracle": True,
            "filter_denominators": True,
            "empty_and_zero_policies": True,
            "monthly_ties_and_exact_n": True,
        },
        "evidence": {
            "duplicate_failure": str(duplicate_attempt / "failure.json"),
            "inner_failure": str(inner_attempt / "reconciliation.json"),
        },
        "releases": {
            "first": first,
            "rebuilt": rebuilt,
            "recovered": recovered,
            "late": late,
        },
    }
    atomic_json(root / "gate.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    root = args.root or Path("data/phase3_verification") / uuid4().hex[:12]
    spark = local_session()
    try:
        report = verify_phase3(spark, root)
        atomic_json(
            Path("data/probes/phase3_latest.json"),
            {"status": report["status"], "report": str((root / "gate.json").resolve())},
        )
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "report": str(root / "gate.json"),
                    "baseline": {
                        key: value
                        for key, value in report["baseline"].items()
                        if key != "gold_report"
                    },
                },
                indent=2,
            )
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
