"""Replay an immutable CSV snapshot into PostgreSQL, one chunk at a time."""

import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from scripts.phase0.source_identity import source_id
from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.settings import (
    aware_time,
    connect_database,
    project_path,
    replay_settings,
)

# Paths start at ecommerce/, regardless of the terminal's working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_FILE_PATH = PROJECT_ROOT / "tests/fixtures/phase1/transactions.csv"
MANIFEST_PATH = PROJECT_ROOT / "data/source_manifests/fixture-v2/transactions.json"

# Keep these settings unchanged when retrying the same logical replay.
DATASET_VERSION = "fixture-v2"
LOGICAL_FILENAME = "transactions.csv"
REPLAY_BATCH_ID = "batch-001"
AVAILABLE_AT = datetime(2026, 10, 28, 1, 0, tzinfo=UTC)
CHUNK_SIZE = 2

BUSINESS_FIELDS = ["t_dat", "customer_id", "article_id", "price", "sales_channel_id"]

INSERT_SQL = """
INSERT INTO source.sales_transactions (
    source_record_id, t_dat, customer_id, article_id, price,
    sales_channel_id, available_at, replay_batch_id,
    source_file, source_row_number
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

SELECT_SQL = """
SELECT t_dat, customer_id, article_id, price, sales_channel_id
FROM source.sales_transactions
WHERE source_record_id = %s
"""


def validate_source_manifest(csv_path, manifest_path, version, filename):
    """Reject a changed or incorrectly registered source before replay starts."""
    with open(manifest_path, encoding="utf-8") as file:
        manifest = json.load(file)

    if manifest.get("dataset_version") != version:
        raise ValueError("Manifest dataset_version does not match replay settings")
    if manifest.get("logical_filename") != filename:
        raise ValueError("Manifest logical_filename does not match replay settings")
    if manifest.get("checksum_algorithm") != "sha256":
        raise ValueError("Manifest checksum_algorithm must be sha256")

    actual_checksum = file_sha256(csv_path)
    if manifest.get("sha256") != actual_checksum:
        raise ValueError("Source checksum mismatch: investigate the registered version")


def build_record_value(source_row_number, row, settings=None):
    """Keep business values as strings and attach stable replay metadata."""
    version = settings["dataset_version"] if settings else DATASET_VERSION
    filename = (
        settings["transactions"]["logical_filename"] if settings else LOGICAL_FILENAME
    )
    published_at = aware_time(settings["published_at"]) if settings else AVAILABLE_AT
    batch_id = settings["batch_id"] if settings else REPLAY_BATCH_ID
    record_id = source_id(version, filename, source_row_number)
    return (
        record_id,  # 0: source_record_id
        row["t_dat"],  # 1: t_dat
        row["customer_id"],  # 2: customer_id
        row["article_id"],  # 3: article_id
        row["price"],  # 4: price
        row["sales_channel_id"],  # 5: sales_channel_id
        published_at,  # 6: available_at
        batch_id,  # 7: replay_batch_id
        filename,  # 8: source_file
        source_row_number,  # 9: source_row_number
    )


def process_chunk(conn, chunk):
    """Commit or roll back one chunk; the lab assumes a single replay writer."""
    inserted = 0
    already_present = 0

    # Separate blocks make the transaction and cursor lifetimes easier to see.
    with conn.transaction():  # noqa: SIM117
        with conn.cursor() as cur:
            for record in chunk:
                incoming_id = record[0]
                incoming_payload = record[1:6]

                cur.execute(SELECT_SQL, (incoming_id,))
                existing_payload = cur.fetchone()

                if existing_payload is None:
                    cur.execute(INSERT_SQL, record)
                    inserted += 1
                elif existing_payload == incoming_payload:
                    already_present += 1
                else:
                    raise ValueError(f"Conflicting immutable payload: {incoming_id}")

    # Only report success after the chunk transaction has committed.
    print(
        "Chunk:",
        len(chunk),
        "| Inserted:",
        inserted,
        "| Already present:",
        already_present,
    )
    return inserted, already_present


def replay_csv(conn, csv_path, chunk_size, settings=None):
    """Read bounded chunks with one global parsed row counter."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    total_inserted = 0
    total_already_present = 0
    chunk = []

    with open(csv_path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        missing_fields = [
            name for name in BUSINESS_FIELDS if name not in (reader.fieldnames or [])
        ]
        if missing_fields:
            raise ValueError(f"CSV is missing required columns: {missing_fields}")

        for row_number, row in enumerate(reader):
            # Broken CSV structure differs from malformed business values.
            if None in row or any(row[name] is None for name in BUSINESS_FIELDS):
                raise ValueError(f"Malformed CSV record at parsed row {row_number}")

            chunk.append(build_record_value(row_number, row, settings))
            if len(chunk) == chunk_size:
                inserted, already_present = process_chunk(conn, chunk)
                total_inserted += inserted
                total_already_present += already_present
                chunk = []

        if chunk:
            inserted, already_present = process_chunk(conn, chunk)
            total_inserted += inserted
            total_already_present += already_present

    return total_inserted, total_already_present


def main(settings=None):
    settings = settings or replay_settings()
    entry = settings["transactions"]
    # Verify the source before opening a database connection.
    validate_source_manifest(
        project_path(entry["csv"]),
        project_path(entry["manifest"]),
        settings["dataset_version"],
        entry["logical_filename"],
    )
    print(
        "Source manifest verified:",
        settings["dataset_version"],
        entry["logical_filename"],
    )

    with connect_database("writer") as conn:
        inserted, already_present = replay_csv(
            conn, project_path(entry["csv"]), settings["chunk_size"], settings
        )

    print("Total inserted:", inserted)
    print("Total already present:", already_present)
    print("Connection closed:", conn.closed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/phase1.json")
    main(replay_settings(parser.parse_args().config))
