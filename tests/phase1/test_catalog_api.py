"""Contract and snapshot pagination tests; API starts with a frozen CSV."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.catalog_api.main import create_app
from apps.catalog_api.repository import CatalogRepository

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/phase1/articles.csv"


@pytest.fixture
def client():
    with TestClient(create_app(FIXTURE)) as value:
        yield value


def test_health_detail_and_full_snapshot_page_coverage(client):
    assert client.get("/health").json()["article_count"] == 3
    first = client.get("/v1/articles", params={"page_size": 2}).json()
    assert [row["article_id"] for row in first["items"]] == ["0007", "0008"]
    assert first["items"][1]["detail_desc"] == ""
    assert first["items"][0]["product_code"] == "000"
    second = client.get(
        "/v1/articles", params={"page_size": 2, "page_token": first["next_page_token"]}
    ).json()
    assert [row["article_id"] for row in second["items"]] == ["0009"]
    assert second["next_page_token"] is None
    assert second["snapshot_version"] == first["snapshot_version"]
    assert client.get("/v1/articles/0007").json() == first["items"][0]
    assert client.get("/v1/articles/absent").status_code == 404


@pytest.mark.parametrize("size", [0, -1, 101])
def test_page_size_bounds(client, size):
    assert client.get("/v1/articles", params={"page_size": size}).status_code == 422


@pytest.mark.parametrize("token", ["", "not-base64", "W10=", "e30=", "bnVsbA=="])
def test_malformed_tokens_are_400(client, token):
    assert client.get("/v1/articles", params={"page_token": token}).status_code == 400


def test_token_from_another_snapshot_is_rejected(tmp_path):
    original = CatalogRepository(FIXTURE)
    changed = tmp_path / "articles.csv"
    changed.write_bytes(FIXTURE.read_bytes().replace(b"Practice Hat", b"Changed Hat"))
    with TestClient(create_app(changed)) as client:
        response = client.get(
            "/v1/articles", params={"page_token": original.encode_token("0007")}
        )
        assert response.status_code == 400


def test_omitted_optional_description_is_accepted_and_not_fabricated(tmp_path):
    path = tmp_path / "minimal.csv"
    path.write_text("article_id,prod_name\n0001,Hat\n", encoding="utf-8")
    with TestClient(create_app(path)) as client:
        row = client.get("/v1/articles/0001").json()
        assert row == {"article_id": "0001", "prod_name": "Hat"}


def test_duplicate_snapshot_id_fails_startup(tmp_path):
    path = tmp_path / "duplicate.csv"
    path.write_text("article_id\n0001\n0001\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"), TestClient(create_app(path)):
        pass
