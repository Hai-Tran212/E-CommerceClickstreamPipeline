"""HTTP boundary with finite transient retries and bounded redacted error evidence."""

import hashlib
import json
import math
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from uuid import uuid4

import httpx
from pydantic import ValidationError
from tenacity import Retrying, retry_if_exception, stop_after_attempt, wait_exponential

from apps.catalog_api.models import ArticlePage
from src.ingestion.bronze import atomic_json, valid_name

TRANSIENT_STATUSES = {429, 500, 502, 503, 504}


def is_transient(error):
    return isinstance(error, (httpx.TimeoutException, httpx.NetworkError)) or (
        isinstance(error, httpx.HTTPStatusError)
        and error.response.status_code in TRANSIENT_STATUSES
    )


class RetryAfterTooLong(ValueError):
    """Fail rather than retry earlier than a server's excessive Retry-After."""


def retry_after_seconds(response):
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                return None
            seconds = (date - datetime.now(UTC)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return None
    # Reject infinity/NaN as malformed; fall back to exponential backoff.
    if not math.isfinite(seconds):
        return None
    return max(0.0, seconds)


class CatalogClient:
    def __init__(
        self,
        client,
        error_dir,
        run_id,
        max_attempts=3,
        backoff=0.25,
        max_retry_after=30,
        sleep=None,
    ):
        if not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        self.client = client
        self.error_dir = error_dir
        self.run_id = valid_name(run_id)
        self.max_retry_after = max_retry_after
        self.max_attempts = max_attempts
        self.attempt_log = []
        self.backoff = wait_exponential(multiplier=backoff, min=backoff, max=2)
        options = {
            "retry": retry_if_exception(is_transient),
            "stop": stop_after_attempt(max_attempts),
            "wait": self.wait,
            "reraise": True,
        }
        if sleep is not None:
            options["sleep"] = sleep
        self.retry = Retrying(**options)

    def wait(self, state):
        error = state.outcome.exception()
        if isinstance(error, httpx.HTTPStatusError):
            seconds = retry_after_seconds(error.response)
            if seconds is not None:
                return max(seconds, self.backoff(state))
        return self.backoff(state)

    def request_once(self, params):
        response = None
        try:
            response = self.client.get("/v1/articles", params=params)
            if response.status_code in TRANSIENT_STATUSES:
                seconds = retry_after_seconds(response)
                if seconds is not None and seconds > self.max_retry_after:
                    error = RetryAfterTooLong(
                        "Retry-After exceeds local waiting budget"
                    )
                    error.response = response
                    raise error
            response.raise_for_status()
            return response
        finally:
            self.attempt_log.append(
                {
                    "attempt": len(self.attempt_log) + 1,
                    "status": response.status_code if response else "network_error",
                }
            )

    def save_error(self, error, token, response):
        # Never serialize ValidationError.input, exception strings, headers or free text.
        preview = {"body": "[REDACTED]"}
        reasons = [{"type": type(error).__name__}]
        if isinstance(error, ValidationError):
            reasons = [
                {"type": entry["type"], "loc": list(entry["loc"])}
                for entry in error.errors(include_input=False, include_url=False)[:8]
            ]
        if response is not None:
            try:
                payload = response.json()
                if isinstance(payload, dict):
                    items = payload.get("items")
                    preview = {
                        "schema_version": "[REDACTED]",
                        "items_count": len(items) if isinstance(items, list) else None,
                        "first_item": {"article_id": "[REDACTED]"} if items else None,
                    }
            except ValueError:
                pass
        evidence = {
            "run_id": self.run_id,
            "source": "catalog_api",
            "route": "/v1/articles",
            "page_token_sha256": hashlib.sha256(token.encode()).hexdigest()
            if token
            else None,
            "status": response.status_code if response is not None else None,
            "body_sha256": hashlib.sha256(response.content).hexdigest()
            if response is not None
            else None,
            "redacted_raw_preview": preview,
            "reasons": reasons,
            "attempts": self.attempt_log[-self.max_attempts :],
        }
        # Fixed preview + bounded reason count/locations keep the evidence <= 4096 bytes.
        evidence["reasons"] = [
            {
                "type": str(item["type"])[:80],
                "loc": [str(part)[:40] for part in item.get("loc", [])[:6]],
            }
            for item in reasons
        ]
        # Enforce the byte limit even for long Unicode validation locations.
        while (
            len(json.dumps(evidence, indent=2, ensure_ascii=False).encode("utf-8"))
            > 4096
        ):
            if len(evidence["reasons"]) > 1:
                evidence["reasons"].pop()
            else:
                evidence["reasons"] = [{"type": type(error).__name__}]
                evidence["attempts"] = evidence["attempts"][-3:]
        atomic_json(self.error_dir / f"invalid-{uuid4().hex}.json", evidence)

    def page(self, page_size, token=None):
        response = None
        params = {"page_size": page_size}
        if token is not None:
            params["page_token"] = token
        try:
            response = self.retry(self.request_once, params)
            payload = response.json()
            model = ArticlePage.model_validate(payload)
            return model, payload
        except (httpx.HTTPError, ValidationError, ValueError) as error:
            if isinstance(error, (httpx.HTTPStatusError, RetryAfterTooLong)):
                response = error.response
            self.save_error(error, token, response)
            raise
