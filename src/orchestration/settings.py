"""Nonsecret run parameters. Database credentials remain in the environment."""

import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.ingestion.bronze import valid_name
from src.ingestion.settings import project_path


class RunSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    environment: str = "dev"
    run_id: str
    mode: Literal["live", "backfill"] = "live"
    source_version: str
    catalog_version: str
    window_end: datetime
    window_start: datetime | None = None
    page_size: int = Field(default=2, ge=1, le=100)
    expected_rows: dict[str, int]
    transaction_windows: list[str] = Field(default_factory=list)
    output_root: str = "data/phase4"
    catalog_base_url: str = "http://127.0.0.1:8000"
    max_quarantine_fraction: float = Field(default=0.05, ge=0, le=1)
    freshness_seconds: int = Field(default=86400, gt=0)

    @model_validator(mode="after")
    def check_scope(self):
        valid_name(self.run_id)
        valid_name(self.environment)
        if not self.source_version or not self.catalog_version:
            raise ValueError("Both source versions are required")
        for value in (self.window_end, self.window_start):
            if value is not None and value.utcoffset() is None:
                raise ValueError("Window timestamps require a timezone")
        if self.window_start and self.window_start >= self.window_end:
            raise ValueError("window_start must precede window_end")
        if self.mode == "live" and self.window_start is not None:
            raise ValueError("Live runs resume their checkpoint; omit window_start")
        if self.mode == "backfill" and (
            self.window_start is None or not self.transaction_windows
        ):
            raise ValueError(
                "Backfill needs explicit bounds and live transaction windows"
            )
        if set(self.expected_rows) != {"transactions", "customers", "articles"}:
            raise ValueError("Declare expected arrivals for all three sources")
        if any(type(n) is not int or n < 0 for n in self.expected_rows.values()):
            raise ValueError("Expected rows must be nonnegative integers")
        # This URL is written to audit records; forbid credentials/query tokens.
        from urllib.parse import urlsplit

        url = urlsplit(self.catalog_base_url)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or (url.username or url.password or url.query or url.fragment)
        ):
            raise ValueError(
                "Catalog URL must be HTTP(S) without credentials or tokens"
            )
        return self

    @property
    def root(self):
        return project_path(self.output_root) / self.environment

    @property
    def state_root(self):
        suffix = (
            Path("live") if self.mode == "live" else Path("backfills") / self.run_id
        )
        return self.root / "state" / suffix


def read_settings(path):
    return RunSettings.model_validate(
        json.loads(project_path(path).read_text(encoding="utf-8"))
    )
