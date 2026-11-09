"""Exact left joins and explicit populations for quality measurements."""

from decimal import Decimal, localcontext

from pyspark.sql import functions as F

from src.silver.identity import assert_unique, blank, reason_array
from src.silver.schemas import TOTAL_TYPE


def sales_totals(frame):
    row = frame.agg(
        F.count("*").alias("rows"),
        F.sum(F.col("price").cast(TOTAL_TYPE)).alias("value"),
    ).first()
    if row["rows"] and row["value"] is None:
        raise ValueError("Sales total overflowed or contains no valid prices")
    return {"rows": row["rows"], "value": row["value"] or Decimal(0)}


def assert_same_sales(before, after):
    first, second = sales_totals(before), sales_totals(after)
    if first != second:
        raise ValueError("Join changed accepted row count or exact Sales Value")
    ids = ["source_record_id"]
    if (
        before.select(ids).exceptAll(after.select(ids)).limit(1).count()
        or after.select(ids).exceptAll(before.select(ids)).limit(1).count()
    ):
        raise ValueError("Join changed accepted event IDs")
    return first


def enrich_sales(accepted, articles, customers):
    assert_unique(articles, "article_id")
    assert_unique(customers, "customer_id")
    article_lookup = articles.select(
        "article_id",
        "prod_name",
        "detail_desc",
        "product_type_no",
        "product_type_name",
        "product_group_name",
        "garment_group_no",
        "colour_group_code",
        F.lit(True).alias("_catalog_found"),
    )
    customer_lookup = customers.select(
        "customer_id", F.lit(True).alias("_customer_found")
    )
    enriched = accepted.join(article_lookup, "article_id", "left").join(
        customer_lookup, "customer_id", "left"
    )
    enriched = (
        enriched.withColumn(
            "catalog_match_status",
            F.when(F.col("_catalog_found").isNull(), "MISSING_CATALOG").otherwise(
                "MATCHED"
            ),
        )
        .withColumn(
            "customer_match_status",
            F.when(F.col("_customer_found").isNull(), "MISSING_CUSTOMER").otherwise(
                "MATCHED"
            ),
        )
        .withColumn(
            "warning_reasons",
            reason_array(
                F.when(
                    F.col("_catalog_found").isNull(), F.lit("MISSING_ARTICLE_LOOKUP")
                ),
                F.when(
                    F.col("_customer_found").isNull(), F.lit("MISSING_CUSTOMER_LOOKUP")
                ),
                F.when(
                    F.col("_catalog_found").isNotNull() & blank("detail_desc"),
                    F.lit("MISSING_DETAIL_DESC"),
                ),
            ),
        )
    )
    # Keep raw references. Gold will assign surrogate Unknown keys in Phase 3.
    return enriched


def fraction(numerator, denominator):
    if denominator == 0:
        return None
    with localcontext() as context:
        context.prec = 50
        return str(Decimal(numerator) / Decimal(denominator))


def quality_metrics(enriched, articles, customers):
    total = sales_totals(enriched)
    result = {"accepted": {"rows": total["rows"], "value": str(total["value"])}}
    for entity, marker in (
        ("article", "_catalog_found"),
        ("customer", "_customer_found"),
    ):
        affected = sales_totals(enriched.filter(F.col(marker).isNull()))
        result[f"missing_{entity}_reference"] = {
            "affected_sales": affected["rows"],
            "accepted_sales": total["rows"],
            "row_fraction": fraction(affected["rows"], total["rows"]),
            "affected_value": str(affected["value"]),
            "accepted_value": str(total["value"]),
            "value_fraction": fraction(affected["value"], total["value"]),
        }
    article_count = articles.count()
    missing_description = articles.filter(blank("detail_desc")).count()
    result["article_description_completeness"] = {
        "incomplete_articles": missing_description,
        "inspected_articles": article_count,
        "fraction": fraction(missing_description, article_count),
    }
    result["customer_age_warnings"] = customers.filter(
        F.size("warning_reasons") > 0
    ).count()
    return result


def hierarchy_metrics(articles):
    mappings = articles.groupBy("product_type_no").agg(
        F.countDistinct("product_group_name").alias("parent_count")
    )
    return {
        "candidate": "product_type_no -> product_group_name",
        "ambiguous_or_missing_parent_codes": mappings.filter(
            F.col("parent_count") != 1
        ).count(),
        "blank_child_or_parent_records": articles.filter(
            blank("product_type_no") | blank("product_group_name")
        ).count(),
        "decision": "Keep independent classification columns, one row per article; no universal hierarchy asserted.",
        "scope": "selected catalog snapshot only",
    }
