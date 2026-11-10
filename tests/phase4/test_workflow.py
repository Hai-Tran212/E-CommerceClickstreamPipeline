"""Gate failures must stop downstream work before Spark or publication starts."""

from pathlib import Path

import httpx
import pytest

from apps.catalog_api.repository import CatalogRepository
from src.ingestion.bronze import finish_window, load_json, start_attempt, write_batch
from src.orchestration.gates import input_gate, quality_gate
from src.orchestration.settings import RunSettings
from src.orchestration.workflow import run_workflow

ARTICLES = Path(__file__).resolve().parents[1] / "fixtures/phase1/articles.csv"


@pytest.fixture
def settings(tmp_path):
    return RunSettings(
        run_id="fixture",
        source_version="fixture-v1",
        catalog_version=CatalogRepository(ARTICLES).version,
        window_end="2026-10-29T01:00:00Z",
        output_root=str(tmp_path),
        expected_rows={"transactions": 0, "customers": 0, "articles": 3},
    )


def sql_arrivals(settings):
    for source in ("transactions", "customers"):
        plan = {
            "source": source,
            "run_id": settings.run_id,
            "source_version": settings.source_version,
            "source_file": f"{source}.csv",
            "window_end": settings.window_end.isoformat(),
            "cursor_before": None,
        }
        attempt, _ = start_attempt(
            settings.root / "bronze", source, settings.run_id, plan
        )
        finish_window(attempt.parent, plan, None)


def test_settings_reject_ambiguous_or_secret_configuration(settings):
    config = settings.model_dump(mode="json")
    for changed in (
        {"window_end": "2026-10-29T01:00:00"},
        {"expected_rows": {"transactions": 0}},
        {"catalog_base_url": "http://user:secret@localhost:8000"},
        {"postgres_password": "secret"},
        {"mode": "backfill"},
        {"run_id": "../escape"},
    ):
        with pytest.raises(ValueError):
            RunSettings.model_validate({**config, **changed})


def test_missing_expected_catalog_page_blocks_every_transform(settings):
    sql_arrivals(settings)
    repository = CatalogRepository(ARTICLES)
    # Valid schema and final token, but the independently expected third row is absent.
    page = repository.page(2).model_dump(mode="json")
    page["next_page_token"] = None
    with (
        httpx.Client(
            base_url="http://fixture",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=page)
            ),
        ) as http,
        pytest.raises(ValueError, match="Incomplete articles"),
    ):
        run_workflow(settings, http=http)
    attempt = settings.root / "workflow/fixture/attempt-0001"
    status = load_json(attempt / "status.json")
    assert status["failed_task"] == "input_gate"
    assert status["tasks"]["silver"] == status["tasks"]["publish"] == "BLOCKED"
    assert status["freshness"]["blocked"] and status["freshness"]["stale"]
    assert not (settings.root / "publication.json").exists()


def test_invalid_schema_is_not_retried_and_is_audited(settings):
    sql_arrivals(settings)
    with (
        httpx.Client(
            base_url="http://fixture",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"items": "bad"})
            ),
        ) as http,
        pytest.raises(ValueError),
    ):
        run_workflow(settings, http=http)
    attempt = settings.root / "workflow/fixture/attempt-0001"
    assert load_json(attempt / "status.json")["failed_task"] == "ingest_catalog"
    assert len(load_json(attempt / "http_requests.json")["requests"]) == 1
    assert len(list((attempt / "errors").glob("invalid-*.json"))) == 1
    assert not (settings.root / "publication.json").exists()


def test_transient_http_recovers_then_reaches_completeness_gate(settings):
    sql_arrivals(settings)
    responses = iter((503, 503, 200))
    repository = CatalogRepository(ARTICLES)

    def respond(request):
        status = next(responses, 200)
        return httpx.Response(
            status,
            json=repository.page(
                int(request.url.params["page_size"]),
                request.url.params.get("page_token"),
            ).model_dump(mode="json"),
        )

    # Stop deliberately at an independent SQL count expectation; HTTP did recover.
    settings.expected_rows["transactions"] = 1
    with (
        httpx.Client(
            base_url="http://fixture", transport=httpx.MockTransport(respond)
        ) as http,
        pytest.raises(ValueError, match="Incomplete transactions"),
    ):
        run_workflow(settings, http=http)
    attempt = settings.root / "workflow/fixture/attempt-0001"
    audit = load_json(attempt / "http_requests.json")
    assert [row["status"] for row in audit["requests"]] == [503, 503, 200, 200]
    assert audit["retry_count"] == 2
    assert load_json(attempt / "status.json")["tasks"]["ingest_catalog"] == "COMPLETED"


def test_gate_rejects_missing_arrival_and_changed_source(settings):
    with pytest.raises(ValueError, match="Missing required"):
        input_gate(settings, {"transactions": []})
    sql_arrivals(settings)
    path = settings.root / "bronze/transactions/fixture/completion.json"
    settings.source_version = "another-version"
    with pytest.raises(ValueError, match="Wrong transactions"):
        input_gate(settings, {"transactions": [str(path)]})


def test_quality_threshold_uses_events_not_exploded_reasons():
    silver = {
        "report": {
            "accounting": {
                "safe_distinct_events": 6,
                "quarantined_events": 1,
                "identity_exception_deliveries": 0,
            },
            "lookup_exception_deliveries": {"articles": 0, "customers": 0},
            "rejection_reasons": {"BAD_PRICE": 1, "BAD_DATE": 1},
            "quality": {},
        }
    }
    assert quality_gate(silver, 0.2)["quarantine_fraction"] == 1 / 6
    with pytest.raises(ValueError, match="Quarantine fraction"):
        quality_gate(silver, 0.1)
    silver["report"]["accounting"]["safe_distinct_events"] = 0
    silver["report"]["accounting"]["quarantined_events"] = 0
    assert quality_gate(silver, 0)["quarantine_fraction"] is None


def test_input_gate_checks_manifest_bytes(settings):
    plan = {
        "source": "transactions",
        "run_id": "fixture",
        "source_version": "fixture-v1",
        "source_file": "transactions.csv",
        "window_end": settings.window_end.isoformat(),
        "cursor_before": None,
    }
    attempt, number = start_attempt(
        settings.root / "bronze", "transactions", "fixture", plan
    )
    manifest = write_batch(
        attempt,
        1,
        [{"id": "a"}],
        {**plan, "attempt": number, "cursor_after": ["2026-10-29T00:00:00+00:00", "a"]},
        "parquet",
    )
    finish_window(attempt.parent, plan, ["2026-10-29T00:00:00+00:00", "a"])
    (manifest.parent / "part-000.parquet").write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum"):
        input_gate(
            settings, {"transactions": [str(attempt.parent / "completion.json")]}
        )
