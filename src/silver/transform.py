"""Native Spark expressions: parsing, all rejection reasons, optional attributes."""

from pyspark.sql import functions as F

from src.silver.identity import blank, reason_array
from src.silver.schemas import PRICE_TYPE


def price_checks(raw_name="price_raw"):
    """Check exact decimal fit BEFORE Spark can round a cast, without Python UDFs.

    For 1.2300e-2: significant digits=123, effective scale=4 -> 0.0123.
    Removing insignificant zeros permits extra trailing fractional zeros.
    """
    text = F.trim(F.coalesce(F.col(raw_name), F.lit("")))
    syntax = text.rlike(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$")
    mantissa = F.regexp_extract(text, r"^([+-]?[0-9.]+)", 1)
    digits = F.regexp_replace(mantissa, r"[^0-9]", "")
    significant = F.regexp_replace(F.regexp_replace(digits, r"^0+", ""), r"0+$", "")
    fraction = F.regexp_extract(mantissa, r"\.([0-9]*)$", 1)
    exponent_text = F.regexp_extract(text, r"[eE]([+-]?[0-9]+)$", 1)
    # Spark 3.5 Column has no try_cast method; SQL expr works on all supported runtimes.
    exponent = F.expr(
        f"try_cast(regexp_extract(trim(`{raw_name}`), '[eE]([+-]?[0-9]+)$', 1) AS bigint)"
    )
    exponent = F.when(exponent_text == "", F.lit(0)).otherwise(exponent)
    trailing = F.length(F.regexp_extract(digits, r"(0*)$", 1))
    # Bound the exponent before arithmetic (also avoids BIGINT overflow).
    bounded_exponent = F.when(exponent.between(-2147483647, 2147483647), exponent)
    scale = F.length(fraction) - bounded_exponent - trailing
    fits = (F.length(significant) == 0) | (
        bounded_exponent.isNotNull()
        & (scale <= 21)
        & (F.length(significant) - scale <= 7)
    )
    return syntax, F.coalesce(fits, F.lit(False))


def classify_transactions(events):
    typed = events.withColumnRenamed("price", "price_raw")
    syntax, fits = price_checks()
    typed = (
        typed.withColumn("transaction_date", F.expr("try_cast(t_dat AS date)"))
        .withColumn(
            "price",
            F.when(syntax & fits, F.expr(f"try_cast(price_raw AS {PRICE_TYPE})")),
        )
        .withColumn("available_at_utc", F.expr("try_cast(available_at AS timestamp)"))
    )
    valid_date = (
        F.col("t_dat").rlike(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
        & F.col("transaction_date").isNotNull()
    )
    reasons = reason_array(
        F.when(~F.coalesce(valid_date, F.lit(False)), F.lit("INVALID_DATE")),
        F.when(blank("article_id"), F.lit("MISSING_ARTICLE_ID")),
        F.when(blank("price_raw"), F.lit("MISSING_PRICE")),
        F.when(~blank("price_raw") & ~syntax, F.lit("INVALID_PRICE")),
        F.when(
            syntax & (~fits | F.col("price").isNull()),
            F.lit("PRICE_PRECISION_EXCEEDED"),
        ),
        F.when(F.col("price") < 0, F.lit("NEGATIVE_PRICE")),
        F.when(
            ~F.coalesce(F.col("sales_channel_id").isin("1", "2"), F.lit(False)),
            F.lit("UNEXPECTED_CHANNEL"),
        ),
    )
    return typed.withColumn("violation_reasons", reasons)


def type_customers(customers):
    typed = (
        customers.withColumnRenamed("age", "age_raw")
        .withColumn("age", F.expr("try_cast(age_raw AS int)"))
        .withColumn("updated_at_utc", F.expr("try_cast(updated_at AS timestamp)"))
    )
    # Age/flag meanings are unverified. Blank flags remain blank, never False.
    return typed.withColumn(
        "warning_reasons",
        reason_array(
            F.when(~blank("age_raw") & F.col("age").isNull(), F.lit("INVALID_AGE")),
            F.when(blank("age_raw"), F.lit("MISSING_AGE")),
        ),
    )
