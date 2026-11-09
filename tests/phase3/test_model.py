from datetime import date
from decimal import Decimal

import pytest

pytest.importorskip("pyspark")
from pyspark.sql import functions as F

from src.gold.model import build_dimensions, build_fact, build_gold
from src.silver.schemas import ARTICLE_FIELDS, CUSTOMER_FIELDS


def inputs(spark):
    sales = spark.createDataFrame(
        [
            ("a", date(2026, 10, 1), "c1", "0001", "1", Decimal(10)),
            ("b", date(2026, 10, 1), "c1", "0001", "1", Decimal(10)),
            ("c", date(2026, 10, 3), "c1", "0999", "2", Decimal(15)),
            ("d", date(2026, 10, 3), "c999", "0001", "1", Decimal(20)),
            ("e", date(2026, 10, 3), "c2", "0002", "2", Decimal(5)),
        ],
        "source_record_id string, transaction_date date, customer_id string, "
        "article_id string, sales_channel_id string, price decimal(28,21)",
    )
    articles = spark.createDataFrame(
        [
            (key, None, name, *([None] * (len(ARTICLE_FIELDS) - 3)))
            for key, name in [("0001", "Jacket"), ("0002", "Shirt")]
        ],
        ", ".join(f"{name} string" for name in ARTICLE_FIELDS),
    )
    customers = spark.createDataFrame(
        [(key, *([None] * (len(CUSTOMER_FIELDS) - 1))) for key in ("c1", "c2")],
        ", ".join(f"{name} string" for name in CUSTOMER_FIELDS),
    )
    return sales, articles, customers


def test_grain_unknowns_calendar_and_late_rebuild(spark):
    sales, articles, customers = inputs(spark)
    tables, report = build_gold(sales, articles, customers)
    fact = tables["fact_sales_transactions"]
    assert fact.count() == 5
    assert fact.agg(F.sum("sales_value")).first()[0] == 60
    assert fact.filter("article_key = -1").first().source_record_id == "c"
    assert fact.filter("customer_key = -1").first().source_record_id == "d"
    assert tables["dim_dates"].filter("date_key <> -1").count() == 3
    assert report["dimensions"]["dim_dates"]["first_day"] == "2026-10-01"
    assert report["dimensions"]["dim_dates"]["last_day"] == "2026-10-03"
    assert all(item["rows"] == 5 for item in report["join_boundaries"])
    late_articles = articles.unionByName(
        articles.limit(1).withColumn("article_id", F.lit("0999"))
    )
    late_customers = customers.unionByName(
        customers.limit(1).withColumn("customer_id", F.lit("c999"))
    )
    late, _ = build_gold(sales, late_articles, late_customers)
    refreshed = late["fact_sales_transactions"]
    assert refreshed.filter("article_key = -1 OR customer_key = -1").count() == 0
    assert (
        fact.select("source_record_id", "sales_value")
        .exceptAll(refreshed.select("source_record_id", "sales_value"))
        .count()
        == 0
    )


def test_duplicate_dimensions_and_missing_coverage_block(spark):
    sales, articles, customers = inputs(spark)
    with pytest.raises(ValueError, match="accepted typed Silver"):
        build_gold(sales.withColumn("sales_channel_id", F.lit("3")), articles, customers)
    dimensions = build_dimensions(sales, articles, customers)
    duplicate = {
        **dimensions,
        "dim_articles": dimensions["dim_articles"].unionByName(
            dimensions["dim_articles"].filter("article_id = '0001'")
        ),
    }
    with pytest.raises(ValueError, match="Duplicate"):
        build_fact(sales, duplicate)
    missing_date = {
        **dimensions,
        "dim_dates": dimensions["dim_dates"].filter("date_key <> 20261003"),
    }
    with pytest.raises(ValueError, match="gaps|Uncovered"):
        build_fact(sales, missing_date)
    missing_channel = {
        **dimensions,
        "dim_channels": dimensions["dim_channels"].filter("channel_key <> 2"),
    }
    with pytest.raises(ValueError, match="Uncovered"):
        build_fact(sales, missing_channel)


def test_empty_accepted_population_has_only_unknown_calendar(spark):
    sales, articles, customers = inputs(spark)
    tables, _ = build_gold(sales.limit(0), articles, customers)
    assert tables["fact_sales_transactions"].count() == 0
    assert tables["dim_dates"].count() == 1
    assert tables["dim_channels"].count() == 1
