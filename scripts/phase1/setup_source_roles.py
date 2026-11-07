"""Create dedicated local writer/reader roles; save generated secrets only in .env."""

import os
import secrets

from psycopg import sql

from src.ingestion.settings import PROJECT_ROOT, connect_database, load_environment


def local_credentials():
    load_environment()
    additions = []
    for prefix, default in (("WRITER", "ecom_replay"), ("EXTRACTOR", "ecom_extractor")):
        for suffix, value in (
            ("USER", default),
            ("PASSWORD", secrets.token_urlsafe(32)),
        ):
            key = f"{prefix}_{suffix}"
            if not os.environ.get(key):
                os.environ[key] = value
                additions.append(f"{key}={value}")
    if additions:
        with (PROJECT_ROOT / ".env").open("a", encoding="utf-8") as file:
            file.write(
                "\n# Local Phase 1 service accounts\n" + "\n".join(additions) + "\n"
            )


def setup_roles(conn):
    writer = os.environ["WRITER_USER"]
    reader = os.environ["EXTRACTOR_USER"]
    if len({writer, reader, os.environ["POSTGRES_USER"]}) != 3:
        raise ValueError("Owner, writer and extractor must be different roles")
    with conn.transaction(), conn.cursor() as cur:
        for prefix in ("WRITER", "EXTRACTOR"):
            name = os.environ[f"{prefix}_USER"]
            cur.execute(
                """SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication,
                           rolbypassrls FROM pg_roles WHERE rolname = %s""",
                (name,),
            )
            flags = cur.fetchone()
            if flags is not None and any(flags):
                raise ValueError("Use a dedicated unprivileged service role")
            cur.execute(
                """SELECT count(*) FROM pg_auth_members m
                           JOIN pg_roles r ON r.oid = m.member WHERE r.rolname = %s""",
                (name,),
            )
            if cur.fetchone()[0]:
                raise ValueError("Service roles must not have inherited memberships")
            if flags is None:
                cur.execute(
                    sql.SQL("CREATE ROLE {} LOGIN NOINHERIT").format(
                        sql.Identifier(name)
                    )
                )
            cur.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(name), sql.Literal(os.environ[f"{prefix}_PASSWORD"])
                )
            )
            cur.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(os.environ["POSTGRES_DB"]), sql.Identifier(name)
                )
            )
            cur.execute(
                sql.SQL("GRANT USAGE ON SCHEMA source TO {}").format(
                    sql.Identifier(name)
                )
            )
        cur.execute(
            sql.SQL(
                "GRANT SELECT, INSERT ON source.sales_transactions, source.customers TO {}"
            ).format(sql.Identifier(writer))
        )
        cur.execute(
            sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA source TO {}").format(
                sql.Identifier(reader)
            )
        )
        # Applies to future tables created by this connection's owner only.
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA source GRANT SELECT ON TABLES TO {}"
            ).format(sql.Identifier(reader))
        )


def main():
    local_credentials()
    with connect_database("owner") as conn:
        setup_roles(conn)
    print("Writer and extractor roles ready. Secrets remain in local .env.")


if __name__ == "__main__":
    main()
