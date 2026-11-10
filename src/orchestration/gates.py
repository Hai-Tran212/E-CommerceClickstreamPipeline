"""Arrival expectations are independent of the API's final-page token."""

from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath

from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.bronze import load_json, verify_window
from src.ingestion.settings import aware_time

SOURCES = ("transactions", "customers", "articles")


def input_gate(settings, windows):
    evidence = {}
    for source in SOURCES:
        paths = windows[source]
        if not paths:
            raise ValueError(f"Missing required {source} arrival")
        reports = [verify_window(Path(path)) for path in paths]
        version = (
            settings.catalog_version
            if source == "articles"
            else settings.source_version
        )
        for index, report in enumerate(reports):
            if report["source"] != source or report["source_version"] != version:
                raise ValueError(f"Wrong {source} source/version")
            if (
                source != "articles"
                and (settings.mode == "live" or index == len(reports) - 1)
                and aware_time(report["window_end"]) > settings.window_end
            ):
                raise ValueError(f"{source} exceeds requested availability window")
        current = reports[-1]
        if current["run_id"] != settings.run_id:
            raise ValueError(f"Wrong {source} logical run")
        if (
            source != "articles"
            and aware_time(current["window_end"]) != settings.window_end
        ):
            raise ValueError(f"Wrong {source} upper boundary")
        if source == "transactions":
            actual_start = current.get("window_start")
            expected_start = settings.window_start
            if (aware_time(actual_start) if actual_start else None) != expected_start:
                raise ValueError("Wrong historical lower boundary")
        if current["row_count"] != settings.expected_rows[source]:
            raise ValueError(
                f"Incomplete {source}: observed {current['row_count']}; "
                f"expected {settings.expected_rows[source]}"
            )
        acquired = [
            load_json(Path(paths[-1]).parent / Path(*PureWindowsPath(name).parts))[
                "completed_at"
            ]
            for name in current["manifests"]
        ]
        evidence[source] = {
            "source_version": version,
            "arrived_rows": current["row_count"],
            "expected_rows": settings.expected_rows[source],
            "pages": len(current["manifests"]),
            "last_page_acquired_at": max(acquired) if acquired else None,
            "cursor_before": current["cursor_before"],
            "cursor_after": current["cursor_after"],
            "completions": [
                {"path": str(path), "sha256": file_sha256(Path(path))} for path in paths
            ],
        }
    return evidence


def quality_gate(silver, maximum):
    report = silver["report"]
    counts = report["accounting"]
    denominator = counts["safe_distinct_events"]
    fraction = counts["quarantined_events"] / denominator if denominator else None
    if counts["identity_exception_deliveries"] or any(
        report["lookup_exception_deliveries"].values()
    ):
        raise ValueError("Identity exceptions block the workflow")
    if fraction is not None and fraction > maximum:
        raise ValueError("Quarantine fraction exceeds practice threshold")
    return {
        "status": "PASSED",
        "accounting": counts,
        "quarantine_fraction": fraction,
        "max_quarantine_fraction": maximum,
        "rejection_reasons": report["rejection_reasons"],
        "quality": report["quality"],
    }


def freshness(settings, publication_path, blocked):
    previous = load_json(publication_path) if publication_path.exists() else None
    age = (
        (datetime.now(UTC) - aware_time(previous["published_at"])).total_seconds()
        if previous
        else None
    )
    return {
        "blocked": blocked,
        "last_successful_publication": previous,
        "publication_age_seconds": age,
        "stale": age is None or age > settings.freshness_seconds,
        "freshness_target_seconds": settings.freshness_seconds,
        "availability_window_start": settings.window_start.isoformat()
        if settings.window_start
        else None,
        "availability_window_end": settings.window_end.isoformat(),
        "scope": "Static-source replay availability; not current retail sales",
    }
