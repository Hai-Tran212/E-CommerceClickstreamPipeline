"""Observe read success / write denial on a disposable source table."""

import json
from uuid import uuid4

import psycopg
from psycopg import sql

from src.ingestion.settings import PROJECT_ROOT, connect_database


def check_permissions():
    name = "permission_probe_" + uuid4().hex
    table = sql.Identifier("source", name)
    with connect_database("owner") as owner:
        owner.execute(sql.SQL("CREATE TABLE {} (id TEXT PRIMARY KEY)").format(table))
        try:
            with connect_database("extractor") as reader:
                assert (
                    reader.execute(sql.SQL("SELECT * FROM {}").format(table)).fetchall()
                    == []
                )
                try:
                    with reader.transaction():
                        reader.execute(
                            sql.SQL("INSERT INTO {} VALUES (%s)").format(table),
                            ("probe",),
                        )
                except psycopg.errors.InsufficientPrivilege as error:
                    denied = error.sqlstate
                else:
                    raise AssertionError("Extractor unexpectedly has write access")
                assert (
                    reader.execute(sql.SQL("SELECT * FROM {}").format(table)).fetchall()
                    == []
                )
                for target in ("source.sales_transactions", "source.customers"):
                    permissions = reader.execute(
                        "SELECT has_table_privilege(current_user, %s, 'SELECT'), "
                        "has_table_privilege(current_user, %s, 'INSERT,UPDATE,DELETE,TRUNCATE')",
                        (target, target),
                    ).fetchone()
                    assert permissions == (True, False), permissions
            return {
                "select": "allowed",
                "insert": "denied",
                "sqlstate": denied,
                "future_owner_table_select": "allowed",
                "rollback_then_select": "allowed",
            }
        finally:
            owner.execute(sql.SQL("DROP TABLE {}").format(table))


def main():
    report = check_permissions()
    path = PROJECT_ROOT / "data/probes/source_permissions.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Extractor SELECT allowed; INSERT denied (42501). Report:", path)


if __name__ == "__main__":
    main()
