"""Predictable HTTP failures without external network or real retry sleeps."""

import json

import httpx
import pytest
from pydantic import ValidationError

from src.ingestion.catalog_client import (
    CatalogClient,
    RetryAfterTooLong,
    retry_after_seconds,
)


def good_payload():
    return {
        "schema_version": "1",
        "snapshot_version": "snapshot-1",
        "items": [{"article_id": "0007"}],
        "next_page_token": None,
    }


def make_client(tmp_path, handler):
    http = httpx.Client(
        base_url="http://fixture.invalid", transport=httpx.MockTransport(handler)
    )
    return http, CatalogClient(
        http, tmp_path, "test-run", backoff=0.01, sleep=lambda value: None
    )


def test_503_503_200_recovers_with_exactly_three_attempts(tmp_path):
    statuses = iter([503, 503, 200])
    http, client = make_client(
        tmp_path, lambda request: httpx.Response(next(statuses), json=good_payload())
    )
    with http:
        page, _ = client.page(2)
    assert page.items[0].article_id == "0007"
    assert [item["status"] for item in client.attempt_log] == [503, 503, 200]
    assert not list(tmp_path.glob("invalid-*.json"))


@pytest.mark.parametrize("status", [400, 401, 404, 422])
def test_permanent_status_is_not_retried(tmp_path, status):
    http, client = make_client(
        tmp_path, lambda request: httpx.Response(status, text="private error content")
    )
    with http, pytest.raises(httpx.HTTPStatusError):
        client.page(2)
    assert len(client.attempt_log) == 1
    report = next(tmp_path.glob("invalid-*.json")).read_text(encoding="utf-8")
    assert "private error content" not in report
    assert json.loads(report)["status"] == status


def test_invalid_200_is_evidence_not_an_empty_catalog(tmp_path):
    payload = good_payload()
    payload["items"] = [{"article_id": "", "prod_name": "PRIVATE-NAME"}]
    http, client = make_client(
        tmp_path, lambda request: httpx.Response(200, json=payload)
    )
    with http, pytest.raises(ValidationError):
        client.page(2, "context-token")
    assert len(client.attempt_log) == 1
    path = next(tmp_path.glob("invalid-*.json"))
    evidence = path.read_text(encoding="utf-8")
    assert len(evidence.encode("utf-8")) <= 4096
    assert "PRIVATE-NAME" not in evidence and "context-token" not in evidence
    assert json.loads(evidence)["reasons"][0]["type"] == "string_too_short"


def test_invalid_json_is_not_retried(tmp_path):
    http, client = make_client(
        tmp_path, lambda request: httpx.Response(200, text="not json")
    )
    with http, pytest.raises(ValueError):
        client.page(2)
    assert len(client.attempt_log) == 1
    assert len(list(tmp_path.glob("invalid-*.json"))) == 1


def test_timeout_retries_are_finite(tmp_path):
    def handler(request):
        raise httpx.ReadTimeout("slow source", request=request)

    http, client = make_client(tmp_path, handler)
    with http, pytest.raises(httpx.ReadTimeout):
        client.page(2)
    assert len(client.attempt_log) == 3


def test_429_respects_retry_after(tmp_path):
    statuses = iter([429, 200])
    waits = []
    http, client = make_client(
        tmp_path,
        lambda request: httpx.Response(
            next(statuses), headers={"Retry-After": "2"}, json=good_payload()
        ),
    )
    client.retry.sleep = waits.append
    with http:
        client.page(2)
    assert waits == [2.0]


def test_excessive_retry_after_fails_without_early_retry(tmp_path):
    http, client = make_client(
        tmp_path,
        lambda request: httpx.Response(429, headers={"Retry-After": "3600"}, json={}),
    )
    with http, pytest.raises(RetryAfterTooLong):
        client.page(2)
    assert len(client.attempt_log) == 1


@pytest.mark.parametrize("value", ["invalid", "NaN", "inf"])
def test_bad_retry_after_uses_backoff(value):
    assert (
        retry_after_seconds(httpx.Response(429, headers={"Retry-After": value})) is None
    )
