"""Apply the small, ordered source-schema scripts without deleting data."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_FILES = (
    "001_source_transactions.sql",
    "002_source_customers.sql",
    "003_source_cursor_indexes.sql",
)


def apply_source_schema(conn):
    # Keep the whole schema setup in one transaction.
    with conn.transaction():  # noqa: SIM117
        with conn.cursor() as cur:
            for filename in SQL_FILES:
                sql = (PROJECT_ROOT / "sql" / filename).read_text(encoding="utf-8")
                cur.execute(sql)

    print("Source schema ready:", ", ".join(SQL_FILES))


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
        apply_source_schema(conn)


if __name__ == "__main__":
    main()
