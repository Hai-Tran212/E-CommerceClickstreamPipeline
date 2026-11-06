"""Demonstrate source constraints using only session-local temporary tables."""

import csv
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CUSTOMER_FIXTURE = PROJECT_ROOT / "tests/fixtures/phase1/customers.csv"
REPORT_PATH = PROJECT_ROOT / "data/probes/source_constraints.json"
PROBE_TIME = datetime(2026, 10, 28, 1, 0, tzinfo=UTC)
PROBE_BATCH = "constraint-probe-001"

CUSTOMER_INSERT = """
INSERT INTO pg_temp.customers_constraint_lab (
    customer_id, fn, active, club_member_status, fashion_news_frequency,
    age, postal_code, updated_at, replay_batch_id
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

SALES_INSERT = """
INSERT INTO pg_temp.sales_constraint_lab (
    source_record_id, t_dat, customer_id, article_id, price,
    sales_channel_id, available_at, replay_batch_id,
    source_file, source_row_number
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def expect_rejection(conn, name, statement, values, error_type):
    """Catch the expected error outside the transaction so rollback happens first."""
    try:
        with conn.transaction():  # noqa: SIM117
            with conn.cursor() as cur:
                cur.execute(statement, values)
    except error_type as error:
        return {"probe": name, "status": "REJECTED", "sqlstate": error.sqlstate}

    raise AssertionError(f"Expected database rejection did not occur: {name}")


def run_probes(conn):
    # The source policy deliberately permits unresolved lookup references.
    # LIKE does not copy foreign keys, so verify the actual tables separately.
    with conn.transaction():  # noqa: SIM117
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM pg_constraint
                WHERE contype = 'f'
                  AND conrelid IN (
                      'source.customers'::regclass,
                      'source.sales_transactions'::regclass
                  )
            """)
            if cur.fetchone()[0] != 0:
                raise AssertionError("Raw source tables have unexpected foreign keys")

            cur.execute("""
                CREATE TEMP TABLE customers_constraint_lab
                (LIKE source.customers INCLUDING ALL)
            """)
            cur.execute("""
                CREATE TEMP TABLE sales_constraint_lab
                (LIKE source.sales_transactions INCLUDING ALL)
            """)

            first_customer = None
            with open(CUSTOMER_FIXTURE, encoding="utf-8", newline="") as file:
                for row in csv.DictReader(file):
                    record = (
                        row["customer_id"],
                        row["FN"],
                        row["Active"],
                        row["club_member_status"],
                        row["fashion_news_frequency"],
                        row["age"],
                        row["postal_code"],
                        PROBE_TIME,
                        PROBE_BATCH,
                    )
                    cur.execute(CUSTOMER_INSERT, record)
                    if first_customer is None:
                        first_customer = record

            if first_customer is None:
                raise ValueError("Customer fixture must contain at least one record")

            # SQL NULL differs from a CSV empty string; both are inspectable here.
            null_age = (
                "c-sql-null",
                "",
                "",
                "ACTIVE",
                "NONE",
                None,
                "00001",
                PROBE_TIME,
                PROBE_BATCH,
            )
            cur.execute(CUSTOMER_INSERT, null_age)

            orphan_sale = (
                "probe-sale-001",
                "2026-10-01",
                "missing-customer",
                "missing-article",
                "10.00",
                "1",
                PROBE_TIME,
                PROBE_BATCH,
                "constraint-probe.csv",
                0,
            )
            cur.execute(SALES_INSERT, orphan_sale)
            raw_sale = list(orphan_sale)
            raw_sale[0] = "probe-sale-002"
            raw_sale[1] = "not-a-date"
            raw_sale[4] = "bad-price"
            raw_sale[9] = 1
            cur.execute(SALES_INSERT, tuple(raw_sale))

    rejected = [
        expect_rejection(
            conn,
            "duplicate_customer_id",
            CUSTOMER_INSERT,
            first_customer,
            psycopg.errors.UniqueViolation,
        ),
        expect_rejection(
            conn,
            "duplicate_source_record_id",
            SALES_INSERT,
            orphan_sale,
            psycopg.errors.UniqueViolation,
        ),
    ]

    # Each altered tuple violates exactly one required identity/metadata field.
    for name, position in [
        ("null_customer_id", 0),
        ("null_updated_at", 7),
        ("null_replay_batch_id", 8),
    ]:
        invalid = list(first_customer)
        invalid[0] = "c-null-probe"
        invalid[position] = None
        rejected.append(
            expect_rejection(
                conn,
                name,
                CUSTOMER_INSERT,
                tuple(invalid),
                psycopg.errors.NotNullViolation,
            )
        )

    for name, position in [("null_source_record_id", 0), ("null_available_at", 6)]:
        invalid = list(orphan_sale)
        invalid[0] = "probe-null-sale"
        invalid[position] = None
        rejected.append(
            expect_rejection(
                conn,
                name,
                SALES_INSERT,
                tuple(invalid),
                psycopg.errors.NotNullViolation,
            )
        )

    accepted = []
    with conn.transaction():  # noqa: SIM117
        with conn.cursor() as cur:
            cur.execute("""
                SELECT age, age IS NULL, fn, active, fashion_news_frequency, postal_code
                FROM pg_temp.customers_constraint_lab WHERE customer_id = 'c2'
            """)
            values = cur.fetchone()
            assert values == ("", False, "", "", "NONE", "00007")
            accepted.append(
                {"probe": "blank_age_flags_and_exact_postal_code", "values": values}
            )

            cur.execute("""
                SELECT age, age IS NULL FROM pg_temp.customers_constraint_lab
                WHERE customer_id = 'c-sql-null'
            """)
            values = cur.fetchone()
            assert values == (None, True)
            accepted.append({"probe": "sql_null_age", "values": values})

            cur.execute("""
                SELECT age, fashion_news_frequency FROM pg_temp.customers_constraint_lab
                WHERE customer_id = 'c3'
            """)
            values = cur.fetchone()
            assert values == ("not-an-age", "None")
            accepted.append({"probe": "raw_age_and_literal_category", "values": values})

            cur.execute("""
                SELECT customer_id, article_id FROM pg_temp.sales_constraint_lab
                WHERE source_record_id = 'probe-sale-001'
            """)
            values = cur.fetchone()
            assert values == ("missing-customer", "missing-article")
            accepted.append({"probe": "unresolved_lookup_references", "values": values})

            cur.execute("""
                SELECT t_dat, price FROM pg_temp.sales_constraint_lab
                WHERE source_record_id = 'probe-sale-002'
            """)
            values = cur.fetchone()
            assert values == ("not-a-date", "bad-price")
            accepted.append({"probe": "raw_date_and_price", "values": values})

    return {
        "scope": "session-local temporary tables",
        "rejected": rejected,
        "accepted": accepted,
    }


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as conn:
        report = run_probes(conn)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for check in report["rejected"]:
        print(check["probe"], "-> expected rejection", check["sqlstate"])
    for check in report["accepted"]:
        print(check["probe"], "-> accepted, raw values verified")
    print(
        "Constraint probes passed:", len(report["rejected"]) + len(report["accepted"])
    )
    print("Evidence saved:", REPORT_PATH)


if __name__ == "__main__":
    main()
