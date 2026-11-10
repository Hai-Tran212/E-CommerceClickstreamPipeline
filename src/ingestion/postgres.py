"""Bounded keyset reads; transactions and customers have independent state."""

from pathlib import Path

from psycopg.rows import dict_row

from src.ingestion.bronze import (
    atomic_json,
    finish_window,
    lineage,
    load_json,
    start_attempt,
    verify_manifest,
    verify_window,
    write_batch,
)
from src.ingestion.settings import aware_time

# All SQL identifiers are fixed here; only data values use placeholders.
SOURCES = {
    "transactions": {
        "table": "source.sales_transactions",
        "time": "available_at",
        "id": "source_record_id",
        "columns": "source_record_id, t_dat, customer_id, article_id, price, "
        "sales_channel_id, available_at, replay_batch_id, source_file, source_row_number",
    },
    "customers": {
        "table": "source.customers",
        "time": "updated_at",
        "id": "customer_id",
        "columns": 'customer_id, fn AS "FN", active AS "Active", club_member_status, '
        "fashion_news_frequency, age, postal_code, updated_at, replay_batch_id",
    },
}


def read_page(conn, source, last_key, window_end, page_size, window_start=None):
    if page_size <= 0:
        raise ValueError("page_size must be positive")
    spec = SOURCES[source]
    # Interpolation uses this module's allowlist, never CLI/user SQL identifiers.
    query = f"SELECT {spec['columns']} FROM {spec['table']} WHERE {spec['time']} <= %s"
    values = [window_end]
    if window_start is not None:
        query += f" AND {spec['time']} > %s"
        values.append(window_start)
    if last_key is not None:
        query += f" AND ({spec['time']}, {spec['id']}) > (%s, %s)"
        values.extend((aware_time(last_key[0]), last_key[1]))
    query += f" ORDER BY {spec['time']}, {spec['id']} LIMIT %s"
    values.append(page_size)
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, values)
        return cur.fetchall()


def extract_postgres(
    conn,
    source,
    version,
    source_file,
    window_end,
    page_size,
    root,
    state_root,
    run_id,
    fail_at=None,
    window_start=None,
):
    upper = aware_time(window_end)
    lower = aware_time(window_start) if window_start is not None else None
    if lower is not None and lower >= upper:
        raise ValueError("window_start must precede window_end")
    if source not in SOURCES or page_size <= 0:
        raise ValueError("Unknown source or nonpositive page_size")
    checkpoint_path = Path(state_root) / f"{source}.json"
    state = load_json(checkpoint_path) if checkpoint_path.exists() else None
    if state and (
        state["source_version"] != version or state["source_file"] != source_file
    ):
        raise ValueError(
            "Checkpoint belongs to another source version/file; use separate state"
        )
    if state:
        saved_page = verify_manifest(Path(state["manifest"]))
        if (
            state["cursor"] != saved_page["cursor_after"]
            or state["source"] != source
            or saved_page["source_version"] != version
            or saved_page["source_file"] != source_file
        ):
            raise ValueError("Checkpoint differs from its completed page")
    cursor = state["cursor"] if state else None
    if cursor and aware_time(cursor[0]) > upper:
        raise ValueError("Upper boundary is behind the checkpoint")
    run_root = Path(root) / source / run_id
    plan_path = run_root / "run.json"
    initial_cursor = (
        load_json(plan_path)["cursor_before"] if plan_path.exists() else cursor
    )
    plan = {
        "run_id": run_id,
        "source": source,
        "source_version": version,
        "source_file": source_file,
        "window_end": upper.isoformat(),
        "page_size": page_size,
        "cursor_before": initial_cursor,
    }
    if lower is not None:
        plan["window_start"] = lower.isoformat()
    attempt_dir, attempt = start_attempt(root, source, run_id, plan)
    # A completed old run must not be resumed using progress from a newer window.
    completion = run_root / "completion.json"
    if completion.exists():
        return verify_window(completion)
    if state and state["run_id"] != run_id and cursor != initial_cursor:
        raise ValueError(
            "Checkpoint advanced in another run; cannot resume this old window"
        )
    number = 0
    while True:
        page = read_page(conn, source, cursor, upper, page_size, lower)
        if not page:
            break
        number += 1
        spec = SOURCES[source]
        last = page[-1]
        after = [last[spec["time"]].isoformat(), last[spec["id"]]]
        rows = []
        for row in page:
            raw = dict(row)
            raw[spec["time"]] = raw[spec["time"]].isoformat()
            rows.append(
                lineage(
                    raw,
                    run_id,
                    spec["table"],
                    row.get("source_file", source_file),
                    row[spec["id"]],
                    version,
                )
            )
        metadata = {
            **plan,
            "attempt": attempt,
            "cursor_before": cursor,
            "cursor_after": after,
        }
        path = write_batch(
            attempt_dir,
            number,
            rows,
            metadata,
            "parquet",
            fail_before_manifest=fail_at == "before_manifest" and number == 1,
        )
        if fail_at == "after_manifest" and number == 1:
            raise RuntimeError("Injected crash after manifest before checkpoint")
        # Only a verified, completed page can move durable progress.
        verify_manifest(path)
        atomic_json(
            checkpoint_path,
            {
                "source": source,
                "source_version": version,
                "source_file": source_file,
                "run_id": run_id,
                "cursor": after,
                "manifest": str(path.resolve()),
            },
        )
        cursor = after
    return finish_window(run_root, plan, cursor)
