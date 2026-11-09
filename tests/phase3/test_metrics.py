from decimal import Decimal

import pytest

pytest.importorskip("pyspark")
from pyspark.sql import functions as F

from src.gold.metrics import query_metrics
from src.gold.model import build_gold
from tests.phase3.test_model import inputs


@pytest.fixture(scope="module")
def star(spark):
    tables, _ = build_gold(*inputs(spark))
    return tables


def test_hand_calculated_metrics_filters_empty_and_zero(spark, star):
    result = query_metrics(spark, star, "summary").first()
    assert result.transaction_lines == 5
    assert result.sales_value == 60
    assert result.known_purchasing_customers == 2
    assert result.average_line_value == 12
    assert query_metrics(spark, star, "daily").count() == 2
    articles = {
        row.article_id: row.sales_value
        for row in query_metrics(spark, star, "article").collect()
    }
    assert articles == {"0001": 40, "0002": 5, None: 15}
    channels = {
        row.channel_code: row.sales_value
        for row in query_metrics(spark, star, "channel").collect()
    }
    assert channels == {"1": 40, "2": 20}
    share = query_metrics(spark, star, "channel_share", channel_codes=["2"]).first()
    assert share.denominator_sales_value == 60
    assert abs(share.channel_share - Decimal(1) / 3) < Decimal("0.000001")
    filtered = query_metrics(spark, star, "channel_share", article_ids=["0001"]).first()
    assert filtered.channel_share == 1
    assert filtered.denominator_sales_value == 40
    day = query_metrics(spark, star, "summary", end_date="2026-10-01").first()
    assert day.sales_value == 20 and day.transaction_lines == 2
    empty = query_metrics(spark, star, "summary", article_ids=[]).first()
    assert (
        empty.sales_value
        == empty.transaction_lines
        == empty.known_purchasing_customers
        == 0
    )
    assert empty.average_line_value is None
    assert query_metrics(spark, star, "channel_share", article_ids=[]).count() == 0
    zero = {
        **star,
        "fact_sales_transactions": star["fact_sales_transactions"].withColumn(
            "sales_value", F.lit(0).cast("decimal(28,21)")
        ),
    }
    assert query_metrics(spark, zero, "summary").first().average_line_value == 0
    assert all(
        row.channel_share is None
        for row in query_metrics(spark, zero, "channel_share").collect()
    )
    with pytest.raises(ValueError, match="start_date"):
        query_metrics(
            spark, star, "summary", start_date="2026-11-01", end_date="2026-10-01"
        )


def test_21_place_source_values_are_not_rounded_in_totals(spark, star):
    fact = (
        star["fact_sales_transactions"]
        .filter("source_record_id IN ('a', 'b')")
        .withColumn(
            "sales_value",
            F.when(F.col("source_record_id") == "a", F.lit("0.123456789012345678901"))
            .otherwise(F.lit("0.000000000000000000001"))
            .cast("decimal(28,21)"),
        )
    )
    assert query_metrics(
        spark, {**star, "fact_sales_transactions": fact}, "summary"
    ).first().sales_value == Decimal("0.123456789012345678902")


def test_monthly_aggregate_then_rank_ties_unknown_and_exact_n(spark, star):
    fact = spark.createDataFrame(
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
    dates = spark.createDataFrame(
        [(20261001, 2026, 10), (20261101, 2026, 11)],
        "date_key int, year int, month int",
    )
    articles = star["dim_articles"].unionByName(
        star["dim_articles"]
        .filter("article_key = 1")
        .withColumn("article_key", F.lit(3).cast("long"))
        .withColumn("article_id", F.lit("0003"))
    )
    tables = {
        **star,
        "fact_sales_transactions": fact,
        "dim_dates": dates,
        "dim_articles": articles,
    }
    result = query_metrics(spark, tables, "monthly_ranking").collect()
    assert [(r.month, r.article_key, r.sales_value, r.sales_rank) for r in result] == [
        (10, 1, 20, 1),
        (10, 2, 20, 1),
        (10, 3, 10, 2),
        (11, 3, 5, 1),
    ]
    dense = query_metrics(spark, tables, "monthly_ranking", top_n=1).collect()
    assert len(dense) == 3  # Two tied October articles plus November.
    exact = query_metrics(
        spark, tables, "monthly_ranking", top_n=1, ranking="exact"
    ).collect()
    assert [(r.month, r.article_key) for r in exact] == [(10, 1), (11, 3)]
