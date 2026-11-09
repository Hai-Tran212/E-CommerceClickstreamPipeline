"""Run the checked-in Spark SQL against a selected immutable Gold star."""

from datetime import date
from pathlib import Path, PureWindowsPath

from pyspark.sql import functions as F

from src.gold.pipeline import read_table
from src.ingestion.bronze import load_json

SQL_ROOT = Path(__file__).resolve().parents[2] / "sql" / "gold"
QUERIES = {"summary", "daily", "channel", "article", "channel_share", "monthly_ranking"}


def load_gold(spark, completion_path):
    path = Path(completion_path).resolve()
    release = load_json(path)
    if (
        release.get("status") != "COMPLETED"
        or release.get("scope") != "complete_selected_silver_release"
        or release.get("input_plan", {}).get("contract") != "phase3-v1"
    ):
        raise ValueError("Select a completed phase3-v1 Gold release")
    tables = {}
    for name in (
        "fact_sales_transactions",
        "dim_dates",
        "dim_articles",
        "dim_customers",
        "dim_channels",
    ):
        reference = release["tables"][name]
        parts = PureWindowsPath(reference["path"]).parts
        if (
            len(parts) < 2
            or not parts[-2].startswith("attempt-")
            or parts[-1] != name
            or ".." in parts
            or type(reference["version"]) is not int
            or reference["version"] < 0
        ):
            raise ValueError(
                "Gold must reference a local attempt and pinned Delta version"
            )
        tables[name] = read_table(
            spark,
            {
                "path": str(path.parent.joinpath(*parts[-2:])),
                "version": reference["version"],
            },
        )
    return tables


def select_population(tables, start_date=None, end_date=None, article_ids=None):
    """Apply inclusive date/article filters once for both numerator and denominator."""
    start = date.fromisoformat(start_date) if start_date else None
    end = date.fromisoformat(end_date) if end_date else None
    if start and end and start > end:
        raise ValueError("start_date must not be after end_date")
    selected = tables["fact_sales_transactions"]
    if start:
        selected = selected.filter(F.col("transaction_date") >= F.lit(start))
    if end:
        selected = selected.filter(F.col("transaction_date") <= F.lit(end))
    if article_ids is not None:
        selected = selected.filter(F.col("article_id").isin(list(article_ids)))
    return selected


def query_metrics(
    spark,
    tables,
    name,
    *,
    start_date=None,
    end_date=None,
    article_ids=None,
    channel_codes=None,
    top_n=None,
    ranking="dense",
):
    """Session-local views: callers sharing a Spark session must run sequentially."""
    if name not in QUERIES:
        raise ValueError(f"Unknown metric query: {name}")
    if ranking not in ("dense", "exact"):
        raise ValueError("ranking must be dense or exact")
    if top_n is not None and (type(top_n) is not int or top_n < 1):
        raise ValueError("top_n must be a positive integer")
    if channel_codes is not None and name not in ("channel", "channel_share"):
        raise ValueError("Channel display filters apply only to channel queries")
    if top_n is not None and name != "monthly_ranking":
        raise ValueError("top_n applies only to monthly_ranking")
    selected = select_population(tables, start_date, end_date, article_ids)
    selected.createOrReplaceTempView("gold_selected_sales")
    for dimension in ("dim_dates", "dim_articles", "dim_channels"):
        tables[dimension].createOrReplaceTempView(f"gold_{dimension}")
    result = spark.sql((SQL_ROOT / f"{name}.sql").read_text(encoding="utf-8"))
    if channel_codes is not None:
        result = result.filter(F.col("channel_code").isin(list(channel_codes)))
    if top_n is not None:
        result = result.filter(
            F.col("sales_rank" if ranking == "dense" else "row_position") <= top_n
        )
    return result
