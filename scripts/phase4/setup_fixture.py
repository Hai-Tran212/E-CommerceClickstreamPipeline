"""Seed only the dedicated phase4 database; existing phase1 data is untouched."""

import csv
import os

from scripts.phase1.apply_source_schema import apply_source_schema
from scripts.phase1.register_sources import register_source
from scripts.phase1.replay_customers import replay_csv
from scripts.phase1.replay_transactions import build_record_value, process_chunk
from scripts.phase1.setup_source_roles import setup_roles
from src.ingestion.settings import aware_time, connect_database, project_path


def main():
    if os.environ.get("POSTGRES_DB") != "ecommerce_phase4":
        raise ValueError(
            "Fixture setup requires the isolated ecommerce_phase4 database"
        )
    settings = {
        "dataset_version": "phase4-fixture-v1",
        "batch_id": "phase4-fixture",
        "published_at": "2026-10-28T01:00:00+00:00",
        "transactions": {"logical_filename": "transactions.csv"},
    }
    root = project_path("data/phase4/source_manifests")
    transactions = project_path("tests/fixtures/phase4/transactions.csv")
    customers = project_path("tests/fixtures/phase1/customers.csv")
    for source, path in (("transactions", transactions), ("customers", customers)):
        register_source(
            path, root / f"{source}.json", settings["dataset_version"], f"{source}.csv"
        )
    with connect_database("owner") as conn:
        apply_source_schema(conn)
        setup_roles(conn)
    with connect_database("writer") as conn:
        with transactions.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        for offset, row in enumerate(rows):
            record_settings = dict(settings)
            if offset >= 3:
                record_settings["published_at"] = "2026-10-29T01:00:00+00:00"
            process_chunk(conn, [build_record_value(offset, row, record_settings)])
        inserted, existing = replay_csv(
            conn,
            customers,
            2,
            aware_time(settings["published_at"]),
            settings["batch_id"],
        )
    print(
        f"Fixture ready: six sales, three customers; customers inserted={inserted}, existing={existing}"
    )


if __name__ == "__main__":
    main()
