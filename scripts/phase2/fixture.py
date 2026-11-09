"""Synthetic workbook deliveries written through the real Bronze completion API.

This intentionally includes retry/invalid deliveries; it does not claim these
rows were extracted from the Phase 1 SQL server or HTTP service.
"""

import csv
from pathlib import Path

from src.ingestion.bronze import atomic_json, finish_window, start_attempt, write_batch
from src.silver.schemas import (
    ARTICLE_FIELDS,
    CUSTOMER_FIELDS,
    LINEAGE_FIELDS,
    TRANSACTION_FIELDS,
)

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
FIXED_TIME = "2026-10-02T01:00:00+00:00"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def fixture_rows(source, late=False, extended=False):
    rows = read_csv(FIXTURES / "phase2" / f"{source}.csv")
    if source == "transactions" and extended:
        rows += read_csv(FIXTURES / "phase0" / "transactions_extra.csv")
    if late and source in ("articles", "customers"):
        key = "article_id" if source == "articles" else "customer_id"
        late_rows = read_csv(FIXTURES / "phase0" / f"{source}_after_arrival.csv")
        existing = {row[key] for row in rows}
        rows += [row for row in late_rows if row[key] not in existing]
    return rows


def create_fixture(root, late=False, extended=False):
    root = Path(root)
    windows = {}
    for source in ("transactions", "customers", "articles"):
        fields = {
            "transactions": TRANSACTION_FIELDS,
            "customers": CUSTOMER_FIELDS,
            "articles": ARTICLE_FIELDS,
        }[source]
        raw_rows = fixture_rows(source, late, extended)
        rows = []
        for offset, raw in enumerate(raw_rows):
            row = dict.fromkeys(fields + LINEAGE_FIELDS, "")
            row.update(raw)
            identity = (
                raw["source_record_id"]
                if source == "transactions"
                else raw["article_id" if source == "articles" else "customer_id"]
            )
            row.update(
                {
                    "_run_id": "workbook",
                    "_ingested_at": FIXED_TIME,
                    "_source": source,
                    "_source_file": f"{source}.csv",
                    "_source_record_id": identity,
                    "_source_version": "workbook-v1",
                    "_schema_version": "1",
                }
            )
            if source == "transactions":
                row.update(
                    {
                        "source_file": "transactions.csv",
                        "source_row_number": offset,
                        "replay_batch_id": "workbook",
                    }
                )
            elif source == "customers":
                row.update({"updated_at": FIXED_TIME, "replay_batch_id": "workbook"})
            rows.append(row)
        plan = {
            "source": source,
            "run_id": "workbook",
            "source_version": "workbook-v1",
            "source_file": f"{source}.csv",
            "cursor_before": None,
        }
        attempt, number = start_attempt(root, source, "workbook", plan)
        after = str(len(rows))
        metadata = {**plan, "cursor_after": after, "attempt": number}
        response = None
        if source == "articles":
            response = {
                "schema_version": "1",
                "snapshot_version": "workbook-v1",
                "items": raw_rows,
                "next_page_token": None,
            }
        write_batch(
            attempt,
            1,
            rows,
            metadata,
            "jsonl" if source == "articles" else "parquet",
            raw_response=response,
        )
        finish_window(attempt.parent, plan, after)
        windows[source] = [str((attempt.parent / "completion.json").resolve())]
    config = {"windows": windows}
    atomic_json(root / "config.json", config)
    return config
