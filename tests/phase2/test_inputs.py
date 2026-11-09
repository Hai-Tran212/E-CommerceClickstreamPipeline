import json
from pathlib import Path

import pytest

pytest.importorskip("pyspark")

from scripts.phase2.fixture import create_fixture
from src.ingestion.bronze import atomic_json, load_json
from src.silver.inputs import expand_catalog, selected_pages


def test_catalog_envelope_empty_items_and_invalid_payloads(spark):
    schema = (
        "raw_json string, _source_version string, _expected_count long, "
        "_run_id string, _ingested_at string, _source string, _source_file string, "
        "_schema_version string, _bronze_file string"
    )
    base = {
        "schema_version": "1",
        "snapshot_version": "frozen",
        "items": [],
        "next_page_token": None,
    }

    def pages(payload, expected=0):
        raw = payload if isinstance(payload, str) else json.dumps(payload)
        return spark.createDataFrame(
            [
                (
                    raw,
                    "frozen",
                    expected,
                    "run",
                    "2026-10-01T00:00:00Z",
                    "catalog",
                    "response",
                    "1",
                    "file",
                )
            ],
            schema,
        )

    assert expand_catalog(pages(base)).count() == 0
    valid = {**base, "items": [{"article_id": "0001", "detail_desc": None}]}
    row = expand_catalog(pages(valid, 1)).first()
    assert row.article_id == "0001" and row.detail_desc is None and row._row_offset == 0
    invalid = [
        "{broken",
        {**base, "schema_version": "2"},
        {**base, "items": None},
        {**base, "snapshot_version": "changed"},
        valid,
    ]
    for payload in invalid:
        with pytest.raises(ValueError, match="envelope"):
            expand_catalog(pages(payload))


def test_version_selection_and_windows_paths_are_portable(tmp_path):
    first = create_fixture(tmp_path / "first")
    second = create_fixture(tmp_path / "second")
    one = Path(first["windows"]["customers"][0])
    two = Path(second["windows"]["customers"][0])
    summary = load_json(one)
    summary["manifests"] = [name.replace("/", "\\") for name in summary["manifests"]]
    atomic_json(one, summary)
    assert len(selected_pages([str(one)], "customers")) == 1
    other_summary = load_json(two)
    other_summary["source_version"] = "different-snapshot"
    for name in other_summary["manifests"]:
        manifest_path = two.parent / name
        page = load_json(manifest_path)
        page["source_version"] = "different-snapshot"
        atomic_json(manifest_path, page)
    atomic_json(two, other_summary)
    with pytest.raises(ValueError, match="Do not mix"):
        selected_pages([str(one), str(two)], "customers")
    with pytest.raises(ValueError, match="Repeated completion"):
        selected_pages([str(one), str(one)], "customers")
