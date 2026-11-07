"""Publish the frozen customer snapshot; this is not customer change history."""

import argparse
import csv

from scripts.phase1.replay_transactions import validate_source_manifest
from src.ingestion.settings import (
    aware_time,
    connect_database,
    project_path,
    replay_settings,
)

FIELDS = [
    "customer_id",
    "FN",
    "Active",
    "club_member_status",
    "fashion_news_frequency",
    "age",
    "postal_code",
]
SELECT_SQL = """SELECT customer_id, fn, active, club_member_status,
    fashion_news_frequency, age, postal_code
    FROM source.customers WHERE customer_id = %s"""
INSERT_SQL = """INSERT INTO source.customers
    (customer_id, fn, active, club_member_status, fashion_news_frequency,
     age, postal_code, updated_at, replay_batch_id)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"""


def process_chunk(conn, records):
    inserted = already_present = 0
    with conn.transaction(), conn.cursor() as cur:
        for record in records:
            cur.execute(SELECT_SQL, (record[0],))
            existing = cur.fetchone()
            if existing is None:
                cur.execute(INSERT_SQL, record)
                inserted += 1
            elif existing == record[:7]:
                already_present += 1
            else:
                raise ValueError(f"Conflicting immutable customer: {record[0]}")
    return inserted, already_present


def replay_csv(conn, path, chunk_size, published_at, batch_id):
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    inserted = already_present = 0
    chunk = []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected customer CSV header")
        for number, row in enumerate(reader):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed customer CSV row: {number}")
            chunk.append(tuple(row[name] for name in FIELDS) + (published_at, batch_id))
            if len(chunk) == chunk_size:
                added, present = process_chunk(conn, chunk)
                inserted += added
                already_present += present
                chunk = []
        if chunk:
            added, present = process_chunk(conn, chunk)
            inserted += added
            already_present += present
    return inserted, already_present


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/phase1.json")
    settings = replay_settings(parser.parse_args().config)
    entry = settings["customers"]
    validate_source_manifest(
        project_path(entry["csv"]),
        project_path(entry["manifest"]),
        settings["dataset_version"],
        entry["logical_filename"],
    )
    with connect_database("writer") as conn:
        result = replay_csv(
            conn,
            project_path(entry["csv"]),
            settings["chunk_size"],
            aware_time(settings["published_at"]),
            settings["batch_id"],
        )
    print("Customers inserted / already present:", result)


if __name__ == "__main__":
    main()
