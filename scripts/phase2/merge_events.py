"""Incremental raw-event ledger; complete lookup refresh is a separate rebuild."""

import argparse
from pathlib import Path

from src.ingestion.bronze import load_json
from src.silver.identity import resolve_identity
from src.silver.inputs import read_sql, selected_pages
from src.silver.runtime import local_session
from src.silver.schemas import TRANSACTION_FIELDS
from src.silver.storage import merge_events


def main():
    parser = argparse.ArgumentParser(
        description="Insert immutable events without deleting history"
    )
    parser.add_argument("--config", type=Path, default=Path("config/phase2.json"))
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    spark = local_session()
    try:
        config = load_json(args.config)
        pages = selected_pages(config["windows"]["transactions"], "transactions")
        deliveries = read_sql(spark, pages, "transactions")
        events, errors = resolve_identity(
            deliveries, "source_record_id", TRANSACTION_FIELDS
        )
        if errors.limit(1).count():
            raise ValueError(
                "Resolve identity exceptions in a Silver release before ledger insertion"
            )
        ledger = merge_events(spark, events, args.ledger)
        print(f"Ledger distinct events: {ledger.count()}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
