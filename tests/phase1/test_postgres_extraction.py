"""Opt-in SQL integration: ties, independent state, rollback, crash and recovery."""

import os
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from scripts.phase1 import replay_customers, replay_transactions
from scripts.phase1.apply_source_schema import apply_source_schema
from scripts.phase1.check_source_permissions import check_permissions
from src.ingestion import postgres
from src.ingestion.bronze import atomic_json, completed_manifests, load_json
from src.ingestion.settings import connect_database

FIXTURE_ROOT = Path(__file__).resolve().parents[1] / "fixtures/phase1"
WINDOW = "2026-10-28T01:00:00+00:00"


@pytest.fixture
def conn(monkeypatch):
    if os.environ.get("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set RUN_POSTGRES_TESTS=1")
    with connect_database("owner") as connection:
        apply_source_schema(connection)
        for table, temporary in (
            ("sales_transactions", "extract_sales_lab"),
            ("customers", "extract_customers_lab"),
        ):
            connection.execute(
                f"CREATE TEMP TABLE {temporary} (LIKE source.{table} INCLUDING ALL)"
            )
        for module, old, new in (
            (
                replay_transactions,
                "source.sales_transactions",
                "pg_temp.extract_sales_lab",
            ),
            (replay_customers, "source.customers", "pg_temp.extract_customers_lab"),
        ):
            for key in ("SELECT_SQL", "INSERT_SQL"):
                monkeypatch.setattr(module, key, getattr(module, key).replace(old, new))
        sources = {name: dict(spec) for name, spec in postgres.SOURCES.items()}
        sources["transactions"]["table"] = "pg_temp.extract_sales_lab"
        sources["customers"]["table"] = "pg_temp.extract_customers_lab"
        monkeypatch.setattr(postgres, "SOURCES", sources)
        replay_transactions.replay_csv(connection, FIXTURE_ROOT / "transactions.csv", 2)
        replay_customers.replay_csv(
            connection,
            FIXTURE_ROOT / "customers.csv",
            2,
            datetime(2026, 10, 28, 1, tzinfo=UTC),
            "batch-001",
        )
        yield connection


def extract(
    conn, root, source="transactions", run="test-window", failure=None, upper=WINDOW
):
    return postgres.extract_postgres(
        conn,
        source,
        "fixture-v2",
        f"{source}.csv",
        upper,
        2,
        root / "bronze",
        root / "state",
        run,
        failure,
    )


def delivered(root, source):
    rows = []
    for path in completed_manifests(root / "bronze"):
        if load_json(path)["source"] == source:
            rows.extend(pq.read_table(path.parent / "part-000.parquet").to_pylist())
    return rows


def test_keyset_ties_and_independent_customer_checkpoint(conn, tmp_path):
    assert extract(conn, tmp_path)["row_count"] == 3
    assert not (tmp_path / "state/customers.json").exists()
    assert extract(conn, tmp_path, "customers")["row_count"] == 3
    transactions = delivered(tmp_path, "transactions")
    assert len({row["source_record_id"] for row in transactions}) == 3
    assert {row["source_row_number"] for row in transactions} == {0, 1, 2}
    assert {row["article_id"] for row in transactions} == {"0007", "0008"}
    customers = {row["customer_id"]: row for row in delivered(tmp_path, "customers")}
    assert customers["c2"]["FN"] == "" and customers["c2"]["Active"] == ""
    assert customers["c2"]["postal_code"] == "00007"
    assert customers["c3"]["age"] == "not-an-age"
    assert extract(conn, tmp_path)["row_count"] == 3
    assert len(delivered(tmp_path, "transactions")) == 3


def test_completed_manifest_then_crash_replays_without_losing_identity(conn, tmp_path):
    with pytest.raises(RuntimeError, match="after manifest"):
        extract(conn, tmp_path, failure="after_manifest")
    assert not (tmp_path / "state/transactions.json").exists()
    assert len(delivered(tmp_path, "transactions")) == 2
    report = extract(conn, tmp_path)
    rows = delivered(tmp_path, "transactions")
    assert len(rows) == 5  # two from the crashed attempt, then two + one on retry
    assert len({row["source_record_id"] for row in rows}) == 3
    assert (
        report["row_count"] == 3
    )  # canonical completed-page chain excludes retry copies
    checkpoint = load_json(tmp_path / "state/transactions.json")
    assert checkpoint["cursor"] == report["cursor_after"]


def test_crash_before_manifest_keeps_checkpoint_and_incomplete_is_excluded(
    conn, tmp_path
):
    with pytest.raises(RuntimeError, match="before manifest"):
        extract(conn, tmp_path, failure="before_manifest")
    assert not (tmp_path / "state/transactions.json").exists()
    assert delivered(tmp_path, "transactions") == []
    assert extract(conn, tmp_path)["row_count"] == 3
    assert len(delivered(tmp_path, "transactions")) == 3


def test_fixed_upper_boundary_then_new_window(conn, tmp_path):
    record = list(
        replay_transactions.build_record_value(
            3,
            {
                "t_dat": "bad-date",
                "customer_id": "missing",
                "article_id": "0099",
                "price": "bad-price",
                "sales_channel_id": "",
            },
        )
    )
    record[6] = datetime(2026, 10, 29, 1, tzinfo=UTC)
    replay_transactions.process_chunk(conn, [tuple(record)])
    assert extract(conn, tmp_path)["row_count"] == 3
    report = extract(
        conn, tmp_path, run="next-window", upper="2026-10-29T01:00:00+00:00"
    )
    assert report["row_count"] == 1
    rows = delivered(tmp_path, "transactions")
    assert len(rows) == 4
    assert (
        next(row for row in rows if row["source_row_number"] == 3)["price"]
        == "bad-price"
    )


def test_changed_window_under_same_run_id_is_rejected(conn, tmp_path):
    extract(conn, tmp_path)
    with pytest.raises(ValueError, match="Run settings changed"):
        extract(conn, tmp_path, upper="2026-10-29T01:00:00+00:00")


def test_checkpoint_tampering_cannot_skip_records(conn, tmp_path):
    extract(conn, tmp_path)
    path = tmp_path / "state/transactions.json"
    state = load_json(path)
    state["cursor"][1] = "different-position"
    atomic_json(path, state)
    with pytest.raises(ValueError, match="Checkpoint differs"):
        extract(conn, tmp_path, run="other-window")


def test_resume_after_committed_checkpoint_reads_only_remaining_page(
    conn, tmp_path, monkeypatch
):
    original = postgres.read_page
    calls = 0

    def fail_second_read(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("Connection stopped after checkpoint")
        return original(*args, **kwargs)

    monkeypatch.setattr(postgres, "read_page", fail_second_read)
    with pytest.raises(RuntimeError, match="after checkpoint"):
        extract(conn, tmp_path)
    assert (tmp_path / "state/transactions.json").exists()
    assert len(delivered(tmp_path, "transactions")) == 2
    monkeypatch.setattr(postgres, "read_page", original)
    assert extract(conn, tmp_path)["row_count"] == 3
    assert len(delivered(tmp_path, "transactions")) == 3


def test_customer_retry_and_conflict_rollback(conn):
    assert replay_customers.replay_csv(
        conn,
        FIXTURE_ROOT / "customers.csv",
        1,
        datetime(2026, 10, 28, 1, tzinfo=UTC),
        "batch-001",
    ) == (0, 3)
    existing = conn.execute(
        "SELECT * FROM pg_temp.extract_customers_lab ORDER BY customer_id"
    ).fetchall()
    conflict = list(existing[0])
    conflict[5] = "100"
    new = ("new-customer", "", "", "", "", "", "0001", existing[0][7], "probe")
    with pytest.raises(ValueError, match="Conflicting immutable customer"):
        replay_customers.process_chunk(conn, [new, tuple(conflict)])
    assert (
        conn.execute(
            "SELECT * FROM pg_temp.extract_customers_lab ORDER BY customer_id"
        ).fetchall()
        == existing
    )


def test_extractor_credentials_really_deny_writes():
    if os.environ.get("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set RUN_POSTGRES_TESTS=1 after role setup")
    report = check_permissions()
    assert report["select"] == "allowed" and report["sqlstate"] == "42501"
