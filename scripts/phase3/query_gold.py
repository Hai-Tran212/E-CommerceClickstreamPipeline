"""Print a bounded result from the documented Gold metric SQL."""

import argparse
from pathlib import Path

from src.gold.metrics import QUERIES, load_gold, query_metrics
from src.silver.runtime import local_session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--completion", type=Path, required=True)
    parser.add_argument("--query", choices=sorted(QUERIES), default="summary")
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    parser.add_argument("--article-id", action="append")
    parser.add_argument("--channel-code", action="append")
    parser.add_argument("--top-n", type=int)
    parser.add_argument("--ranking", choices=("dense", "exact"), default="dense")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.limit <= 1000:
        parser.error("--limit must be between 1 and 1000")
    spark = local_session()
    try:
        tables = load_gold(spark, args.completion)
        query_metrics(
            spark,
            tables,
            args.query,
            start_date=args.start_date,
            end_date=args.end_date,
            article_ids=args.article_id,
            channel_codes=args.channel_code,
            top_n=args.top_n,
            ranking=args.ranking,
        ).show(args.limit, truncate=False)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
