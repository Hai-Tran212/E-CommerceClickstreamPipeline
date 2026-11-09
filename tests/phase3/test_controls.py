import pytest

pytest.importorskip("pyspark")
from pyspark.sql import functions as F

from src.gold.controls import reconcile, validate_fact_references
from src.gold.model import build_gold
from tests.phase3.test_model import inputs


def test_equal_totals_cannot_hide_wrong_identity_or_value(spark):
    sales, articles, customers = inputs(spark)
    tables, _ = build_gold(sales, articles, customers)
    fact = tables["fact_sales_transactions"]
    assert reconcile(sales, fact, {"test": "same scope"})["status"] == "PASSED"
    wrong_ids = fact.withColumn(
        "source_record_id",
        F.when(F.col("source_record_id") == "a", "replacement").otherwise(
            F.col("source_record_id")
        ),
    )
    audit = reconcile(sales, wrong_ids, {})
    assert audit["status"] == "FAILED"
    assert audit["row_difference"] == 0
    assert float(audit["value_difference"]) == 0
    assert audit["missing_ids"]["sample"] == [{"source_record_id": "a"}]
    assert audit["extra_ids"]["count"] == 1
    wrong_prices = fact.withColumn(
        "sales_value",
        F.when(F.col("source_record_id") == "a", F.col("sales_value") + 1)
        .when(F.col("source_record_id") == "b", F.col("sales_value") - 1)
        .otherwise(F.col("sales_value")),
    )
    audit = reconcile(sales, wrong_prices, {})
    assert audit["status"] == "FAILED"
    assert float(audit["value_difference"]) == 0
    assert audit["changed_events"]["count"] == 2
    with pytest.raises(ValueError, match="references or mappings"):
        validate_fact_references(fact.withColumn("article_key", F.lit(-1)), tables)


def test_inner_join_loss_is_measured(spark):
    sales, articles, customers = inputs(spark)
    tables, _ = build_gold(sales, articles, customers)
    damaged = tables["fact_sales_transactions"].filter("article_key <> -1")
    audit = reconcile(sales, damaged, {"silver_release": "fixture"})
    assert audit["status"] == "FAILED"
    assert audit["row_difference"] == 1
    assert float(audit["value_difference"]) == 15
    assert audit["missing_ids"]["sample"] == [{"source_record_id": "c"}]


def test_source_version_is_audited_and_mixing_is_blocked(spark):
    sales, _, _ = inputs(spark)
    sales = sales.withColumn("_source_version", F.lit("snapshot-v1"))
    fact = sales.withColumnRenamed("price", "sales_value").withColumn(
        "transaction_count", F.lit(1)
    )
    audit = reconcile(sales, fact, {})
    assert audit["status"] == "PASSED"
    assert audit["transaction_source_versions"] == ["snapshot-v1"]
    mixed = sales.withColumn(
        "_source_version",
        F.when(F.col("source_record_id") == "a", F.lit("snapshot-v2")).otherwise(
            F.col("_source_version")
        ),
    )
    audit = reconcile(mixed, fact, {})
    assert audit["status"] == "FAILED"
    assert set(audit["transaction_source_versions"]) == {"snapshot-v1", "snapshot-v2"}
