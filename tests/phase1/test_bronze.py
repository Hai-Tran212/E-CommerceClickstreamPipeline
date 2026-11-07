"""Read-back, corruption detection, incomplete output and immutable attempts."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.catalog_api.main import create_app
from src.ingestion.bronze import (
    completed_manifests,
    completed_windows,
    load_json,
    start_attempt,
    verify_manifest,
    write_batch,
)
from src.ingestion.catalog import extract_catalog
from src.ingestion.catalog_client import CatalogClient
from tests.phase1.test_catalog_api import FIXTURE


@pytest.mark.parametrize("file_format", ["parquet", "jsonl"])
def test_written_values_verified_and_corruption_detected(tmp_path, file_format):
    attempt, number = start_attempt(tmp_path, "transactions", "test", {"key": "fixed"})
    rows = [
        {"id": "0007", "price": "0.123456789012345678901", "blank": "", "null": None}
    ]
    path = write_batch(attempt, 1, rows, {"attempt": number}, file_format)
    assert verify_manifest(path)["row_count"] == 1
    assert list(completed_manifests(tmp_path)) == [path]
    part = path.parent / f"part-000.{file_format}"
    with part.open("ab") as file:
        file.write(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        verify_manifest(path)


def test_crash_before_manifest_is_not_discoverable(tmp_path):
    attempt, _ = start_attempt(tmp_path, "transactions", "crash", {})
    with pytest.raises(RuntimeError, match="before manifest"):
        write_batch(
            attempt, 1, [{"id": "0007"}], {}, "parquet", fail_before_manifest=True
        )
    assert list(tmp_path.rglob("*.parquet"))
    assert not list(completed_manifests(tmp_path))
    new_attempt, number = start_attempt(tmp_path, "transactions", "crash", {})
    assert new_attempt != attempt and number == 2
    with pytest.raises(ValueError, match="Run settings changed"):
        start_attempt(tmp_path, "transactions", "crash", {"changed": True})


def test_catalog_http_acquisition_keeps_raw_pages_and_all_ids(tmp_path):
    with TestClient(create_app(FIXTURE)) as http:
        client = CatalogClient(http, tmp_path / "errors", "catalog-test")
        report = extract_catalog(client, 2, tmp_path / "bronze", "catalog-test")
    assert report["row_count"] == 3
    rows = []
    for path in completed_manifests(tmp_path / "bronze"):
        rows.extend(
            json.loads(line)
            for line in (path.parent / "part-000.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        assert load_json(path.parent / "response.json")["schema_version"] == "1"
    assert [row["article_id"] for row in rows] == ["0007", "0008", "0009"]
    assert rows[1]["detail_desc"] == ""
    assert all(row["_source_record_id"] == row["article_id"] for row in rows)
    assert len(list(completed_windows(tmp_path / "bronze"))) == 1


def test_empty_catalog_keeps_successful_response_evidence(tmp_path):
    payload = {
        "schema_version": "1",
        "snapshot_version": "empty",
        "items": [],
        "next_page_token": None,
    }
    with httpx.Client(
        base_url="http://fixture.invalid",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload)
        ),
    ) as http:
        client = CatalogClient(http, tmp_path / "errors", "empty")
        report = extract_catalog(client, 2, tmp_path / "bronze", "empty")
    assert report["row_count"] == 0 and len(report["manifests"]) == 1
    assert len(list(completed_windows(tmp_path / "bronze"))) == 1


def test_api_crash_retry_uses_new_attempt_and_same_snapshot(tmp_path):
    with TestClient(create_app(FIXTURE)) as http:
        client = CatalogClient(http, tmp_path / "errors", "retry")
        with pytest.raises(RuntimeError, match="before manifest"):
            extract_catalog(client, 2, tmp_path / "bronze", "retry", "before_manifest")
        assert list(completed_windows(tmp_path / "bronze")) == []
        retry = CatalogClient(http, tmp_path / "errors", "retry")
        report = extract_catalog(retry, 2, tmp_path / "bronze", "retry")
        assert report["row_count"] == 3
    assert len(list(completed_manifests(tmp_path / "bronze"))) == 2


def test_whole_window_verification_checks_every_page(tmp_path):
    with TestClient(create_app(FIXTURE)) as http:
        client = CatalogClient(http, tmp_path / "errors", "corruption")
        extract_catalog(client, 2, tmp_path / "bronze", "corruption")
    first = next(completed_manifests(tmp_path / "bronze"))
    (first.parent / "part-000.jsonl").write_text("corrupt", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        list(completed_windows(tmp_path / "bronze"))


@pytest.mark.parametrize("failure", ["order", "snapshot", "token"])
def test_client_rejects_semantically_broken_pagination(tmp_path, failure):
    payloads = [
        {
            "schema_version": "1",
            "snapshot_version": "s1",
            "items": [{"article_id": "0007"}],
            "next_page_token": "token-1",
        },
        {
            "schema_version": "1",
            "snapshot_version": "s1",
            "items": [{"article_id": "0008"}],
            "next_page_token": None,
        },
    ]
    if failure == "order":
        payloads[1]["items"][0]["article_id"] = "0006"
    elif failure == "snapshot":
        payloads[1]["snapshot_version"] = "s2"
    else:
        payloads[1]["next_page_token"] = "token-1"
    iterator = iter(payloads)
    with httpx.Client(
        base_url="http://fixture.invalid",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=next(iterator))
        ),
    ) as http:
        client = CatalogClient(http, tmp_path / "errors", "broken")
        with pytest.raises(ValueError):
            extract_catalog(client, 2, tmp_path / "bronze", "broken")
    assert not list((tmp_path / "bronze").rglob("completion.json"))
    assert len(list((tmp_path / "errors").glob("invalid-*.json"))) == 1
