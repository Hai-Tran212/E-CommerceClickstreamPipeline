"""Session startup errors belong to Silver and must still block publication."""

import httpx
import pytest

from apps.catalog_api.repository import CatalogRepository
from src.ingestion.bronze import load_json
from tests.phase4.test_workflow import ARTICLES, settings, sql_arrivals  # noqa: F401


def test_spark_startup_failure_is_audited_as_silver(settings, monkeypatch):  # noqa: F811
    pytest.importorskip("pyspark")
    from src.orchestration.workflow import run_workflow
    from src.silver import runtime

    sql_arrivals(settings)
    repository = CatalogRepository(ARTICLES)

    def broken_session():
        raise RuntimeError("Fixture: Java unavailable")

    monkeypatch.setattr(runtime, "local_session", broken_session)

    def respond(request):
        return httpx.Response(
            200,
            json=repository.page(
                int(request.url.params["page_size"]),
                request.url.params.get("page_token"),
            ).model_dump(mode="json"),
        )

    with (
        httpx.Client(
            base_url="http://fixture", transport=httpx.MockTransport(respond)
        ) as http,
        pytest.raises(RuntimeError),
    ):
        run_workflow(settings, http=http)
    status = load_json(settings.root / "workflow/fixture/attempt-0001/status.json")
    assert status["failed_task"] == "silver"
    assert status["tasks"]["silver"] == "FAILED"
    assert status["tasks"]["gold"] == status["tasks"]["publish"] == "BLOCKED"
