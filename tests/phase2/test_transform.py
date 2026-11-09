from decimal import Decimal

import pytest

pytest.importorskip("pyspark")
from pyspark.sql import functions as F
from pyspark.sql.types import StructType

from src.silver.identity import resolve_identity
from src.silver.integration import sales_totals
from src.silver.schemas import TRANSACTION_FIELDS, TRANSACTION_SCHEMA
from src.silver.transform import classify_transactions


def deliveries(spark, changes):
    rows = []
    for offset, change in enumerate(changes):
        row = {field.name: "" for field in TRANSACTION_SCHEMA.fields}
        row.update(
            {
                "source_record_id": f"tx{offset}",
                "t_dat": "2026-10-01",
                "customer_id": "c1",
                "article_id": "0001",
                "price": "1.00",
                "sales_channel_id": "1",
                "source_row_number": offset,
                "_source_version": "v1",
                "_ingested_at": "2026-10-02T01:00:00+00:00",
                "_run_id": "run",
                "_bronze_file": "fixture",
                "_row_offset": offset,
            }
        )
        row.update(change)
        rows.append(row)
    schema = (
        StructType(list(TRANSACTION_SCHEMA.fields))
        .add("_bronze_file", "string")
        .add("_row_offset", "long")
    )
    return spark.createDataFrame(rows, schema)


def test_exact_decimal_and_multiple_reasons(spark):
    cases = [
        {"price": "0.123456789012345678901"},
        {"price": "1.1234567890123456789011"},
        {"price": "1.230000000000000000000000"},
        {"price": "not-a-number", "t_dat": "not-a-date"},
        {"price": ""},
        {"price": "NaN"},
        {"price": "-0.01"},
        {"price": "10000000"},
        {"price": "1e-21"},
        {"price": "1e-22"},
        {"t_dat": "2026-1-01"},
        {"t_dat": "2026-02-30"},
        {"article_id": "  ", "sales_channel_id": None},
        {"price": "Infinity"},
        {"price": "0"},
        {"price": ".1"},
        {"price": "1.2300e-2"},
        {"price": "1e9223372036854775807"},
    ]
    checked = classify_transactions(deliveries(spark, cases))
    result = {row.source_record_id: row for row in checked.collect()}
    assert result["tx0"].price == Decimal("0.123456789012345678901")
    assert result["tx1"].violation_reasons == ["PRICE_PRECISION_EXCEEDED"]
    assert result["tx2"].price == Decimal("1.23")
    assert set(result["tx3"].violation_reasons) == {"INVALID_DATE", "INVALID_PRICE"}
    assert result["tx4"].violation_reasons == ["MISSING_PRICE"]
    assert result["tx5"].violation_reasons == ["INVALID_PRICE"]
    assert result["tx6"].violation_reasons == ["NEGATIVE_PRICE"]
    assert result["tx7"].violation_reasons == ["PRICE_PRECISION_EXCEEDED"]
    assert result["tx8"].price == Decimal("1e-21")
    assert result["tx9"].violation_reasons == ["PRICE_PRECISION_EXCEEDED"]
    for index in (10, 11):
        assert result[f"tx{index}"].violation_reasons == ["INVALID_DATE"]
    assert set(result["tx12"].violation_reasons) == {
        "MISSING_ARTICLE_ID",
        "UNEXPECTED_CHANNEL",
    }
    assert result["tx13"].violation_reasons == ["INVALID_PRICE"]
    assert result["tx14"].price == 0
    assert result["tx15"].price == Decimal(".1")
    assert result["tx16"].price == Decimal(".0123")
    assert result["tx17"].violation_reasons == ["PRICE_PRECISION_EXCEEDED"]
    assert result["tx1"].price_raw == cases[1]["price"]
    assert sales_totals(checked.filter(F.col("source_record_id").isin("tx0", "tx8")))[
        "value"
    ] == Decimal("0.123456789012345678902")


def test_retries_purchases_conflicts_missing_identity_and_order(spark):
    frame = deliveries(
        spark,
        [
            {
                "source_record_id": "a",
                "_run_id": "z",
                "_ingested_at": "2026-10-02T01:00:00Z",
            },
            {
                "source_record_id": "a",
                "_run_id": "a",
                "_ingested_at": "2026-10-02T09:00:00+07:00",
            },
            {"source_record_id": "b"},
            {"source_record_id": "conflict", "price": "1.00"},
            {"source_record_id": "conflict", "price": "invalid"},
            {"source_record_id": None},
            {"source_record_id": " "},
        ],
    )
    unique, errors = resolve_identity(frame, "source_record_id", TRANSACTION_FIELDS)
    winners = {row.source_record_id: row for row in unique.collect()}
    assert set(winners) == {"a", "b"}
    assert winners["a"]._run_id == "a"  # later INSTANT, despite smaller run ID
    assert winners["a"]._delivery_count == 2
    assert errors.count() == 4
    assert (
        errors.filter(
            F.array_contains("violation_reasons", "IMMUTABLE_ID_CONFLICT")
        ).count()
        == 2
    )
    again, _ = resolve_identity(
        frame.repartition(3), "source_record_id", TRANSACTION_FIELDS
    )
    assert unique.exceptAll(again).count() == again.exceptAll(unique).count() == 0
