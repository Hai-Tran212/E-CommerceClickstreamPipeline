"""Integration checks for Unit 1.2 source DDL, indexes and constraint probes."""

import os

import psycopg
import pytest
from dotenv import load_dotenv

from scripts.phase1.apply_source_schema import PROJECT_ROOT, apply_source_schema
from scripts.phase1.check_source_constraints import run_probes


@pytest.fixture
def conn():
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
    ) as connection:
        apply_source_schema(connection)
        yield connection


def source_snapshots(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM source.sales_transactions ORDER BY source_record_id")
        sales = cur.fetchall()
        cur.execute("SELECT * FROM source.customers ORDER BY customer_id")
        customers = cur.fetchall()
    return sales, customers


def test_setup_can_be_repeated_without_changing_existing_values(conn):
    before = source_snapshots(conn)
    apply_source_schema(conn)
    apply_source_schema(conn)
    assert source_snapshots(conn) == before


def test_customer_columns_preserve_raw_types_and_required_metadata(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'source' AND table_name = 'customers'
            ORDER BY ordinal_position
        """)
        columns = cur.fetchall()

    assert columns == [
        ("customer_id", "text", "NO"),
        ("fn", "text", "YES"),
        ("active", "text", "YES"),
        ("club_member_status", "text", "YES"),
        ("fashion_news_frequency", "text", "YES"),
        ("age", "text", "YES"),
        ("postal_code", "text", "YES"),
        ("updated_at", "timestamp with time zone", "NO"),
        ("replay_batch_id", "text", "NO"),
    ]


def test_composite_indexes_match_future_pagination_order(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT indexname, tablename, indexdef
            FROM pg_indexes
            WHERE schemaname = 'source'
              AND indexname IN ('sales_cursor', 'customers_cursor')
        """)
        indexes = {
            name: (table, definition) for name, table, definition in cur.fetchall()
        }

    assert set(indexes) == {"sales_cursor", "customers_cursor"}
    table, definition = indexes["sales_cursor"]
    assert table == "sales_transactions"
    assert definition.endswith("USING btree (available_at, source_record_id)")
    table, definition = indexes["customers_cursor"]
    assert table == "customers"
    assert definition.endswith("USING btree (updated_at, customer_id)")


def test_constraint_probes_are_isolated_and_observe_expected_errors(conn):
    before = source_snapshots(conn)
    report = run_probes(conn)

    rejected = {check["probe"]: check["sqlstate"] for check in report["rejected"]}
    assert rejected == {
        "duplicate_customer_id": "23505",
        "duplicate_source_record_id": "23505",
        "null_customer_id": "23502",
        "null_updated_at": "23502",
        "null_replay_batch_id": "23502",
        "null_source_record_id": "23502",
        "null_available_at": "23502",
    }
    accepted = {check["probe"] for check in report["accepted"]}
    assert accepted == {
        "blank_age_flags_and_exact_postal_code",
        "sql_null_age",
        "raw_age_and_literal_category",
        "unresolved_lookup_references",
        "raw_date_and_price",
    }
    assert source_snapshots(conn) == before
