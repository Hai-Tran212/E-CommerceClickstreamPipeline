"""Unit checks and opt-in PostgreSQL checks using session-local temp tables."""

import json
import os
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv

from scripts.phase1 import replay_transactions as replay

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = PROJECT_ROOT / "tests/fixtures/phase1/transactions.csv"
BUSINESS_ROWS = [
    ("2026-10-01", "c1", "0007", "10.00", "1"),
    ("2026-10-01", "c1", "0007", "10.00", "1"),
    ("2026-10-02", "c2", "0008", "5.00", "2"),
]


def make_record(row_number, values):
    row = dict(zip(replay.BUSINESS_FIELDS, values))
    return replay.build_record_value(row_number, row)


def write_manifest(tmp_path, **changes):
    manifest = {
        "dataset_version": "fixture-v2",
        "logical_filename": "transactions.csv",
        "checksum_algorithm": "sha256",
        "sha256": replay.file_sha256(FIXTURE_PATH),
    }
    manifest.update(changes)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_matching_manifest_is_accepted(tmp_path):
    manifest_path = write_manifest(tmp_path)
    replay.validate_source_manifest(
        FIXTURE_PATH, manifest_path, "fixture-v2", "transactions.csv"
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("dataset_version", "different-version"),
        ("logical_filename", "different.csv"),
        ("checksum_algorithm", "md5"),
    ],
)
def test_wrong_manifest_registration_is_rejected(tmp_path, field, value):
    manifest_path = write_manifest(tmp_path, **{field: value})
    with pytest.raises(ValueError, match=field):
        replay.validate_source_manifest(
            FIXTURE_PATH, manifest_path, "fixture-v2", "transactions.csv"
        )


def test_changed_source_is_rejected_before_connect(tmp_path, monkeypatch):
    manifest_path = write_manifest(tmp_path)
    changed_path = tmp_path / "changed.csv"
    original = FIXTURE_PATH.read_text(encoding="utf-8")
    changed_path.write_text(original.replace("10.00", "99.00", 1), encoding="utf-8")

    settings = replay.replay_settings()
    settings["transactions"]["csv"] = str(changed_path)
    settings["transactions"]["manifest"] = str(manifest_path)

    def unexpected_connect(*args, **kwargs):
        pytest.fail("A mismatched source must be rejected before connecting")

    monkeypatch.setattr(replay, "connect_database", unexpected_connect)
    with pytest.raises(ValueError, match="checksum mismatch"):
        replay.main(settings)


def test_missing_manifest_is_not_created_automatically(tmp_path):
    missing_path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        replay.validate_source_manifest(
            FIXTURE_PATH, missing_path, "fixture-v2", "transactions.csv"
        )
    assert not missing_path.exists()


def test_raw_business_values_are_not_cleaned_by_replay():
    raw = ("not-a-date", "c1", "0007", "not-a-number", "")
    record = make_record(0, raw)
    assert record[1:6] == raw
    assert len(record) == 10
    assert record[6].tzinfo is not None


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_nonpositive_chunk_size_is_rejected(chunk_size):
    with pytest.raises(ValueError, match="positive"):
        replay.replay_csv(None, FIXTURE_PATH, chunk_size)


def test_missing_csv_columns_are_reported(tmp_path):
    path = tmp_path / "bad-header.csv"
    path.write_text("article_id,price\n0007,10.00\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        replay.replay_csv(None, path, 2)


def test_missing_csv_field_is_reported(tmp_path):
    path = tmp_path / "short-row.csv"
    path.write_text(
        "t_dat,customer_id,article_id,price,sales_channel_id\n"
        "2026-10-01,c1,0007,10.00\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Malformed CSV record"):
        replay.replay_csv(None, path, 2)


@pytest.fixture
def pg_connection(monkeypatch):
    if os.environ.get("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set RUN_POSTGRES_TESTS=1 to run local PostgreSQL checks")

    load_dotenv(PROJECT_ROOT / ".env")
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
        autocommit=True,
    ) as conn:
        # Copy the real column types and constraints, but none of its data.
        with conn.cursor() as cur:
            cur.execute(
                "CREATE TEMP TABLE replay_test "
                "(LIKE source.sales_transactions INCLUDING ALL)"
            )

        monkeypatch.setattr(
            replay,
            "INSERT_SQL",
            replay.INSERT_SQL.replace(
                "source.sales_transactions", "pg_temp.replay_test"
            ),
        )
        monkeypatch.setattr(
            replay,
            "SELECT_SQL",
            replay.SELECT_SQL.replace(
                "source.sales_transactions", "pg_temp.replay_test"
            ),
        )
        yield conn


def stored_rows(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT source_record_id, t_dat, customer_id, article_id, price,
                   sales_channel_id, available_at, replay_batch_id,
                   source_file, source_row_number
            FROM pg_temp.replay_test
            ORDER BY source_row_number
        """)
        return cur.fetchall()


def test_postgres_full_values_tail_chunk_and_identical_retry(pg_connection):
    assert replay.replay_csv(pg_connection, FIXTURE_PATH, 2) == (3, 0)
    first_load = stored_rows(pg_connection)

    assert len(first_load) == 3
    for row_number, stored in enumerate(first_load):
        assert stored[1:6] == BUSINESS_ROWS[row_number]
        assert stored[6] == replay.AVAILABLE_AT
        assert stored[7] == "batch-001"
        assert stored[8] == "transactions.csv"
        assert stored[9] == row_number

    assert first_load[0][0] != first_load[1][0]
    assert replay.replay_csv(pg_connection, FIXTURE_PATH, 2) == (0, 3)
    assert stored_rows(pg_connection) == first_load


def test_postgres_chunk_sizes_keep_the_same_identities(pg_connection):
    assert replay.replay_csv(pg_connection, FIXTURE_PATH, 1) == (3, 0)
    first_load = stored_rows(pg_connection)
    assert replay.replay_csv(pg_connection, FIXTURE_PATH, 3) == (0, 3)
    assert stored_rows(pg_connection) == first_load


def test_postgres_conflict_rolls_back_new_record_in_same_chunk(pg_connection):
    original = make_record(0, BUSINESS_ROWS[0])
    replay.process_chunk(pg_connection, [original])
    before = stored_rows(pg_connection)

    conflicting = list(original)
    conflicting[4] = "99.00"
    new_record = make_record(3, BUSINESS_ROWS[2])

    with pytest.raises(ValueError, match="Conflicting immutable payload"):
        replay.process_chunk(pg_connection, [new_record, tuple(conflicting)])

    assert stored_rows(pg_connection) == before


def test_postgres_later_failure_keeps_previously_committed_chunk(pg_connection):
    first = make_record(0, BUSINESS_ROWS[0])
    second = make_record(1, BUSINESS_ROWS[1])
    replay.process_chunk(pg_connection, [first, second])
    committed = stored_rows(pg_connection)

    conflicting = list(first)
    conflicting[4] = "99.00"
    third = make_record(2, BUSINESS_ROWS[2])

    with pytest.raises(ValueError, match="Conflicting immutable payload"):
        replay.process_chunk(pg_connection, [third, tuple(conflicting)])

    assert len(stored_rows(pg_connection)) == 2
    assert stored_rows(pg_connection) == committed
