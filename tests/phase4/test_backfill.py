"""The bounded historical SQL read must never rewind the live checkpoint."""

from src.ingestion.bronze import verify_window
from src.ingestion.postgres import extract_postgres
from tests.phase1.test_postgres_extraction import conn  # noqa: F401


def test_historical_lower_exclusive_upper_inclusive_and_separate_state(conn, tmp_path):  # noqa: F811
    conn.execute("""UPDATE pg_temp.extract_sales_lab SET available_at = '2026-10-29T01:00:00Z'
                    WHERE source_row_number = 2""")
    bronze = tmp_path / "bronze"
    live_state = tmp_path / "state/live"
    backfill_state = tmp_path / "state/backfills/history-001"
    live = extract_postgres(
        conn,
        "transactions",
        "fixture-v2",
        "transactions.csv",
        "2026-10-29T01:00:00Z",
        2,
        bronze,
        live_state,
        "live",
    )
    assert live["row_count"] == 3
    before = (live_state / "transactions.json").read_bytes()
    historical = extract_postgres(
        conn,
        "transactions",
        "fixture-v2",
        "transactions.csv",
        "2026-10-29T01:00:00Z",
        1,
        bronze,
        backfill_state,
        "history-001",
        window_start="2026-10-28T01:00:00Z",
    )
    assert historical["row_count"] == 1
    assert historical["cursor_after"][0].startswith("2026-10-29T01:00:00")
    assert (live_state / "transactions.json").read_bytes() == before
    assert (backfill_state / "transactions.json").exists()
    assert (
        verify_window(bronze / "transactions/history-001/completion.json") == historical
    )
    retry = extract_postgres(
        conn,
        "transactions",
        "fixture-v2",
        "transactions.csv",
        "2026-10-29T01:00:00Z",
        1,
        bronze,
        backfill_state,
        "history-001",
        window_start="2026-10-28T01:00:00Z",
    )
    assert retry == historical
    assert (live_state / "transactions.json").read_bytes() == before
